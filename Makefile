export PATH := $(HOME)/.local/bin:$(PATH)

UV = $(HOME)/.local/bin/uv
MAP ?= maps/medium/01_dead_end_trap.txt

.PHONY: install run debug clean lint lint-strict

install:
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "Installing uv..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi
	@command -v uv >/dev/null 2>&1 || { echo "uv installation failed"; exit 1; }
	uv sync

run:
	@printf '\033[38;2;255;255;0m🛸🛸🛸 ...Running fly_in... 🛸🛸🛸 \033[0m\n\n'
	@uv run python fly_in.py $(MAP)

debug:
	uv run python -m pdb fly_in.py $(MAP)

clean:
	@printf '\033[38;2;255;255;0m🧹 Cleaning Python bytecode (__pycache__)...\033[0m\n'
		@find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	@printf '\033[38;2;255;255;0m🧼 Cleaning .mypy_cache and .pytest_cache...\033[0m\n'
		@rm -rf .mypy_cache .pytest_cache
	@printf '\033[32m🎉 Clean complete!\033[0m\n'

lint:
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	uv run --with flake8 flake8 .
	uv run python -m mypy . --strict