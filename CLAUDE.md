# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is a **training repository** for the CISIA Sprint 3 course (predictive maintenance
on "InduSense" sensor data). It is not an ordinary product codebase: the course is
delivered as a sequence of twelve half-day milestones ("jalons"), each published as a
read-only branch `jalon/01` … `jalon/12` (see [`FORMATION/PLAN_JALONS.md`](FORMATION/PLAN_JALONS.md)).
Learners work on a personal branch and pull in the current jalon at the start of each
half-day via `scripts/formation/mettre_a_niveau.{ps1,sh}`.

**Do not explore, merge, or reveal content from a jalon branch beyond the one the user is
currently on** (check [`FORMATION/JALON_ACTUEL.md`](FORMATION/JALON_ACTUEL.md)) — later
jalons contain solutions to exercises the learner hasn't reached yet. If asked to look
ahead, say so explicitly instead of doing it silently.

## Commands

```bash
uv sync --frozen --extra dev      # install locked deps (Python 3.13 required)
uv run pytest -q                  # run tests
uv run pytest tests/test_temporal.py::test_temporal_features_do_not_use_current_value  # single test
uv run ruff check .               # lint
uv run black --check .            # format check (drop --check to auto-format)
uv run indusense --help           # CLI entrypoint sanity check
```

Equivalent `make` targets: `make install`, `make test`, `make lint`, `make format-check`,
`make check` (runs all four). CI (`.github/workflows/ci.yml`) runs the same `check` sequence
on push/PR to `main`.

The `indusense` CLI (Typer) commands, run in this order to reproduce the pipeline:

```bash
uv run indusense check-data   # load raw sources, print row/machine counts and panne rate
uv run indusense build-gold   # write data/gold/gold_dataset.csv
uv run indusense train        # train RandomForest -> artifacts/models/rf.joblib + metadata
uv run indusense predict      # score latest observation per machine
```

## Architecture

Pipeline: `data/raw/*` (heterogeneous formats) → `data/loaders.py` (normalize + join) →
`features/temporal.py` (leakage-safe features) → `models/tabular.py` (train/predict) →
`cli.py` (orchestration, wired via `config.py` settings).

- **`config.py`** — single `Settings` (pydantic-settings, env prefix `INDUSENSE_`, reads
  `.env`) holding `data_dir`, `gold_dir`, `model_dir`, `target_col` (`panne`),
  `incident_window_hours`, `random_seed`. All commands default to these paths.
- **`data/loaders.py`** — the raw sources are deliberately inconsistent: temperature uses
  `;`-separated CSV with `MACH-01`-style IDs, pressure uses TSV with `MACH_01`-style IDs,
  incidents use `M-06`/`M-2`-style IDs plus split `date`/`time` columns, and `machine.sql`
  is parsed with a regex (not a SQL engine). `normalize_machine_id` is the single point that
  reconciles all of these into `MACH-0N`. `build_dataset` joins temperature/pressure with
  `pd.merge_asof(..., by="machine", direction="nearest", tolerance=...)` — the `by="machine"`
  is load-bearing; without it one machine's rows can be matched to another machine's pressure
  reading. The binary target `panne` is derived by flagging any sensor row that falls inside
  `incident_window_hours` before a logged incident.
- **`features/temporal.py`** — adds lag and rolling-mean features per machine. Every rolling
  window is shifted by 1 before aggregating (`series.shift(1).rolling(window).mean()`)
  specifically to avoid leaking the current row's value into its own features; preserve that
  pattern when adding new temporal features. `tests/test_temporal.py` encodes this invariant
  and should stay green.
- **`models/tabular.py`** — thin wrapper around `RandomForestClassifier`
  (`class_weight="balanced"`); `select_features` drops `machine`/`timestamp`/target before
  fitting/predicting.
- **`cli.py`** — `_load_gold()` is the shared pipeline (load → join → temporal features →
  dropna) used by `check-data`, `build-gold`, `train`, and `predict`; keep new commands
  consistent with it rather than re-deriving the dataset differently.

## Conventions

- `ruff` (`E,F,I,UP,B`) and `black`, both at line-length 100, target py313; enforced by
  `.pre-commit-config.yaml` (which also runs `gitleaks`) and CI.
- Tests live in `tests/`, run against `src/` via `pythonpath = ["src"]` in `pyproject.toml`
  (no editable install needed).
