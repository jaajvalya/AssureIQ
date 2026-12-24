.PHONY: setup run set-password seed reseed test verify audit-pack check-syntax

PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
HOST ?= 127.0.0.1
PORT ?= 8787
PERIOD ?= 2026-Q4

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install --quiet -r requirements.txt

run:
	$(PYTHON) scripts/start_server.py --host $(HOST) --port $(PORT)

set-password:
	$(PYTHON) scripts/set_password.py

seed:
	$(PYTHON) scripts/seed_db.py

reseed:
	$(PYTHON) scripts/seed_db.py --force

test:
	$(PYTHON) -m unittest discover -s tests -v

verify:
	$(PYTHON) scripts/verify_integrity.py

audit-pack:
	$(PYTHON) scripts/export_audit_pack.py --period $(PERIOD) --format zip

check-syntax:
	$(PYTHON) -m compileall -q app scripts tests
	@echo "All Python modules compiled cleanly."
