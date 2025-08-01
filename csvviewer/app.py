from textual.app import App, ComposeResult
from textual.widgets import DataTable, Input, Header, Footer, Static
from textual.containers import Container
import pandas as pd
import signal
import json
import os

CONFIG_FILE = os.path.expanduser("~/.csvviewer_config.json")
THEMES = ["dark", "light", "monokai", "dracula", "material"]

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {"theme": "dark"}

def save_theme(theme):
    with open(CONFIG_FILE, "w") as f:
        json.dump({"theme": theme}, f)

class ConfirmDialog(Static):
    can_focus = True

    def __init__(self, on_confirm, on_cancel):
        super().__init__()
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel

    def on_mount(self):
        self.update("[bold red]Quit?[/bold red] (y/n)")
        self.styles.border = ("heavy", "red")
        self.styles.padding = 1
        self.styles.margin = 2
        self.styles.background = "black"
        self.focus()

    def key_y(self):
        self.on_confirm()

    def key_n(self):
        self.on_cancel()

class CSVViewer(App):
    CSS_PATH = None
    BINDINGS = [
        ("escape", "show_quit_dialog", "Quit"),
        ("t", "cycle_theme", "Cycle Theme"),
    ]

    def __init__(self, csv_path: str):
        super().__init__()
        self.csv_path = csv_path
        self.filename = os.path.basename(csv_path)
        self.TITLE = f"CSV-Viewer - {self.filename}"
        self.df = pd.read_csv(csv_path)
        config = load_config()
        self.selected_theme = config.get("theme", "dark")
        self.apply_theme(self.selected_theme)

    def apply_theme(self, theme_name):
        if theme_name == "dark":
            self.dark = True
        elif theme_name == "light":
            self.dark = False
        else:
            self.register_theme(theme_name, theme_name)
            self.theme = theme_name
        self.selected_theme = theme_name

    def action_cycle_theme(self):
        idx = THEMES.index(self.selected_theme) if self.selected_theme in THEMES else 0
        idx = (idx + 1) % len(THEMES)
        new_theme = THEMES[idx]
        self.apply_theme(new_theme)
        save_theme(new_theme)

    def on_mount(self):
        print(f"\033]0;CSV-Viewer - {self.filename}\007", end="", flush=True)
        self.table.show_horizontal_scrollbar = True
        self.table.show_vertical_scrollbar = True
        self.table.styles.scrollbar_size_horizontal = 1
        self.table.styles.scrollbar_size_vertical = 1
        self.table.styles.scrollbar_gutter_horizontal = 0
        self.table.styles.scrollbar_gutter_vertical = 0
        self.load_table(self.df)

    def compose(self) -> ComposeResult:
        yield Header()
        self.input_bar = Input(placeholder="Type query using pandas.DataFrame.query() syntax and press Enter")
        yield self.input_bar
        with Container():
            self.table = DataTable()
            self.table.styles.width = "100%"
            self.table.styles.height = "100%"
            self.table.styles.overflow = "auto"
            yield self.table
        yield Footer()

    def load_table(self, df):
        self.table.clear()
        self.table.add_columns(*df.columns)
        for row in df.head(100).itertuples(index=False):
            self.table.add_row(*[str(v) for v in row])

    def on_input_submitted(self, event: Input.Submitted):
        query = event.value.strip()
        if query:
            try:
                filtered_df = self.df.query(query)
                self.load_table(filtered_df)
            except Exception as e:
                self.table.clear()
                self.table.add_row(f"Query error: {e}")
        else:
            self.load_table(self.df)

    def action_show_quit_dialog(self):
        dialog = ConfirmDialog(self.exit, self.dismiss_dialog)
        self.mount(dialog, before=self.table)

    def dismiss_dialog(self):
        self.query_one(ConfirmDialog).remove()
        self.input_bar.focus()

def handle_sigint(sig, frame):
    raise SystemExit

signal.signal(signal.SIGINT, handle_sigint)

def main():
    import sys
    if len(sys.argv) < 2:
        print("Usage: csv-viewer <file.csv>")
    else:
        CSVViewer(sys.argv[1]).run()


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python csv_viewer.py file.csv")
    else:
        CSVViewer(sys.argv[1]).run()