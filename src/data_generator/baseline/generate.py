"""Baseline data generator: the common Phase-1 model (ULA, C/A signal, wideband jammers, thermal noise).

Run from the repository root:
    python -m src.data_generator.baseline.generate
    python -m src.data_generator.baseline.generate --config configs/data/baseline.yaml --seed 7
"""
from src.data_generator.cli import main

if __name__ == "__main__":
    main("baseline", "configs/data/baseline.yaml", "data/baseline")
