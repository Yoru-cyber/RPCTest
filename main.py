import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import requests
import yaml
from platformdirs import user_config_dir
from pydantic import Field
from pydantic_settings import BaseSettings
from rich.console import Console
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Select,
    TextArea,
)

APP_NAME = "RPCTest"
CONFIG_DIR = Path(user_config_dir(APP_NAME))
CONFIG_PATH = CONFIG_DIR / "config.yml"


class AppConfig(BaseSettings):
    contexts: Dict[str, str] = Field(default_factory=dict)
    active_context: Optional[str] = None
    valid_token: Optional[str] = None

    @classmethod
    def load(cls):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r") as f:
                data = yaml.safe_load(f) or {}
                return cls(**data)
        return cls()

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w") as f:
            yaml.dump(self.model_dump(), f)

    @property
    def current_url(self) -> str:
        if self.active_context and self.active_context in self.contexts:
            return self.contexts[self.active_context]
        return ""

    @staticmethod
    def delete_config():
        if CONFIG_PATH.exists():
            CONFIG_PATH.unlink()
            print(f"Deleted: {CONFIG_PATH}")


recorder = Console(record=True, width=120)


class ListEndpointsScreen(ModalScreen):
    def __init__(self, config):
        super().__init__()
        self.config = config

    def compose(self):
        yield Vertical(
            Label("Saved RPC Endpoints [Enter to Edit]", id="list-title"),
            DataTable(id="endpoints-table"),
            Button("Close", variant="primary", id="close-list"),
            id="list-dialog"
        )

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns("Alias", "URL")
        table.cursor_type = "row"
        for name, url in self.config.contexts.items():
            table.add_row(name, url, key=name)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        alias = event.row_key.value
        url = self.config.contexts.get(alias)
        self.dismiss({"alias": alias, "url": url})

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(None)


