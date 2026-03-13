.DEFAULT_GOAL := help

.PHONY: help format check test clean

help:
	@echo "Alvos disponíveis:"
	@echo "  format   Formata o código com ruff"
	@echo "  check    Verifica o código com ruff (sem modificar)"
	@echo "  test     Executa os testes com pytest"
	@echo "  clean    Remove artefatos gerados"

format:
	uv run ruff format .
	uv run ruff check --fix .

check:
	uv run ruff format --check .
	uv run ruff check .

test:
	uv run pytest -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .ruff_cache -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	find . -type f -name "coverage.xml" -delete
	rm -rf htmlcov/

