RUFF = ruff
AUTOP = autopep8
PY = python
APP_NAME = RPCTest
ENTRY_POINT = main.py
format:
	$(RUFF) check --select I,F401,F841 --fix main.py
	$(AUTOP) --in-place --recursive main.py

run:
	$(PY) main.py

reset-config:
	$(PY) -c "from main import AppConfig; AppConfig.delete_config()"

build:
	pyinstaller --onefile --clean --name $(APP_NAME) $(ENTRY_POINT)