"""Laporan bersama untuk seluruh backbone klasifikasi daun cabai.

Dari training: evaluate_and_report(...).
Cetak ulang tanpa training: python experiment_report.py --run-dir /folder/satu_run
Mode cetak ulang hanya membutuhkan pustaka standar Python dan JSON hasil run.
"""
import argparse
import csv
import json
import time
from pathlib import Path

NOT_RECORDED = "Tidak dicatat"


def read_json(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream)


def save_json(path, value):
    Path(path).write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _display(value):
    return NOT_RECORDED if value is None else str(value)


def _number(value, digits):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:.{digits}f}"
    return _display(value)


def classification_text(report, classes):
    """Format classification_report output_dict tanpa mengimpor sklearn."""
    if not classes or len(classes) != len(set(classes)):
        raise ValueError("Daftar kelas harus berisi nama kelas unik dan tidak kosong.")
    width = max(20, *(len(name) for name in classes))
    lines = [f"{'':>{width}}  {'precision':>10} {'recall':>10} {'f1-score':>10} {'support':>10}", ""]
    total = 0
    for name in classes:
        if name not in report:
            raise ValueError(f"Metrik kelas tidak tersedia: {name}")
        row = report[name]
        count = int(row["support"])
        total += count
        lines.append(f"{name:>{width}}  {row['precision']:10.4f} {row['recall']:10.4f} "
                     f"{row['f1-score']:10.4f} {count:10d}")
    lines.append("")
    if "accuracy" in report:
        lines.append(f"{'accuracy':>{width}}  {'':>10} {'':>10} {report['accuracy']:10.4f} {total:10d}")
    for name in ("micro avg", "macro avg", "weighted avg", "samples avg"):
        if name in report:
            row = report[name]
            lines.append(f"{name:>{width}}  {row['precision']:10.4f} {row['recall']:10.4f} "
                         f"{row['f1-score']:10.4f} {int(row['support']):10d}")
    return "\n".join(lines) + "\n"


def format_evaluation_report(config, summary, report):
    """Gunakan metadata aktual; field yang hilang tidak diisi dengan asumsi."""
    split_counts = config.get("split_counts", {})
    model = _display(config.get("model"))
    if config.get("variant") is not None:
        model += f" (varian {config['variant']})"
    scheduler = config.get("scheduler", NOT_RECORDED)
    lines = [
        "LAPORAN EKSPERIMEN KLASIFIKASI DAUN CABAI", "=" * 72,
        "KONFIGURASI TRAINING",
        f"Model                    : {model}",
        f"Pretrained weights       : {_display(config.get('pretrained_weights'))}",
        f"Strategi                 : {_display(config.get('strategy'))}",
        f"Epoch maksimum           : {_display(config.get('epochs'))}",
        f"Batch size               : {_display(config.get('batch_size'))}",
        f"Learning rate awal       : backbone={_display(config.get('backbone_lr'))}, classifier={_display(config.get('classifier_lr'))}",
        f"Optimizer                : {_display(config.get('optimizer'))}; weight_decay={_display(config.get('weight_decay'))}",
        f"Loss                     : {_display(config.get('loss'))}",
        f"Scheduler                : {json.dumps(scheduler, ensure_ascii=False, allow_nan=False)}",
        f"Early stopping           : monitor={_display(config.get('selection_metric'))}; patience={_display(config.get('patience'))}; min_delta={_display(summary.get('early_stopping_min_delta'))}",
        f"Ukuran input             : {_display(config.get('image_size'))} x {_display(config.get('image_size'))}",
        f"Mean / std               : {_display(config.get('mean'))} / {_display(config.get('std'))}",
        f"Seed training / split    : {_display(config.get('seed'))} / {_display(config.get('split_seed'))}",
        f"Jumlah train / val / test: {_display(split_counts.get('train'))} / {_display(split_counts.get('val'))} / {_display(split_counts.get('test'))}",
        f"Device / GPU             : {_display(config.get('device'))} / {_display(config.get('gpu'))}",
        f"Manifest split           : {_display(config.get('split_file'))}",
    ]
    for key, label in (
        ("protocol_sha256", "Protocol SHA256"), ("split_sha256", "Split SHA256"),
        ("model_library", "Library model"), ("timm", "Versi timm"),
        ("classifier_layer", "Layer classifier"), ("classifier_lr_scope", "Cakupan LR classifier"),
        ("classifier_dropout", "Dropout classifier"), ("normalization_policy", "Kebijakan normalisasi"),
        ("evaluation_resize", "Resize evaluasi"),
    ):
        if key in config:
            lines.append(f"{label:<25}: {_display(config[key])}")
    lines += [
        "", "HASIL PELATIHAN",
        f"Epoch dijalankan         : {_display(summary.get('epochs_completed'))} / {_display(config.get('epochs'))}",
        f"Alasan berhenti          : {_display(summary.get('stop_reason'))}",
        f"Epoch checkpoint terbaik : {_display(summary.get('best_epoch'))}",
        f"Validation macro-F1      : {_number(summary.get('best_val_macro_f1'), 8)}",
        f"Durasi training (detik)  : {_number(summary.get('training_seconds'), 2)}",
        "", "CLASSIFICATION REPORT - TEST (CHECKPOINT TERBAIK)", "-" * 72,
        report.rstrip(), "", "METRIK TEST LENGKAP",
        json.dumps(summary.get("test", NOT_RECORDED), indent=2, ensure_ascii=False, allow_nan=False),
        "", "EFISIENSI",
        json.dumps(summary.get("efficiency", NOT_RECORDED), indent=2, ensure_ascii=False, allow_nan=False),
        "", "KONFIGURASI LENGKAP RUN (TERMASUK VERSI DEPENDENSI)",
        json.dumps(config, indent=2, ensure_ascii=False, allow_nan=False),
    ]
    return "\n".join(lines) + "\n"


