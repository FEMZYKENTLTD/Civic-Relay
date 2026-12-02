PYTHON ?= python
.PHONY: serve test check replay bench ui contracts
serve:
	$(PYTHON) -m civicrelay serve
test:
	$(PYTHON) -m pytest -q --cov=civicrelay
check:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m scripts.contracts --check
replay:
	$(PYTHON) -m scripts.verify_replay
bench:
	$(PYTHON) -m scripts.benchmark
ui:
	$(PYTHON) -m scripts.browser_smoke
contracts:
	$(PYTHON) -m scripts.contracts
