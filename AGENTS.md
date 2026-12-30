# Project conventions

Run from a full Git checkout with Python 3.12. Activate .venv and install requirements.lock as in README.md.
Run `ruff format --check . && ruff check . && mypy patchpilot evaluator && python -m pytest -q`.
Run the README demo after retrieval changes. Keep the original fixture revision reachable. Never execute imported source. Keep expected paths inside evaluator and out of features. Bump index version for incompatible changes. Preserve observed reports and update PROGRESS.md. Commit coherent milestones with the configured user identity and no AI attribution.

Run `mypy patchpilot evaluator study` and `npm ci --prefix web && npm run build --prefix web`. Start the README server and run `npm run smoke --prefix web` in another shell with Chrome installed. Smoke checks write reviews, so use a disposable local checkout for isolated runs. Keep heavy model downloads and benchmark runs out of CI. Never use the frozen test set to train, choose weights or tune hyperparameters. Keep upstream text, diffs, model weights and SQLite files local.
