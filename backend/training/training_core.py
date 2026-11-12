"""Mesin training bersama. Pengaturan semua model berasal dari shared_config.json."""
import argparse
import csv
import hashlib
from collections import Counter
import json
import math
import os
import platform
import random
import shutil
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, replace
from importlib.metadata import version
from pathlib import Path

import experiment_report
from experiment_report import save_json

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

SUPPORTED_MODELS = ("mobilenet_v3_small", "shufflenet_v2_x1_0", "squeezenet1_1",
                    "ghostnet_100", "mobilevit_xxs")
EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass(frozen=True)
class TrainConfig:
    model: str
    dataset_dir: Path = Path("/home/robot/Documents/DEVA/cabai_sc/Chili Leaf Disease 512")
    output_root: Path = Path("/home/robot/Documents/DEVA/cabai_sc/results_compact")
    split_file: Path | None = None
    epochs: int = 200
    batch_size: int = 128
    image_size: int = 224
    backbone_lr: float = 1e-5
    classifier_lr: float = 1e-4
    patience: int = 10
    seed: int = 42
    split_seed: int = 42
    ratios: tuple = (0.70, 0.15, 0.15)
    num_workers: int = 0
    normalization: str = "shared"
    mean_values: tuple = (0.485, 0.456, 0.406)
    std_values: tuple = (0.229, 0.224, 0.225)
    max_pixel_value: float = 255.0
    classifier_dropout: float = 0.2
    head_init_std: float = 0.01
    optimizer_name: str = "Adam"
    weight_decay: float = 0.0
    loss_name: str = "weighted_cross_entropy"
    scheduler_factor: float = 0.5
    scheduler_patience: int = 3
    min_delta: float = 0.0
    device: str = "cuda"
    augmentation: dict | None = None
    protocol_file: Path | None = None
    protocol_sha256: str = ""
    split_sha256: str = ""
    benchmark_warmup: int = 30
    benchmark_repeats: int = 100

    @property
    def mean(self):
        return self.mean_values

    @property
    def std(self):
        return self.std_values

    def resolved(self):
        output = Path(self.output_root).expanduser().resolve()
        split = (Path(self.split_file).expanduser().resolve() if self.split_file is not None
                 else output / f"split_seed{self.split_seed}.json")
        return replace(self, dataset_dir=Path(self.dataset_dir).expanduser().resolve(),
                       output_root=output, split_file=split)

    def validate(self):
        if self.model not in SUPPORTED_MODELS:
            raise ValueError(f"Model tidak didukung: {self.model}")
        for name in ("epochs", "batch_size", "patience", "benchmark_repeats"):
            if isinstance(getattr(self, name), bool) or not isinstance(getattr(self, name), int) or getattr(self, name) < 1:
                raise ValueError(f"{name} harus minimal 1.")
        if self.image_size < 32 or self.num_workers < 0 or self.benchmark_warmup < 0:
            raise ValueError("image_size minimal 32; num_workers dan benchmark_warmup minimal 0.")
        if self.normalization != "shared":
            raise ValueError("Protokol seragam harus memakai normalisasi shared.")
        if (len(self.mean_values) != 3 or len(self.std_values) != 3
                or any(not math.isfinite(x) for x in (*self.mean_values, *self.std_values))
                or min(self.std_values) <= 0 or not math.isfinite(self.max_pixel_value) or self.max_pixel_value <= 0):
            raise ValueError("Mean/std harus valid dan std positif.")
        if (not math.isfinite(self.classifier_dropout) or not 0 <= self.classifier_dropout < 1
                or not math.isfinite(self.head_init_std) or self.head_init_std <= 0):
            raise ValueError("Dropout harus berada pada [0, 1) dan head_init_std positif.")
        if (self.optimizer_name != "Adam" or self.loss_name != "weighted_cross_entropy"
                or self.device not in ("cpu", "cuda")):
            raise ValueError("Optimizer/loss/device tidak didukung protokol ini.")
        if (not math.isfinite(self.weight_decay) or self.weight_decay < 0
                or not math.isfinite(self.scheduler_factor) or not 0 < self.scheduler_factor < 1
                or self.scheduler_patience < 0 or not math.isfinite(self.min_delta) or self.min_delta < 0):
            raise ValueError("Weight decay, scheduler, atau min_delta tidak valid.")
        if not isinstance(self.augmentation, dict):
            raise ValueError("Augmentasi bersama belum diisi.")
        for key in ("horizontal_flip_p", "rotate_p", "brightness_contrast_p", "jitter_p"):
            if not math.isfinite(self.augmentation[key]) or not 0 <= self.augmentation[key] <= 1:
                raise ValueError(f"Probabilitas augmentasi tidak valid: {key}")
        if self.split_file is None:
            raise ValueError("Manifest bersama wajib diisi dan dibuat pada langkah pertama.")
        if len(self.ratios) != 3 or min(self.ratios) <= 0 or not math.isclose(sum(self.ratios), 1.0):
            raise ValueError("Tiga rasio split harus positif dan berjumlah 1.")
        if any(not 0 <= value < 2**32 for value in (self.seed, self.split_seed)):
            raise ValueError("Seed harus berada pada rentang 0 sampai 2**32-1.")
        if not all(math.isfinite(value) and value > 0 for value in (self.backbone_lr, self.classifier_lr)):
            raise ValueError("Learning rate harus positif dan finite.")


