# Data generator

Place the baseline and advanced data-generator source code here.

- `baseline/`: data following the common model defined in Phase 1.
- `advanced/`: extensions designed by the team.

Each generator must have a configuration, a reproducible seed, and run instructions.

## Implementation (CRPA)

| File | Role |
|---|---|
| `scenario.py` | the simulator: ULA steering vectors, C/A signal with Doppler, wideband/CW jammers (fixed or moving), RF channel mismatch, thermal noise, ADC quantisation |
| `cli.py` | shared command-line front end, writes the dataset, its `_truth.npz` and `MANIFEST.md` / `manifest.json` |
| `baseline/generate.py` | baseline generator, default config `configs/data/baseline.yaml` -> `data/baseline/` |
| `advanced/generate.py` | advanced generator, default configs `configs/data/advanced/*.yaml` -> `data/advanced/` |

Configuration: one YAML file per dataset (`name`, `description`, `seed`, `array`, `sampling`, `satellite`, `jammers`, `impairments`). Missing fields take the defaults in `scenario.DEFAULTS`.
Reproducible seed: `seed` in the YAML, or `--seed` on the command line (overrides it).

```text
python -m src.data_generator.baseline.generate
python -m src.data_generator.advanced.generate
python -m src.data_generator.advanced.generate --config configs/data/advanced/A3_doppler_cw.yaml --seed 1
```

Model description and justification: [docs/data-model.md](../../docs/data-model.md).
