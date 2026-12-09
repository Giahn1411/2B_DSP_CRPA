# Artifacts

Place run results, plots, demo images, experiment logs, and other evidence here.

Do not use this folder as a replacement for source code or work logs. Each artifact should include a short description of how it was generated.

| Path | Content | How it was generated |
|---|---|---|
| `results/summary.md`, `summary.csv`, `summary.json` | metrics of 6 methods x 7 datasets | `python -m src.evaluator.benchmark --data data/baseline data/advanced --out artifacts/results` |
| `results/<dataset>__<method>.npz` | result files (weights + acquisition estimates) | same command |
| `figures/<dataset>_beam_pattern.png` | beam patterns of DAS, PI, NLMS, MVDR | `python -m src.evaluator.plot --data <dataset.npz>` |
| `figures/<dataset>_acquisition.png` | C/A acquisition: 1 element vs DAS vs PI | same |
| `figures/<dataset>_nlms_convergence.png` | NLMS output power over time | same |

All of it is reproduced by `bash run_all.sh` (fixed seeds).
