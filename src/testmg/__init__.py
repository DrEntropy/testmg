"""testmg — Turing Machine demo."""

from .app import app, create_app
from .machine import ADD_ONE, Machine, TableError, validate_table

__all__ = ["app", "create_app", "Machine", "TableError", "validate_table", "ADD_ONE"]


def main() -> None:
    app.run(host="127.0.0.1", port=5000, debug=True)