def parse_config(settings, argv=None):
    parser = argparse.ArgumentParser(description=f"Training seragam {settings.model}; ubah shared_config.json untuk semua model")
    parser.parse_args(argv)  # Tidak ada override hyperparameter per model.
    settings.validate()
    return settings.resolved()


def build_model(settings, num_classes, *, pretrained=True):
    import torch
    import torch.nn as nn
    from torchvision import models
    if num_classes < 2:
        raise ValueError("Klasifikasi membutuhkan minimal dua kelas.")
    name = settings.model
    p = settings.classifier_dropout
    metadata = {"model_library": "torchvision", "pretrained_weights": "IMAGENET1K_V1",
                "classifier_dropout": p, "classifier_layout": "native",
                "classifier_lr_scope": "final output layer only",
                "backbone_lr_scope": "all remaining parameters including pretrained head projections",
                "head_initialization": "normal mean 0 std from shared config and zero bias",
                "head_init_std": settings.head_init_std, "head_init_seed": settings.seed}
    if name == "mobilenet_v3_small":
        weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.mobilenet_v3_small(weights=weights)
        model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, num_classes)
        model.classifier[2].p = p
        classifier = model.classifier[-1]
        metadata.update(variant="Small", classifier_layer="classifier[-1] (Linear)")
    elif name == "shufflenet_v2_x1_0":
        weights = models.ShuffleNet_V2_X1_0_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.shufflenet_v2_x1_0(weights=weights)
        model.fc = nn.Sequential(nn.Dropout(p=p), nn.Linear(model.fc.in_features, num_classes))
        classifier = model.fc[1]
        metadata.update(variant="x1.0", classifier_layer="fc.1 (Linear)", classifier_layout="dropout_linear")
    elif name == "squeezenet1_1":
        weights = models.SqueezeNet1_1_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.squeezenet1_1(weights=weights)
        model.classifier[0].p = p
        model.classifier[1] = nn.Conv2d(model.classifier[1].in_channels, num_classes, kernel_size=1)
        model.num_classes = num_classes
        classifier = model.classifier[1]
        metadata.update(variant="1.1", classifier_layer="classifier.1 (Conv2d 1x1)")
    elif name in ("ghostnet_100", "mobilevit_xxs"):
        import timm
        model_name = "ghostnet_100.in1k" if name == "ghostnet_100" else "mobilevit_xxs.cvnets_in1k"
        model = timm.create_model(model_name, pretrained=pretrained, num_classes=num_classes, drop_rate=p)
        classifier = model.get_classifier()
        metadata.update(model_library="timm", pretrained_weights=f"timm/{model_name}",
                        timm_model_name=model_name, timm=str(timm.__version__),
                        pretrained_data_config=timm.data.resolve_model_data_config(model))
        if name == "ghostnet_100":
            metadata.update(variant="GhostNet v1, width 1.0", classifier_layer="classifier (Linear)")
        else:
            metadata.update(variant="MobileViT v1, XXS", classifier_layer="head.fc (Linear)")
    else:
        raise ValueError(f"Model tidak didukung: {name}")
    if name == "mobilenet_v3_small":
        actual_dropout = model.classifier[2].p
    elif name == "shufflenet_v2_x1_0":
        actual_dropout = model.fc[0].p
    elif name == "squeezenet1_1":
        actual_dropout = model.classifier[0].p
    elif name == "ghostnet_100":
        actual_dropout = model.drop_rate
    else:
        actual_dropout = model.head.drop.p
    if not math.isclose(float(actual_dropout), p):
        raise RuntimeError(f"Dropout head aktual {name} berbeda dari konfigurasi bersama.")
    metadata["classifier_dropout"] = float(actual_dropout)
    generator = torch.Generator(device=classifier.weight.device).manual_seed(settings.seed)
    nn.init.normal_(classifier.weight, mean=0.0, std=settings.head_init_std, generator=generator)
    if classifier.bias is not None:
        nn.init.zeros_(classifier.bias)
    has_bn = any(isinstance(module, nn.modules.batchnorm._BatchNorm) for module in model.modules())
    metadata.update(has_batchnorm=has_bn, backbone_batchnorm_running_stats_frozen=False if has_bn else None,
                    batchnorm_affine_trainable=True if has_bn else None)
    return model, [classifier], metadata


