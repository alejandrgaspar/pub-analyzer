run := uv run
# The documentation's tools, which aren't installed by default.
run_docs := uv run --group docs

typecheck:
	$(run) ty check pub_analyzer tests

lint:
	$(run) ruff check pub_analyzer tests

format:
	$(run) ruff format pub_analyzer tests

dev:
	$(run) textual run --dev pub_analyzer.main:PubAnalyzerApp

console:
	$(run) textual console

debug-console:
	$(run) textual console -x EVENT -x DEBUG -x SYSTEM -x WORKER

test:
	$(run) pytest -vv --block-network

test-record:
	$(run) pytest --record-mode=once -n 0

coverage:
	$(run) pytest --block-network --cov --cov-report=term-missing

# Coverage excluding the cassette-backed integration test, to track how much
# of the codebase is reachable without recorded network traffic.
coverage-offline:
	$(run) pytest --block-network --cov --cov-report=term-missing \
		--ignore=tests/internal/test_make_report.py

docs-serve:
	$(run_docs) zensical serve

# Screenshots of the User Guide, taken from the app against the live OpenAlex API.
docs-screenshots:
	$(run_docs) python scripts/docs_screenshots.py

docs-clean-screenshot-cache:
	rm -rf .screenshot_cache

docs-build: docs-clean-screenshot-cache
	$(run_docs) zensical build --clean