def export_report(run_dir, *, announce=True, reprint=False):
    """Baca hasil tersimpan, tulis laporan lengkap dan opsional cetak.

    Tidak memuat checkpoint/model, mengubah prediksi, atau mengukur ulang benchmark.
    reprint=True membuat file *_lengkap agar laporan asli run lama tetap ada.
    """
    root = Path(run_dir).expanduser().resolve()
    config = dict(read_json(root / "config.json"))
    summary = dict(read_json(root / "summary.json"))
    report_dict = read_json(root / "classification_report.json")
    status_path = root / "training_status.json"
    status = read_json(status_path) if status_path.exists() else {}
    for key in ("stop_reason", "epochs_completed", "best_epoch", "best_val_macro_f1"):
        if key in status:
            summary.setdefault(key, status[key])
    if "min_delta" in status:
        summary.setdefault("early_stopping_min_delta", status["min_delta"])
    if "monitor" in status:
        config.setdefault("selection_metric", status["monitor"])
    if "patience" in status:
        config.setdefault("patience", status["patience"])
    if "split_counts" not in config and (root / "split.json").exists():
        split = read_json(root / "split.json")
        config["split_counts"] = {key: len(split[key]) for key in ("train", "val", "test")}
    if "augmentations" not in config and (root / "augmentations.json").exists():
        config["augmentations"] = read_json(root / "augmentations.json")
    classes = config.get("class_names")
    if not classes and (root / "classes.json").exists():
        classes = read_json(root / "classes.json")["class_names"]
    if not classes:
        excluded = {"accuracy", "micro avg", "macro avg", "weighted avg", "samples avg"}
        classes = [name for name, value in report_dict.items()
                   if name not in excluded and isinstance(value, dict)]
    text = format_evaluation_report(config, summary, classification_text(report_dict, classes))
    suffix = "_lengkap" if reprint else ""
    text_path = root / f"classification_report{suffix}.txt"
    json_path = root / f"experiment_report{suffix}.json"
    text_path.write_text(text, encoding="utf-8")
    save_json(json_path, {"config": config, "summary": summary,
                          "training_status": status, "classification_report": report_dict})
    if announce:
        print("\n" + text, flush=True)
        print(f"Laporan TXT: {text_path}", flush=True)
        print(f"Laporan JSON: {json_path}", flush=True)
    return text, text_path, json_path


