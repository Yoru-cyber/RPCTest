.PHONY: build clean help venv_check format run reset-config

APP_NAME = RPCTest
ENTRY_POINT = main.py

ifeq ($(OS),Windows_NT)
    VENV_BIN = .venv\Scripts
    PYTHON = $(VENV_BIN)\python.exe
    NULL_DEV = nul
else
    VENV_BIN = .venv/bin
    PYTHON = $(VENV_BIN)/python
    NULL_DEV = /dev/null
endif

PYINSTALLER = $(PYTHON) -m PyInstaller

help:
	@echo "Usage:"
	@echo "  make build           - Build the executable"
	@echo "  make clean           - Remove build and dist folders"
	@echo "  make run             - Run the program"
	@echo "  make reset-config    - Deletes the stored config"
	@echo "  make format          - Formats the code"

venv_check:
	@$(PYTHON) --version > $(NULL_DEV) 2>&1 || (echo "Error: Virtual environment not found at ./.venv" && exit 1)

clean: venv_check
	$(PYTHON) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ['build', 'dist']];"
	$(PYTHON) -c "import os; [os.remove(f) for f in os.listdir('.') if f.endswith('.spec')]"

format: venv_check
	$(PYTHON) -m ruff check --select I,F401,F841 --fix $(ENTRY_POINT)
	$(PYTHON) -m autopep8 --in-place --recursive $(ENTRY_POINT)

run: venv_check
	$(PYTHON) $(ENTRY_POINT)

reset-config: venv_check
	$(PYTHON) -c "from main import AppConfig; AppConfig.delete_config()"

build: venv_check clean
	$(PYINSTALLER) --onefile --windowed --clean \
		--hidden-import "rich._unicode_data.unicode17-0-0" \
		--name $(APP_NAME) $(ENTRY_POINT)
