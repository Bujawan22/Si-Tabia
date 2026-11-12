"""Uji lima checkpoint pada gambar yang sama, tanpa training ulang.

python benchmark_all_models.py --models models.json --image daun.jpg --device cpu
python benchmark_all_models.py --models models.json --split-file split.json --dataset-dir /data --device cuda
"""
import argparse
import csv
import gc
import hashlib
import json
import math
import os
import platform
import statistics
import sys
import tempfile
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
MODELS = ("mobilenet_v3_small", "shufflenet_v2_x1_0", "squeezenet1_1", "ghostnet_100", "mobilevit_xxs")
ALIASES = {**dict(zip(MODELS, MODELS)), "ghostnet_100.in1k": "ghostnet_100",
           "mobilevit_xxs.cvnets_in1k": "mobilevit_xxs"}
EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def statistics_ms(samples):
    if not samples or any(not math.isfinite(x) or x < 0 for x in samples):
        raise ValueError("Sampel waktu harus finite, tidak negatif, dan tidak kosong.")
    ordered = sorted(samples)
    position = .95 * (len(ordered) - 1)
    lower, upper = math.floor(position), math.ceil(position)
    p95 = ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return {"samples": len(samples), "mean_ms": statistics.fmean(samples),
            "median_ms": statistics.median(samples), "p95_ms": p95,
            "min_ms": min(samples), "max_ms": max(samples)}


def checkpoint_metadata(checkpoint, expected_model):
    required = {"model_name", "class_names", "model_state_dict", "image_size", "mean", "std"}
    if not isinstance(checkpoint, dict) or not required.issubset(checkpoint):
        raise ValueError("Checkpoint harus memuat state_dict dan metadata dari training proyek ini.")
    model = ALIASES.get(checkpoint["model_name"])
    if model != expected_model:
        raise ValueError(f"Checkpoint {checkpoint['model_name']} tidak sesuai pilihan {expected_model}.")
    classes = checkpoint["class_names"]
    if (not isinstance(classes, (list, tuple)) or len(classes) < 2
            or any(not isinstance(name, str) or not name.strip() for name in classes)
            or len(classes) != len(set(classes))):
        raise ValueError("class_names harus berupa minimal dua nama kelas unik.")
    if checkpoint.get("class_to_idx", dict(zip(classes, range(len(classes))))) != dict(zip(classes, range(len(classes)))):
        raise ValueError("Urutan class_to_idx tidak sesuai class_names.")
    size = checkpoint["image_size"]
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError("image_size harus bilangan bulat positif.")
    for field in ("mean", "std"):
        values = checkpoint[field]
        if (not isinstance(values, (list, tuple)) or len(values) != 3
                or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in values)
                or (field == "std" and min(values) <= 0)):
            raise ValueError(f"Metadata {field} tidak valid.")
    return {"model": model, "class_names": list(classes), "image_size": size,
            "mean": list(checkpoint["mean"]), "std": list(checkpoint["std"]),
            "checkpoint_epoch": checkpoint.get("epoch"),
            "classifier_dropout": checkpoint.get("classifier_dropout"),
            "classifier_layout": checkpoint.get("classifier_layout", "native"),
            "protocol_sha256": checkpoint.get("protocol_sha256"),
            "split_sha256": checkpoint.get("split_sha256")}


def checkpoint_paths(config_path):
    config_path = Path(config_path).expanduser().resolve()
    config = read_json(config_path)
    if not isinstance(config, dict) or set(config) != set(MODELS):
        raise ValueError(f"JSON models harus memiliki tepat lima kunci: {', '.join(MODELS)}")
    paths = {}
    for name, value in config.items():
        path = Path(value).expanduser()
        path = (config_path.parent / path).resolve() if not path.is_absolute() else path.resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Checkpoint {name} tidak ditemukan: {path}")
        paths[name] = path
    return paths


def image_records(args):
    manifest_classes = None
    if args.split_file:
        if args.dataset_dir is None:
            raise ValueError("--dataset-dir wajib diisi bersama --split-file.")
        manifest = read_json(args.split_file)
        manifest_classes = manifest["class_names"]
        root = args.dataset_dir.expanduser().resolve()
        records = []
        for row in manifest["test"]:
            path = (root / row["path"]).resolve()
            if root not in path.parents or not isinstance(row["label"], int) or not 0 <= row["label"] < len(manifest_classes):
                raise ValueError("Path atau label test pada manifest tidak valid.")
            records.append({"path": str(path), "actual": manifest_classes[row["label"]]})
    elif args.image:
        records = [{"path": str(args.image.expanduser().resolve()), "actual": None}]
    else:
        root = args.image_dir.expanduser().resolve()
        if not root.is_dir():
            raise FileNotFoundError(f"Folder gambar tidak ditemukan: {root}")
        records = [{"path": str(path.resolve()), "actual": None}
                   for path in sorted(root.rglob("*")) if path.is_file() and path.suffix.lower() in EXTENSIONS]
    if args.limit:
        records = records[:args.limit]
    if not records or len({r["path"] for r in records}) != len(records):
        raise ValueError("Daftar gambar harus tidak kosong dan tidak mengandung path duplikat.")
    for record in records:
        if not Path(record["path"]).is_file():
            raise FileNotFoundError(f"Gambar tidak ditemukan: {record['path']}")
    return records, manifest_classes


