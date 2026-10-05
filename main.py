import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    qss_path = Path(__file__).with_name("app.qss")
    with open(qss_path, "r", encoding="utf-8") as file:
        app.setStyleSheet(file.read())
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()