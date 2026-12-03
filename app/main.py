import argparse
import os
import sys

from PySide6.QtWidgets import QApplication

from app.database.connection import is_test_mode
from app.database.initialize import initialize_database
from app.database.seed_units import seed_units
from app.ui.main_window import MainWindow
from app.ui.styles import APP_STYLE


def main():
    parser = argparse.ArgumentParser(description="MAZURON ERP")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Inicia em um banco de dados separado para testes.",
    )
    args = parser.parse_args()

    if args.test:
        os.environ["MINI_ERP_ENV"] = "test"

    test_mode = is_test_mode()

    initialize_database()
    seed_units()

    app = QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    window = MainWindow(test_mode=test_mode)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
