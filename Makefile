PY := PYTHONDONTWRITEBYTECODE=1 python3

.PHONY: verify test scan retro hooks

verify:
	$(PY) gates/verify.py

test:
	$(PY) -m unittest discover -s tests -v

scan:
	$(PY) gates/secret_scan.py --all-tracked

retro:
	$(PY) gates/retro_mine.py --root . --limit 100

hooks:
	git config core.hooksPath .githooks
	chmod +x .githooks/pre-push scripts/sync-adapters.sh
