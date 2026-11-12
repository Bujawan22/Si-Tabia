"""Muat satu sumber konfigurasi dan manifest yang sama untuk semua model."""
import contextlib
import hashlib
import io
import json
from pathlib import Path

from training_core import SUPPORTED_MODELS, TrainConfig, get_split

CONFIG_FILE = Path(__file__).with_name("shared_config.json")


def read_protocol(path=CONFIG_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_settings(model, path=CONFIG_FILE):
    if model not in SUPPORTED_MODELS:
        raise ValueError(f"Model tidak didukung: {model}")
    path = Path(path).expanduser().resolve()
    protocol = read_protocol(path)
    if set(protocol) != {"protocol_name", "dataset_dir", "split_file", "result_root",
                         "expected_class_count", "training", "normalization", "augmentation"}:
        raise ValueError("Struktur shared_config.json tidak sesuai contoh paket ini.")
    def resolve_location(value):
        location = Path(value).expanduser()
        return (location if location.is_absolute() else path.parent / location).resolve()

    split = resolve_location(protocol["split_file"])
    if not split.is_file():
        raise FileNotFoundError(f"Manifest bersama belum ada: {split}. Selesaikan langkah pertama.")
    split_sha = hashlib.sha256(split.read_bytes()).hexdigest()
    payload = {"shared_config": protocol, "split_sha256": split_sha}
    protocol_sha = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                              ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()
    normalization = protocol["normalization"]
    kwargs = dict(protocol["training"])
    kwargs["ratios"] = tuple(kwargs["ratios"])
    settings = TrainConfig(
        model=model, dataset_dir=resolve_location(protocol["dataset_dir"]), split_file=split,
        output_root=resolve_location(protocol["result_root"])/f"protocol_{protocol_sha[:12]}"/model,
        normalization="shared", mean_values=tuple(normalization["mean"]),
        std_values=tuple(normalization["std"]), max_pixel_value=normalization["max_pixel_value"],
        augmentation=protocol["augmentation"], protocol_file=path,
        protocol_sha256=protocol_sha, split_sha256=split_sha, **kwargs,
    ).resolved()
    settings.validate()
    with contextlib.redirect_stdout(io.StringIO()):
        classes, _ = get_split(settings)
    if len(classes) != protocol["expected_class_count"]:
        raise ValueError(f"Dataset memiliki {len(classes)} kelas; protokol meminta {protocol['expected_class_count']}.")
    return settings