def configure_full_finetuning(model, head_modules, settings):
    model.requires_grad_(True)
    classifier = [parameter for module in head_modules for parameter in module.parameters()]
    classifier_ids = {id(parameter) for parameter in classifier}
    backbone = [parameter for parameter in model.parameters() if id(parameter) not in classifier_ids]
    groups = [{"params": backbone, "lr": settings.backbone_lr, "name": "backbone"},
              {"params": classifier, "lr": settings.classifier_lr, "name": "classifier"}]
    ids = [id(parameter) for group in groups for parameter in group["params"]]
    if not backbone or not classifier or len(ids) != len(set(ids)) or set(ids) != {id(p) for p in model.parameters()}:
        raise RuntimeError("Setiap parameter harus masuk tepat satu kelompok optimizer yang tidak kosong.")
    if not all(parameter.requires_grad for parameter in model.parameters()):
        raise RuntimeError("Full fine-tuning mensyaratkan semua parameter dapat dilatih.")
    return groups


def save_checkpoint(model, classes, row, path, settings, metadata):
    import torch
    torch.save({
        "model_state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()},
        "class_names": classes, "class_to_idx": dict(zip(classes, range(len(classes)))),
        "image_size": settings.image_size, "mean": settings.mean, "std": settings.std,
        "model_name": metadata.get("timm_model_name", settings.model),
        "model_library": metadata["model_library"],
        "classifier_dropout": metadata["classifier_dropout"], "color_space": "RGB",
        "classifier_layout": metadata["classifier_layout"],
        "protocol_sha256": settings.protocol_sha256, "split_sha256": settings.split_sha256,
        "normalization_policy": "shared",
        "strategy": "full_finetune_single_stage", "epoch": row["epoch"],
        "best_val_macro_f1": row["val_macro_f1"], "backbone_frozen": False,
        "backbone_batchnorm_running_stats_frozen": metadata["backbone_batchnorm_running_stats_frozen"],
        "trainable_parameter_names": [name for name, parameter in model.named_parameters() if parameter.requires_grad],
    }, path)


