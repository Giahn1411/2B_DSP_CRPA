"""Advanced data generator: Phase-1 model plus realistic effects chosen by the team
(moving jammer, RF channel mismatch, Doppler + CW jammer, more jammers than M-1, ADC limits).

Run from the repository root (one config, or the whole folder):
    python -m src.data_generator.advanced.generate
    python -m src.data_generator.advanced.generate --config configs/data/advanced/A1_moving_jammer.yaml
"""
from src.data_generator.cli import main

if __name__ == "__main__":
    main("advanced", "configs/data/advanced", "data/advanced")
