# Project conventions

Run from a full Git checkout with Python 3.12. Activate .venv and install requirements.lock as in README.md.
Run `ruff format --check . && ruff check . && mypy patchpilot evaluator && python -m pytest -q`.
Run the README demo after retrieval changes. Keep the original fixture revision reachable. Never execute imported source. Keep expected paths inside evaluator and out of features. Bump index version for incompatible changes. Preserve observed reports and update PROGRESS.md. Commit coherent milestones with the configured user identity and no AI attribution.