def run_training(settings, *, entry_file=None, argv=None):
    settings = parse_config(settings, argv)
    import albumentations as A
    import cv2
    import numpy as np
    import sklearn
    import torch
    import torch.nn as nn
    import torchvision
    from torch.utils.data import DataLoader
    if settings.model in ("ghostnet_100", "mobilevit_xxs"):
        import timm  # Import sebelum seed ditetapkan, seperti baseline.

    setup_seed(settings.seed)
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    settings.output_root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=f"{settings.model}_full_finetune_", dir=settings.output_root))
    for source, filename in ((Path(__file__), "training_core.py"),
                             (Path(experiment_report.__file__), "experiment_report.py")):
        shutil.copy2(source, output / filename)
    if entry_file is not None:
        shutil.copy2(Path(entry_file), output / "training_script.py")
    if settings.protocol_file is not None:
        shutil.copy2(settings.protocol_file, output / "shared_config.json")
        shutil.copy2(Path(__file__).with_name("experiment_config.py"), output / "experiment_config.py")
    payload = {key: str(value) if isinstance(value, Path) else value for key, value in asdict(settings).items()}
    save_json(output / "training_settings.json", payload)
    if settings.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("Protokol meminta CUDA tetapi GPU tidak tersedia. Ubah device dalam shared_config.json untuk seluruh model jika ingin CPU.")
    device = torch.device(settings.device)
    print(f"Model: {settings.model}; device: {device}; hasil: {output}", flush=True)
    classes, manifest = get_split(settings)
    save_json(output / "split.json", manifest)
    train_transform, eval_transform = make_transforms(settings)
    augmentations = {"train": A.to_dict(train_transform), "evaluation": A.to_dict(eval_transform)}
    save_json(output / "augmentations.json", augmentations)
    datasets = {key: ChiliDataset(manifest[key], train_transform if key == "train" else eval_transform,
                                  settings.dataset_dir) for key in ("train", "val", "test")}
    generator = torch.Generator().manual_seed(settings.seed)
    loaders = {key: DataLoader(dataset, batch_size=settings.batch_size, shuffle=key == "train",
                              num_workers=settings.num_workers, pin_memory=device.type == "cuda",
                              generator=generator if key == "train" else None)
               for key, dataset in datasets.items()}
    counts = np.bincount([record["label"] for record in manifest["train"]], minlength=len(classes))
    weights = torch.tensor(len(datasets["train"]) / (len(classes) * counts), dtype=torch.float32, device=device)
    model, heads, metadata = build_model(settings, len(classes))
    model.to(device).float()
    criterion = nn.CrossEntropyLoss(weight=weights, reduction="sum")
    config = {
        **metadata, "model": settings.model, "strategy": "full_finetune_single_stage",
        "protocol_sha256": settings.protocol_sha256, "split_sha256": settings.split_sha256,
        "precision_policy": "float32 without AMP or TF32",
        "epochs": settings.epochs, "patience": settings.patience,
        "backbone_lr": settings.backbone_lr, "classifier_lr": settings.classifier_lr,
        "backbone_frozen": False, "all_parameters_trainable": True,
        "optimizer": settings.optimizer_name, "weight_decay": settings.weight_decay,
        "loss": "weighted CrossEntropyLoss (sum divided by sum of sample class weights)",
        "augmentations": augmentations, "class_names": classes,
        "split_counts": {key: len(value) for key, value in datasets.items()},
        "scheduler": {"name": "ReduceLROnPlateau", "mode": "max", "factor": settings.scheduler_factor, "patience": settings.scheduler_patience},
        "selection_metric": "val_macro_f1", "tie_policy": "keep_earlier_checkpoint",
        "image_size": settings.image_size, "mean": settings.mean, "std": settings.std,
        "normalization_policy": settings.normalization, "color_space": "RGB",
        "evaluation_resize": f"direct resize to {settings.image_size}x{settings.image_size}",
        "batch_size": settings.batch_size, "seed": settings.seed, "split_seed": settings.split_seed,
        "num_workers": settings.num_workers, "deterministic_algorithms": True, "precision": "float32",
        "ratios": settings.ratios, "class_weights": weights.cpu().tolist(),
        "dataset_dir": str(settings.dataset_dir), "split_file": str(settings.split_file),
        "device": str(device), "gpu": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
        "python": sys.version, "platform": platform.platform(), "torch": str(torch.__version__),
        "torchvision": str(torchvision.__version__), "albumentations": str(A.__version__),
        "numpy": str(np.__version__), "opencv": str(cv2.__version__), "sklearn": str(sklearn.__version__),
        "matplotlib": version("matplotlib"),
    }
    print(f"Protocol SHA-256: {settings.protocol_sha256}", flush=True)
    print(f"Split SHA-256: {settings.split_sha256}", flush=True)
    save_json(output / "config.json", config)
    save_json(output / "classes.json", {"class_names": classes, "class_to_idx": dict(zip(classes, range(len(classes))))})
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    start = time.perf_counter()
    history, best, checkpoint = train_model(model, loaders, criterion, device, classes, output,
                                            settings.epochs, settings, heads, metadata)
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    training_seconds = time.perf_counter() - start
    experiment_report.evaluate_and_report(
        model=model, test_loader=loaders["test"], criterion=criterion, device=device,
        classes=classes, test_records=manifest["test"], output=output, config=config,
        history=history, best=best, checkpoint_path=checkpoint, training_seconds=training_seconds,
        evaluation_fn=run_epoch, benchmark_warmup=settings.benchmark_warmup,
        benchmark_repeats=settings.benchmark_repeats,
    )
    return output


def setup_seed(seed):
    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True)