def save_plots(history, cm, classes, output, title):
    """Grafik membutuhkan NumPy/Matplotlib; mode cetak ulang tidak memakainya."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    for metric, label in (("loss", "Weighted loss"), ("accuracy", "Accuracy"), ("macro_f1", "Macro F1")):
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot([row["epoch"] for row in history], [row[f"train_{metric}"] for row in history], label="Train")
        ax.plot([row["epoch"] for row in history], [row[f"val_{metric}"] for row in history], label="Validation")
        ax.set(xlabel="Epoch", ylabel=label, title=f"{title}: {label}")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(output / f"{metric}_curve.png", dpi=200)
        plt.close(fig)
    for normalized in (False, True):
        totals = cm.sum(axis=1, keepdims=True)
        values = np.divide(cm, totals, out=np.zeros_like(cm, dtype=float), where=totals != 0) if normalized else cm
        fig, ax = plt.subplots(figsize=(max(8, len(classes)), max(6, len(classes) * 0.8)))
        im = ax.imshow(values, cmap="Blues", vmin=0, vmax=1 if normalized else None)
        for i in range(len(classes)):
            for j in range(len(classes)):
                label = f"{values[i, j]:.1%}" if normalized else str(cm[i, j])
                ax.text(j, i, label, ha="center", va="center",
                        color="white" if values[i, j] > values.max() / 2 else "black")
        ax.set(xticks=range(len(classes)), yticks=range(len(classes)),
               xticklabels=classes, yticklabels=classes, xlabel="Predicted", ylabel="Actual",
               title="Confusion matrix" + (" — normalized by actual class" if normalized else ""))
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
        fig.colorbar(im, ax=ax)
        fig.tight_layout()
        filename = "confusion_matrix_normalized.png" if normalized else "confusion_matrix.png"
        fig.savefig(output / filename, dpi=200)
        plt.close(fig)


def benchmark(model, sample, device, *, warmup=30, repeats=100):
    """Forward saja; FP32 batch 1, input sudah di device, tanpa preprocessing."""
    import numpy as np
    import torch

    if warmup < 0 or repeats < 1:
        raise ValueError("warmup minimal 0 dan repeats minimal 1.")
    model.eval()
    sample = sample.unsqueeze(0).to(device)
    sync = lambda: torch.cuda.synchronize(device) if device.type == "cuda" else None
    durations = []
    with torch.inference_mode():
        for _ in range(warmup):
            model(sample)
        sync()
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
        for _ in range(repeats):
            sync()
            start = time.perf_counter()
            model(sample)
            sync()
            durations.append((time.perf_counter() - start) * 1000)
    return {"batch_size": 1, "precision": "float32", "warmup": warmup, "repeats": repeats,
            "mean_ms": float(np.mean(durations)), "median_ms": float(np.median(durations)),
            "p95_ms": float(np.percentile(durations, 95)),
            "scope": "model forward only; input already on device",
            "peak_cuda_allocated_mb": (torch.cuda.max_memory_allocated(device) / 1024**2
                                       if device.type == "cuda" else None)}


def evaluate_and_report(*, model, test_loader, criterion, device, classes, test_records,
                        output, config, history, best, checkpoint_path, training_seconds,
                        evaluation_fn, benchmark_warmup=30, benchmark_repeats=100):
    """Dipanggil satu kali setelah train/validation selesai.

    evaluation_fn adalah fungsi run_epoch milik training, tanpa optimizer.
    Modul ini memuat checkpoint terbaik, mengevaluasi test, dan mengekspor hasil.
    """
    import numpy as np
    import torch
    from sklearn.metrics import classification_report, confusion_matrix

    output, checkpoint_path = Path(output), Path(checkpoint_path)
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint.get("class_names", classes) != classes:
        raise ValueError("Urutan kelas checkpoint berbeda dari dataset test.")
    model.load_state_dict(checkpoint["model_state_dict"])
    del checkpoint
    # Callback tanpa optimizer mengikuti mode eval dan tidak memperbarui parameter.
    test, targets, predictions = evaluation_fn(model, test_loader, criterion, device, len(classes))
    if not targets or len(targets) != len(predictions) or len(targets) != len(test_records):
        raise ValueError("Jumlah prediksi, target, dan daftar file test harus sama dan tidak kosong.")
    if targets != [record["label"] for record in test_records]:
        raise ValueError("Urutan target tidak sesuai manifest. Test DataLoader harus shuffle=False.")
    labels = list(range(len(classes)))
    report = classification_report(targets, predictions, labels=labels,
                                   target_names=classes, output_dict=True, zero_division=0)
    save_json(output / "classification_report.json", report)
    cm = confusion_matrix(targets, predictions, labels=labels)
    np.savetxt(output / "confusion_matrix.csv", cm, delimiter=",", fmt="%d")
    with (output / "test_predictions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["path", "actual", "predicted"])
        for record, actual, predicted in zip(test_records, targets, predictions):
            writer.writerow([record["path"], classes[actual], classes[predicted]])
    save_plots(history, cm, classes, output,
               f"{config['model']} {config['strategy']}")
    model.zero_grad(set_to_none=True)
    if device.type == "cuda":
        torch.cuda.empty_cache()
    efficiency = benchmark(model, test_loader.dataset[0][0], device,
                           warmup=benchmark_warmup, repeats=benchmark_repeats)
    efficiency.update({"total_parameters": sum(p.numel() for p in model.parameters()),
                       "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
                       "trainable_parameters_scope": "all backbone and classifier parameters",
                       "checkpoint_size_mb": checkpoint_path.stat().st_size / 1024**2})
    status = read_json(output / "training_status.json")
    summary = {"test": test, "best_val_macro_f1": best["macro_f1"], "best_epoch": best["epoch"],
               "stop_reason": status["stop_reason"], "epochs_requested": config["epochs"],
               "epochs_without_improvement": status["epochs_without_improvement"],
               "early_stopping_min_delta": status["min_delta"],
               "strategy": config["strategy"], "epochs_completed": len(history),
               "training_seconds": training_seconds,
               "training_time_scope": "training loop including validation, logging, checkpoints and optimizer setup",
               "efficiency": efficiency}
    save_json(output / "summary.json", summary)
    export_report(output)
    print(f"Hasil tersimpan: {output}", flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True,
                        help="Folder satu run yang berisi config.json, summary.json, classification_report.json")
    args = parser.parse_args()
    try:
        export_report(args.run_dir, reprint=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Gagal membuat laporan: {exc}\n")


if __name__ == "__main__":
    main()
