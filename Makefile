.PHONY: lint typecheck check format

lint:
	uv run ruff check packages/

format:
	uv run ruff format packages/
	uv run ruff check packages/ --fix

typecheck:
	uv run pyright packages/

check: lint typecheck

setup:
	uv sync
	chmod +x tools/*.py