def get_split(settings):
    if not settings.dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {settings.dataset_dir}")
    if settings.split_file is None or not settings.split_file.is_file():
        raise FileNotFoundError("Manifest bersama tidak ditemukan. Selesaikan langkah pertama; split tidak dibuat ulang otomatis.")
    raw = settings.split_file.read_bytes()
    if settings.split_sha256 and hashlib.sha256(raw).hexdigest() != settings.split_sha256:
        raise ValueError("Manifest berubah sejak konfigurasi dimuat. Muat ulang konfigurasi dan periksa protokol.")
    manifest = json.loads(raw.decode("utf-8-sig"))
    classes = sorted(path.name for path in settings.dataset_dir.iterdir() if path.is_dir())
    records = [{"path": path.relative_to(settings.dataset_dir).as_posix(), "label": label}
               for label, name in enumerate(classes) for path in sorted((settings.dataset_dir/name).iterdir())
               if path.is_file() and path.suffix.lower() in EXTENSIONS]
    stored = [row for key in ("train", "val", "test") for row in manifest[key]]
    expected = {(r["path"], r["label"]) for r in records}
    observed = [(r["path"], r["label"]) for r in stored]
    if (len(classes) < 2 or manifest["class_names"] != classes
            or manifest["seed"] != settings.split_seed or manifest["ratios"] != list(settings.ratios)
            or len(stored) != len(records) or len(observed) != len(set(observed)) or set(observed) != expected):
        raise ValueError("Manifest tidak cocok dengan dataset, seed, rasio, atau ada path berulang.")
    for key in ("train", "val", "test"):
        counts = Counter(row["label"] for row in manifest[key])
        if any(counts[label] == 0 for label in range(len(classes))):
            raise ValueError(f"Ada kelas tanpa gambar pada split {key}.")
        print(f"{key}: {len(manifest[key])} gambar; jumlah per kelas: {[counts[i] for i in range(len(classes))]}")
    return classes, manifest


def make_transforms(settings):
    import albumentations as A
    import cv2
    from albumentations.pytorch import ToTensorV2
    a = settings.augmentation
    normalize = lambda: A.Normalize(mean=settings.mean, std=settings.std, max_pixel_value=settings.max_pixel_value)
    train = A.Compose([
        A.RandomResizedCrop(size=(settings.image_size, settings.image_size), scale=tuple(a["crop_scale"]), ratio=tuple(a["crop_ratio"])),
        A.HorizontalFlip(p=a["horizontal_flip_p"]),
        A.Rotate(limit=a["rotate_limit"], border_mode=cv2.BORDER_REFLECT_101, p=a["rotate_p"]),
        A.RandomBrightnessContrast(brightness_limit=a["brightness_limit"], contrast_limit=a["contrast_limit"], p=a["brightness_contrast_p"]),
        A.ColorJitter(brightness=a["jitter_brightness"], contrast=a["jitter_contrast"], saturation=a["jitter_saturation"], hue=a["jitter_hue"], p=a["jitter_p"]),
        normalize(), ToTensorV2(),
    ], seed=settings.seed)
    evaluation = A.Compose([A.Resize(height=settings.image_size, width=settings.image_size), normalize(), ToTensorV2()], seed=settings.seed)
    return train, evaluation


class ChiliDataset:

    def __init__(self, records, transform, dataset_dir):
        self.records = records
        self.transform = transform
        self.dataset_dir = Path(dataset_dir)

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        import cv2
        record = self.records[index]
        path = self.dataset_dir / record['path']
        image = cv2.imread(str(path))
        if image is None:
            raise ValueError(f'Gagal membaca gambar: {path}')
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        return (self.transform(image=image)['image'], record['label'])


def metrics(targets, predictions, num_classes):
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support
    precision, recall, f1, _ = precision_recall_fscore_support(targets, predictions, labels=list(range(num_classes)), average='macro', zero_division=0)
    return {'accuracy': float(accuracy_score(targets, predictions)), 'macro_precision': float(precision), 'macro_recall': float(recall), 'macro_f1': float(f1)}


def run_epoch(model, loader, criterion, device, num_classes, optimizer=None):
    import torch
    training = optimizer is not None
    model.train(training)
    loss_sum, weight_sum = (0.0, 0.0)
    targets, predictions = ([], [])
    with torch.set_grad_enabled(training):
        for images, labels in loader:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            if training:
                optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            summed_loss = criterion(logits, labels)
            denominator = criterion.weight[labels].sum()
            loss = summed_loss / denominator
            if not torch.isfinite(loss).item():
                raise RuntimeError('Loss tidak finite; pelatihan dihentikan sebelum optimizer.step().')
            if training:
                loss.backward()
                optimizer.step()
            loss_sum += summed_loss.detach().item()
            weight_sum += denominator.item()
            targets.extend(labels.detach().cpu().tolist())
            predictions.extend(logits.detach().argmax(1).cpu().tolist())
    result = metrics(targets, predictions, num_classes)
    result['loss'] = loss_sum / weight_sum
    return (result, targets, predictions)