class CustomRequestScreen(ModalScreen):
    def __init__(self, config):
        super().__init__()
        self.config = config

    def compose(self) -> ComposeResult:
        options = [(name, url) for name, url in self.config.contexts.items()]
        active_name = self.config.active_context
        default_url = self.config.contexts.get(active_name)

        yield Vertical(
            Label("1. Select Base URL", classes="section-label"),
            Select(options, id="base_url_select", value=default_url),
            Label("2. Endpoint Path", classes="section-label"),
            Input(value="/api/v1/appointments", id="path_input"),

            Label("3. JSON Payload", classes="section-label"),
            TextArea('{\n  "params": {}\n}',
                     id="payload_input", language="json"),

            Horizontal(
                Button("Run Request", variant="success", id="run"),
                Button("Close", variant="error", id="close"),
                classes="button-row"
            ),
            id="custom-dialog"
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "run":
            base_url = self.query_one("#base_url_select", Select).value
            if base_url is None or str(base_url) == "Select.BLANK":
                self.notify("Please select a Base URL first!",
                            severity="error")
                return

            path = self.query_one("#path_input", Input).value
            raw_json = self.query_one("#payload_input", TextArea).text

            try:
                payload = json.loads(raw_json)
                full_url = f"{str(base_url).rstrip('/')}/{path.lstrip('/')}"
                self.dismiss({"url": full_url, "payload": payload})
            except json.JSONDecodeError:
                self.notify("Invalid JSON Payload!", severity="error")
        else:
            self.dismiss(None)


class AddEndpointScreen(ModalScreen):
    """A popup to enter the name and URL."""

    def compose(self) -> ComposeResult:
        yield Grid(
            Input(placeholder="Context Name (e.g., local)", id="name"),
            Input(placeholder="URL (http://...)", id="url"),
            Button("Save", variant="success", id="save"),
            Button("Cancel", variant="error", id="cancel"),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            name = self.query_one("#name", Input).value
            url = self.query_one("#url", Input).value
            self.dismiss({"name": name, "url": url})
        else:
            self.dismiss(None)


class EditEndpointScreen(ModalScreen):
    def __init__(self, alias="", url=""):
        super().__init__()
        self.alias = alias
        self.url = url

    def compose(self) -> ComposeResult:
        yield Grid(
            Input(value=self.alias, placeholder="Alias", id="name"),
            Input(value=self.url, placeholder="URL", id="url"),
            Button("Update", variant="success", id="save"),
            Button("Cancel", variant="error", id="cancel"),
            id="dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            name = self.query_one("#name", Input).value
            url = self.query_one("#url", Input).value
            self.dismiss({"name": name, "url": url})
        else:
            self.dismiss(None)


class OdooTokenTester(App):
    TITLE = "Odoo API: Token Validator"
    BINDINGS = [
        Binding("e", "edit", "Edit Existing Request"),
        Binding("c", "clear", "Clear Log"),
        Binding("s", "save_report", "Generate Report"),
        Binding("q", "quit", "Quit"),
        Binding("a", "add_endpoint", "Add Endpoint"),
        Binding("m", "custom_request", "Modify & Run"),
        Binding("l", "list_endpoints", "List Saved"),
        Binding("e", "edit_endpoint", "Edit Existing"),
    ]
    CONFIG = AppConfig.load()

    def compose(self) -> ComposeResult:
        yield Header()
        yield RichLog(id="results_log", highlight=True, markup=True)
        yield Footer()

    async def make_request(self, label, headers):
        log = self.query_one(RichLog)
        payload = {
            "params": {
                "company_id": 2,
                "date_start": "2026-01-30 08:00:00",
                "data_end": "2026-01-30 22:00:00"
            }
        }

        try:
            response = requests.post(
                self.CONFIG.current_url or "http://localhost:80", json=payload, headers=headers, timeout=5)
            data = response.json()
            api_result = data.get("result", data)
            code = api_result.get("code", "No Code")
            msg = api_result.get("response", "No Response")
            appointments = api_result.get("data", [])
            color = "green" if code not in ["016", "017"] else "red"
            output = f"\n[bold cyan]▶ RUNNING CASE: {label}[/bold cyan]\n"
            output += f"HTTP Status: {response.status_code}\n"
            output += f"[{color}]Response Code: {code}[/{color}]\n"
            output += f"Message: {msg}\n"
            output += f"[bold white]RAW JSON:[/bold white]\n[grey70]{json.dumps(data, indent=4, sort_keys=True)}[/grey70]\n"
            output += f"[bold white]Appointments:[/bold white]\n[bold green]{json.dumps(appointments, indent=4, sort_keys=True)}[/bold green]\n"
            if code == "016":
                output += "[bold yellow]EVIDENCE: 016 triggered. Token was rejected by Odoo.[/bold yellow]\n"
            elif code == "017":
                output += "[bold red]FIX: Check if company_id is valid or if the route is type='json'.[/bold red]\n"
            log.write(output)
            recorder.print(output)

        except Exception as e:
            err = f"[bold red]Request Error: {str(e)}[/bold red]\n"
            log.write(err)
            recorder.print(err)

    def action_save_report(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"odoo_mota_api_report_{timestamp}.html"
        recorder.save_html(filename)
        self.query_one(RichLog).write(
            f"\n[bold green]✔ Report saved as {filename}[/bold green]\n")

    def action_add_endpoint(self) -> None:
        def check_result(result):
            if result:
                name, url = result["name"], result["url"]
                self.CONFIG.contexts[name] = url
                self.CONFIG.active_context = name
                self.CONFIG.save()
                self.query_one(RichLog).write(
                    f"[bold green]Saved context: {name}[/]")
        self.push_screen(AddEndpointScreen(), check_result)

    def action_clear(self):
        self.query_one(RichLog).clear()
        global recorder
        recorder = Console(record=True, width=120)

    def action_custom_request(self) -> None:
        def handle_custom(data):
            if data:
                headers = {
                    "Authorization": f"Bearer {self.CONFIG.valid_token}"}
                self.run_worker(
                    self.make_request_custom(
                        data["url"], data["payload"], headers)
                )

        self.push_screen(CustomRequestScreen(self.CONFIG), handle_custom)

    def action_list_endpoints(self) -> None:
        self.push_screen(ListEndpointsScreen(self.CONFIG))

    async def make_request_custom(self, url, payload, headers):
        log = self.query_one(RichLog)
        try:
            response = requests.post(
                url, json=payload, headers=headers, timeout=10)
            log.write(f"[bold magenta]CUSTOM CALL to {url}[/]")
            log.write(f"Result: {response.status_code}")
        except Exception as e:
            log.write(f"[red]Error: {e}[/]")

    def action_edit_endpoint(self) -> None:
        def start_edit(selected_data):
            if selected_data:
                def save_edit(new_data):
                    if new_data:
                        if new_data["name"] != selected_data["alias"]:
                            del self.CONFIG.contexts[selected_data["alias"]]

                        self.CONFIG.contexts[new_data["name"]
                                             ] = new_data["url"]
                        self.CONFIG.save()
                        self.notify(f"Updated {new_data['name']}")

                self.push_screen(
                    EditEndpointScreen(
                        selected_data["alias"], selected_data["url"]),
                    save_edit
                )
        self.push_screen(ListEndpointsScreen(self.CONFIG), start_edit)


if __name__ == "__main__":
    OdooTokenTester().run()
