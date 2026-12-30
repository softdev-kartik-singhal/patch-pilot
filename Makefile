PYTHON ?= python3.12
PY := .venv/bin/python
.PHONY: setup web demo check serve history study dense smoke

setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.lock
	npm ci --prefix web

web:
	npm run build --prefix web

demo:
	$(PY) -m patchpilot index
	$(PY) -m patchpilot evaluate

check: web
	.venv/bin/ruff format --check .
	.venv/bin/ruff check .
	.venv/bin/mypy patchpilot evaluator study
	$(PY) -m pytest -q

serve: web
	$(PY) -m uvicorn patchpilot.api:create --factory --host 127.0.0.1 --port 8017

history:
	$(PY) -m study.fetch

study:
	$(PY) -m study.benchmark --encoder .patchpilot/missing

dense:
	OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false $(PY) -m study.benchmark --encoder .patchpilot/codebert --sklearn

smoke:
	npm run smoke --prefix web

.PHONY: verify-release
verify-release:
	$(PY) -m study.benchmark --encoder .patchpilot/missing --verify docs/release.json > .patchpilot/replay-offline.json
	OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false $(PY) -m study.benchmark --encoder .patchpilot/codebert --sklearn --verify docs/codebert.json > .patchpilot/replay-dense.json
