# RPCTest 🚀

A high-velocity, TUI-based (Terminal User Interface) utility for testing Odoo JSON-RPC endpoints. Built with Python and Textual, it allows for rapid token validation and custom request building without the overhead of heavy GUI tools.

## ✨ Features

* **Context Management**: Save, edit, and switch between multiple RPC endpoints (Local, Staging, Production).
* **Token Validation**: Pre-configured test cases for valid, empty, and missing Odoo headers.
* **Custom Request Builder**: Modify paths (v1/v2) and JSON payloads on the fly via a dedicated modal.

---

## 🛠️ Installation

1. **Clone the repository**:
```bash
git clone 
cd RPCTest

```


2. **Set up a virtual environment**:
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux
source .venv/bin/activate

```


3. **Install dependencies**:
```bash
pip install -e .

```

---

## ⌨️ Key Bindings

| Key        | Action              | Description                                                   |
| ---------- | ------------------- | ------------------------------------------------------------- |
| **e**      | **Edit Existing**   | Opens the endpoint list to select and modify a saved URL.     |
| **c**      | **Clear Log**       | Wipes the current output from the results log.                |
| **s**      | **Generate Report** | Exports the current session log as an HTML file.              |
| **q**      | **Quit**            | Safely exits the RPCTest application.                         |
| **a**      | **Add Endpoint**    | Opens a modal to save a new RPC target to your config.        |
| **m**      | **Modify & Run**    | Opens the request builder to tweak paths and JSON payloads.   |
| **l**      | **List Saved**      | Displays a data table of all stored endpoints and their URLs. |

---

## ⚙️ Development & Maintenance

This project uses a `Makefile` to simplify common tasks.

### **Available Tasks**

* **Format Code**: `make format`
* Uses **Ruff** to organize imports and remove unused variables/imports.
* Uses **Autopep8** to ensure PEP 8 style compliance.


* **Run Application**: `make run`
* Launches the `RPCTest` TUI directly from the virtual environment.


* **Reset Configuration**: `make reset-config`
* Calls the internal Python logic to safely locate and delete the OS-specific `config.yml`.

* **Build Binary**: `make build`
* Literally builds the binary.

---

## 📂 Configuration Path

Your configurations are stored safely outside the project folder to ensure persistence:

* **Windows**: `%LOCALAPPDATA%\RPCTest\config.yml`.
* **Linux**: `~/.config/RPCTest/config.yml`.
  
## 📜 License
This project is licensed under the GNU General Public License v3.0 (GPLv3).


Understood. Let's incorporate those specific `Makefile` tasks into the documentation to ensure the "vibe coding" workflow is fully documented and reproducible for your job.



