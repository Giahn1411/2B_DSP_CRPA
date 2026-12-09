# Baseline data

Place baseline data and its data manifest here.

- `B0_baseline_2jam.npz`: measured samples + metadata (interface 1.0.0), 4 x 20460 complex64.
- `B0_baseline_2jam_truth.npz`: ground truth for the evaluator.
- `MANIFEST.md` / `manifest.json`: file list, config, seed, description (auto-generated).

Regenerate: `python -m src.data_generator.baseline.generate`. Model: [docs/data-model.md](../../docs/data-model.md).
