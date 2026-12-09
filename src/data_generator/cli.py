"""Command-line front end shared by the baseline and advanced generators."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from src.common.crpa_core import save_dataset
from src.data_generator.scenario import simulate


def generate_from_config(cfg_path: Path, out_dir: Path, seed: int | None) -> Path:
    cfg = yaml.safe_load(Path(cfg_path).read_text(encoding="utf-8"))
    seed = int(cfg.get("seed", 0) if seed is None else seed)
    X, meta, truth = simulate(cfg, seed)
    meta["config_file"] = str(cfg_path)
    out = Path(out_dir) / f"{meta['dataset_id']}.npz"
    save_dataset(out, X, meta, truth)
    print(f"[generator] {cfg_path} -> {out}  shape={X.shape}  seed={seed}")
    return out


def write_manifest(out_dir: Path, items: list[dict]) -> None:
    lines = ["# Data manifest (auto-generated)", "",
             "| File | Truth file | Config | Seed | Description |", "|---|---|---|---|---|"]
    for it in items:
        lines.append(f"| `{it['file']}` | `{it['truth']}` | `{it['config']}` | {it['seed']} | {it['description']} |")
    (Path(out_dir) / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (Path(out_dir) / "manifest.json").write_text(json.dumps(items, indent=2, ensure_ascii=False),
                                                 encoding="utf-8")


def main(kind: str, default_cfg: str, default_out: str) -> None:
    ap = argparse.ArgumentParser(description=f"CRPA {kind} data generator")
    ap.add_argument("--config", default=default_cfg,
                    help="YAML config file, or a folder of YAML configs")
    ap.add_argument("--out", default=default_out, help="output folder")
    ap.add_argument("--seed", type=int, default=None, help="override the seed in the config")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfgs = sorted(cfg_path.glob("*.yaml")) if cfg_path.is_dir() else [cfg_path]
    items = []
    for c in cfgs:
        out = generate_from_config(c, Path(args.out), args.seed)
        cfg = yaml.safe_load(c.read_text(encoding="utf-8"))
        items.append({"file": out.name, "truth": out.stem + "_truth.npz", "config": str(c),
                      "seed": args.seed if args.seed is not None else cfg.get("seed", 0),
                      "description": cfg.get("description", "")})
    write_manifest(Path(args.out), items)
