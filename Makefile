.PHONY: install test lint typecheck check

install:
	uv sync --all-groups

test:
	uv run pytest

lint:
	uv run ruff check .

typecheck:
	uv run python tools/typecheck.py

check: lint typecheck test

