"""Đọc/ghi gói dữ liệu kiểm thử và xuất JSON kết quả cho lab t4d28."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import numpy as np


@dataclass
class EvalPack:
    path: Path
    meta: dict
    manifests: dict
    replay: dict[str, np.ndarray]
    openloop: dict[str, np.ndarray]
    scenarios: dict[str, np.ndarray]
    candidates: dict


def _npz_dict(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k].copy() for k in z.files}


def load_pack(path: Path) -> EvalPack:
    path = Path(path)
    meta_path = path / "meta.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"Chưa có dữ liệu tại {path}: chạy python run.py gen-data")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    manifests = json.loads((path / "manifests.json").read_text(encoding="utf-8"))
    candidates = json.loads((path / "candidates.json").read_text(encoding="utf-8"))
    return EvalPack(
        path=path,
        meta=meta,
        manifests=manifests,
        replay=_npz_dict(path / "replay_logs.npz"),
        openloop=_npz_dict(path / "openloop_windows.npz"),
        scenarios=_npz_dict(path / "scenarios.npz"),
        candidates=candidates,
    )


def check_hashes(path: Path) -> list[str]:
    path = Path(path)
    meta = json.loads((path / "meta.json").read_text(encoding="utf-8"))
    bad = []
    for rel, digest in meta.get("files_sha256", {}).items():
        p = path / rel
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            bad.append(rel)
    return bad


def _clean_json(obj):
    if isinstance(obj, np.ndarray):
        return [_clean_json(v) for v in obj.tolist()]
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isinf(v):
            return 1e9
        return round(v, 6) if np.isfinite(v) else None
    if isinstance(obj, (np.integer, int)) and not isinstance(obj, bool):
        return int(obj)
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, dict):
        return {str(k): _clean_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean_json(v) for v in obj]
    return obj


import math  # noqa: E402


def write_json(path: Path, data: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean_json(data), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