def train_model(model, loaders, criterion, device, classes, output, max_epochs, settings, head_modules, metadata):
    import numpy as np
    import torch
    if max_epochs < 1:
        raise ValueError('Jumlah epoch harus minimal 1.')
    optimizer = torch.optim.Adam(configure_full_finetuning(model, head_modules, settings), weight_decay=settings.weight_decay)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=settings.scheduler_factor, patience=settings.scheduler_patience)
    history = []
    best = {'macro_f1': -float('inf'), 'epoch': 0}
    stale = 0
    checkpoint_path = output / f'best_{settings.model}_full_finetune.pth'
    total = sum((p.numel() for p in model.parameters()))
    trainable = sum((p.numel() for p in model.parameters() if p.requires_grad))
    print(f'\nFull fine-tuning: {trainable:,}/{total:,} parameter dilatih sejak epoch pertama')
    for epoch in range(1, max_epochs + 1):
        rates = {g['name']: float(g['lr']) for g in optimizer.param_groups}
        train, _, _ = run_epoch(model, loaders['train'], criterion, device, len(classes), optimizer)
        val, _, _ = run_epoch(model, loaders['val'], criterion, device, len(classes))
        if not all((np.isfinite(v) for v in (*train.values(), *val.values()))):
            raise RuntimeError('Loss/metrik tidak finite; periksa data dan konfigurasi.')
        improved = val['macro_f1'] > best['macro_f1'] + settings.min_delta
        if improved:
            best.update(macro_f1=val['macro_f1'], epoch=epoch)
            stale = 0
        else:
            stale += 1
        row = {'epoch': epoch, 'lr_classifier_used': rates['classifier'], 'lr_backbone_used': rates['backbone'], 'trainable_parameters': trainable, 'val_improved': improved, 'epochs_without_improvement': stale, 'early_stopping_patience': settings.patience, 'best_val_macro_f1_so_far': best['macro_f1'], 'best_epoch_so_far': best['epoch'], **{f'train_{k}': v for k, v in train.items()}, **{f'val_{k}': v for k, v in val.items()}}
        history.append(row)
        save_json(output / 'history.json', history)
        with open(output / 'history.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(history[0]))
            writer.writeheader()
            writer.writerows(history)
        scheduler.step(val['macro_f1'])
        if improved:
            save_checkpoint(model, classes, row, checkpoint_path, settings, metadata)
        status = f'Ada peningkatan; counter direset {stale}/{settings.patience}' if improved else f'Tidak ada peningkatan {stale}/{settings.patience}'
        print(f"Epoch {epoch:03d}/{max_epochs} | train loss {train['loss']:.4f} acc {train['accuracy']:.2%} | val loss {val['loss']:.4f} acc {val['accuracy']:.2%} F1 {val['macro_f1']:.8f} | {status} | terbaik {best['macro_f1']:.8f} pada epoch {best['epoch']} | LR backbone {rates['backbone']:.2e}, classifier {rates['classifier']:.2e}", flush=True)
        save_json(output / 'training_status.json', {'status': 'running', 'epochs_requested': max_epochs, 'epochs_completed': epoch, 'best_epoch': best['epoch'], 'best_val_macro_f1': best['macro_f1'], 'epochs_without_improvement': stale, 'patience': settings.patience, 'monitor': 'val_macro_f1', 'min_delta': settings.min_delta})
        if stale >= settings.patience:
            print(f"EARLY STOPPING pada epoch {epoch}/{max_epochs}: tidak ada peningkatan validation macro-F1 selama {stale}/{settings.patience} epoch berturut-turut. Checkpoint terbaik: epoch {best['epoch']} (F1 {best['macro_f1']:.8f}).", flush=True)
            break
    early_stopped = stale >= settings.patience
    save_json(output / 'training_status.json', {'status': 'completed', 'stop_reason': 'early_stopping' if early_stopped else 'max_epochs_reached', 'epochs_requested': max_epochs, 'epochs_completed': len(history), 'best_epoch': best['epoch'], 'best_val_macro_f1': best['macro_f1'], 'epochs_without_improvement': stale, 'patience': settings.patience, 'monitor': 'val_macro_f1', 'min_delta': settings.min_delta})
    if not early_stopped:
        print(f"TRAINING SELESAI: batas {max_epochs} epoch tercapai. Checkpoint terbaik: epoch {best['epoch']} (F1 {best['macro_f1']:.8f}).", flush=True)
    return (history, best, checkpoint_path)
