"""Periksa kesamaan konfigurasi dan split tanpa memulai training."""
import argparse
import json
from dataclasses import asdict

from experiment_config import load_settings
from training_core import SUPPORTED_MODELS, build_model, configure_full_finetuning, get_split, make_transforms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-models", action="store_true",
                        help="Tambahkan pemeriksaan arsitektur dan forward CPU; tanpa unduh pretrained atau training")
    args = parser.parse_args()
    settings = [load_settings(model) for model in SUPPORTED_MODELS]
    reference = None
    for cfg in settings:
        current = asdict(cfg)
        current.pop("model")
        current.pop("output_root")
        if reference is None:
            reference = current
        if current != reference:
            raise ValueError(f"Konfigurasi {cfg.model} berbeda dari model lain.")
    print("KONFIGURASI KELIMA MODEL SAMA")
    print("Epoch maksimum :", settings[0].epochs)
    print("Batch size     :", settings[0].batch_size)
    print("Ukuran input   :", settings[0].image_size)
    print("Dropout head   :", settings[0].classifier_dropout)
    print("Mean / std     :", settings[0].mean, "/", settings[0].std)
    print("LR             :", settings[0].backbone_lr, "/", settings[0].classifier_lr)
    print("Aturan LR head : hanya layer output terakhir")
    print("Manifest       :", settings[0].split_file)
    print("Split SHA256   :", settings[0].split_sha256)
    print("Protocol SHA256:", settings[0].protocol_sha256)
    classes, _ = get_split(settings[0])
    for cfg in settings:
        print(f"  {cfg.model}: SIAP; hasil di {cfg.output_root}")
    if args.check_models:
        import albumentations as A
        import torch
        torch.set_num_threads(1)
        transforms_reference = None
        for cfg in settings:
            train, evaluation = make_transforms(cfg)
            transforms = json.dumps({"train": A.to_dict(train), "evaluation": A.to_dict(evaluation)}, sort_keys=True)
            if transforms_reference is None:
                transforms_reference = transforms
            if transforms != transforms_reference:
                raise ValueError(f"Transformasi {cfg.model} berbeda.")
            model, heads, metadata = build_model(cfg, len(classes), pretrained=False)
            groups = configure_full_finetuning(model, heads, cfg)
            if metadata["classifier_dropout"] != cfg.classifier_dropout or len(groups[1]["params"]) != 2:
                raise ValueError("Dropout atau kelompok parameter classifier tidak sesuai.")
            model.eval()
            with torch.inference_mode():
                output = model(torch.zeros(1, 3, cfg.image_size, cfg.image_size))
            if tuple(output.shape) != (1, len(classes)):
                raise ValueError(f"Output {cfg.model} salah: {tuple(output.shape)}")
            print(f"  CHECK MODEL {cfg.model}: OK; output {tuple(output.shape)}; semua parameter trainable")
            del model, heads, groups, output
    print("\nPemeriksaan selesai. Training belum dijalankan.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError) as error:
        raise SystemExit(f"Pemeriksaan gagal: {error}") from error