def build_model(name, classes, metadata):
    import torch.nn as nn
    from torchvision import models
    if name == "mobilenet_v3_small":
        model = models.mobilenet_v3_small(weights=None)
        model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, classes)
        if metadata.get("classifier_dropout") is not None:
            model.classifier[2].p = float(metadata["classifier_dropout"])
    elif name == "shufflenet_v2_x1_0":
        model = models.shufflenet_v2_x1_0(weights=None)
        classifier = nn.Linear(model.fc.in_features, classes)
        if metadata.get("classifier_layout") == "dropout_linear":
            model.fc = nn.Sequential(nn.Dropout(p=float(metadata["classifier_dropout"])), classifier)
        else:
            model.fc = classifier
    elif name == "squeezenet1_1":
        model = models.squeezenet1_1(weights=None)
        model.classifier[1] = nn.Conv2d(model.classifier[1].in_channels, classes, kernel_size=1)
        model.num_classes = classes
        if metadata.get("classifier_dropout") is not None:
            model.classifier[0].p = float(metadata["classifier_dropout"])
    else:
        import timm
        dropout = metadata["classifier_dropout"]
        model = timm.create_model(name, pretrained=False, num_classes=classes,
                                  drop_rate=0.2 if dropout is None else float(dropout))
    return model


def make_preprocessor(metadata):
    import albumentations as A
    import cv2
    from albumentations.pytorch import ToTensorV2
    transform = A.Compose([A.Resize(metadata["image_size"], metadata["image_size"]),
                           A.Normalize(mean=metadata["mean"], std=metadata["std"], max_pixel_value=255.0),
                           ToTensorV2()])
    def preprocess(path):
        image = cv2.imread(str(path))
        if image is None:
            raise ValueError(f"Gambar gagal dibaca: {path}")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        return transform(image=image)["image"].unsqueeze(0)
    return preprocess


