PY = .venv/bin/python

.PHONY: setup reproduce check live serve

setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt
	pnpm install --frozen-lockfile
	@command -v chromium >/dev/null || $(PY) -m playwright install chromium

reproduce: setup
	$(PY) -m bike.train
	$(MAKE) check

check:
	$(PY) -m pytest -q
	$(PY) scripts/audit.py
	pnpm test
	pnpm build
	$(PY) scripts/browser.py

live:
	$(PY) scripts/browser.py --live

serve:
	$(PY) -m http.server 4173 --directory docs --bind 127.0.0.1
