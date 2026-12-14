PY ?= .venv/bin/python
.PHONY: venv dev test lint demo e2e e2e-ws ddl api web clean

venv:
	python3 -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -r requirements-dev.txt

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check packages apps

demo:
	$(PY) scripts/run_demo.py --seed 42

e2e:
	MOCK_LLM=1 $(PY) scripts/e2e_api.py

web:
	python3 -m http.server 5173 --directory web

seed-identities:
	$(PY) scripts/seed_identities.py

audit-uniqueness:
	$(PY) scripts/audit_uniqueness.py

loadtest:
	MOCK_LLM=1 $(PY) scripts/loadtest.py

release-check:
	$(PY) scripts/release_check.py

check-pwa:
	$(PY) scripts/check_pwa_assets.py

pg-test:
	$(PY) scripts/run_pg_tests.py -q

pg-live:
	$(PY) scripts/check_pg_live.py

llm-quality:
	$(PY) scripts/llm_quality.py

e2e-llm:
	$(PY) scripts/e2e_llm.py

e2e-ws:
	MOCK_LLM=1 $(PY) scripts/e2e_ws.py

ddl:
	MOCK_LLM=1 $(PY) scripts/check_pg_ddl.py

api:
	PYTHONPATH=packages/kernel:apps/api $(PY) -m uvicorn jiazu_api.main:app --reload --port 8000

clean:
	rm -rf .venv dev.db __pycache__ .pytest_cache