def benchmark_one(name, path, metadata, records, device, args, output):
    import torch
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    model = build_model(name, len(metadata["class_names"]), metadata)
    model.load_state_dict(checkpoint["model_state_dict"], strict=True)
    del checkpoint
    model.to(device).float().eval()
    preprocess = make_preprocessor(metadata)
    sync = lambda: torch.cuda.synchronize(device) if device.type == "cuda" else None
    classes = metadata["class_names"]
    def predict(image_path):
        batch = preprocess(image_path).to(device)
        logits = model(batch)
        if tuple(logits.shape) != (1, len(classes)):
            raise ValueError("Output model tidak sesuai jumlah kelas.")
        probabilities = torch.softmax(logits, dim=1)[0].cpu().tolist()
        if not all(math.isfinite(value) for value in probabilities):
            raise ValueError("Model menghasilkan skor tidak finite.")
        index = max(range(len(classes)), key=lambda i: probabilities[i])
        return classes[index], probabilities[index] * 100

    forward_times, pipeline_times, predictions = [], [], []
    with torch.inference_mode():
        prepared = preprocess(records[0]["path"]).to(device)
        for _ in range(args.warmup):
            model(prepared)
        sync()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
        for _ in range(args.repeats):
            sync()
            start = time.perf_counter()
            model(prepared)
            sync()
            forward_times.append((time.perf_counter() - start) * 1000)
        forward_peak = torch.cuda.max_memory_allocated(device) / 1024**2 if device.type == "cuda" else None
        del prepared
        for index in range(args.warmup):
            predict(records[index % len(records)]["path"])
        sync()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
        passes = max(1, math.ceil(args.repeats / len(records)))
        for pass_index in range(passes):
            for record in records:
                sync()
                start = time.perf_counter()
                predicted, confidence = predict(record["path"])
                sync()
                elapsed = (time.perf_counter() - start) * 1000
                pipeline_times.append(elapsed)
                if pass_index == 0:
                    predictions.append({"image": record["path"], "actual": record["actual"],
                                        "predicted": predicted, "confidence_percent": confidence,
                                        "pipeline_ms_first_pass": elapsed})
        pipeline_peak = torch.cuda.max_memory_allocated(device) / 1024**2 if device.type == "cuda" else None
    result = {**metadata, "checkpoint": str(path), "checkpoint_size_mib": path.stat().st_size/1024**2,
              "total_parameters": sum(p.numel() for p in model.parameters()),
              "device": str(device), "batch_size": 1, "precision": "float32", "warmup": args.warmup,
              "images": len(records), "pipeline_passes": passes,
              "forward": statistics_ms(forward_times), "pipeline": statistics_ms(pipeline_times),
              "forward_peak_cuda_allocated_mib": forward_peak, "pipeline_peak_cuda_allocated_mib": pipeline_peak,
              "confidence_method": "uncalibrated_softmax"}
    if all(row["actual"] is not None for row in records):
        from sklearn.metrics import accuracy_score, classification_report, f1_score
        actual = [row["actual"] for row in predictions]
        predicted = [row["predicted"] for row in predictions]
        result["evaluation"] = {"accuracy": float(accuracy_score(actual, predicted)),
                                "macro_f1": float(f1_score(actual, predicted, labels=classes, average="macro", zero_division=0))}
        report = classification_report(actual, predicted, labels=classes, output_dict=True, zero_division=0)
        save_json(output/f"{name}_classification_report.json", report)
    with (output/f"{name}_predictions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(predictions[0]))
        writer.writeheader()
        writer.writerows(predictions)
    save_json(output/f"{name}_benchmark.json", result)
    del model
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return result


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--image", type=Path)
    group.add_argument("--image-dir", type=Path)
    group.add_argument("--split-file", type=Path, help="Manifest proyek ini; hanya bagian test yang digunakan")
    parser.add_argument("--dataset-dir", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--warmup", type=int, default=30)
    parser.add_argument("--repeats", type=int, default=100)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output-root", type=Path, default=Path("inference_results"))
    args = parser.parse_args(argv)
    if args.threads < 1 or args.repeats < 1 or args.warmup < 0 or (args.limit is not None and args.limit < 1):
        parser.error("threads/repeats/limit harus positif; warmup minimal 0.")
    return args


def main(argv=None):
    args = parse_args(argv)
    paths = checkpoint_paths(args.models)
    records, expected_classes = image_records(args)
    import cv2
    import torch
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    cv2.setNumThreads(1)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    requested = "cuda" if args.device == "auto" and torch.cuda.is_available() else "cpu" if args.device == "auto" else args.device
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA tidak tersedia; jalankan dengan --device cpu.")
    device = torch.device(requested)
    metadata = {}
    for name, path in paths.items():
        checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        metadata[name] = checkpoint_metadata(checkpoint, name)
        del checkpoint
        if expected_classes is None:
            expected_classes = metadata[name]["class_names"]
        if metadata[name]["class_names"] != expected_classes:
            raise ValueError(f"Kelas/urutan kelas {name} berbeda. Gunakan checkpoint dari eksperimen dataset yang sama.")
    if len({item["image_size"] for item in metadata.values()}) != 1:
        raise ValueError("Ukuran input checkpoint berbeda; benchmark ini mensyaratkan resolusi yang sama.")
    args.output_root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=f"benchmark_{device}_", dir=args.output_root))
    packages = {}
    for package in ("torch", "torchvision", "timm", "albumentations", "numpy", "opencv-python", "scikit-learn"):
        try:
            packages[package] = version(package)
        except PackageNotFoundError:
            packages[package] = None
    environment = {"python": sys.version, "platform": platform.platform(), "cpu": platform.processor(),
                   "device": str(device), "gpu": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
                   "torch_threads": torch.get_num_threads(), "torch_interop_threads": torch.get_num_interop_threads(),
                   "opencv_threads": cv2.getNumThreads(), "precision": "float32", "tf32": False,
                   "deterministic_algorithms": True, "warmup": args.warmup, "repeats": args.repeats,
                   "model_order": list(paths), "packages": packages,
                   "forward_scope": "same first image for all models; input already on device; forward only",
                   "pipeline_scope": "file read + RGB/resize/normalize/tensor + transfer + forward + softmax/top1 on CPU",
                   "excluded": "model loading, CSV/JSON writing, app/network overhead; disk cache not flushed",
                   "input_paths_sha256": hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest(),
                   "cpu_ram_measured": False, "cuda_memory_scope": "peak allocated PyTorch memory including resident model"}
    save_json(output/"environment.json", environment)
    save_json(output/"input_images.json", records)
    results = []
    for name, path in paths.items():
        print(f"Menguji {name} pada {device} ...", flush=True)
        result = benchmark_one(name, path, metadata[name], records, device, args, output)
        results.append(result)
        print(f"  forward median {result['forward']['median_ms']:.3f} ms; pipeline median {result['pipeline']['median_ms']:.3f} ms", flush=True)
    fields = ["model", "total_parameters", "checkpoint_size_mib", "forward_mean_ms", "forward_median_ms",
              "forward_p95_ms", "pipeline_mean_ms", "pipeline_median_ms", "pipeline_p95_ms", "accuracy", "macro_f1"]
    with (output/"comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for result in results:
            writer.writerow({"model": result["model"], "total_parameters": result["total_parameters"],
                             "checkpoint_size_mib": result["checkpoint_size_mib"],
                             **{f"{scope}_{metric}": result[scope][metric]
                                for scope in ("forward", "pipeline") for metric in ("mean_ms", "median_ms", "p95_ms")},
                             **result.get("evaluation", {})})
    save_json(output/"all_results.json", {"environment": environment, "models": results})
    print(f"Selesai. Hasil tersimpan di: {output.resolve()}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, ImportError) as exc:
        raise SystemExit(f"Uji inference gagal: {exc}") from exc
