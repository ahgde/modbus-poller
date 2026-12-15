import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication
from api.logger import setup_logger
from ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    log_emitter = setup_logger()
    qss_path = Path(__file__).with_name("app.qss")
    with open(qss_path, "r", encoding="utf-8") as file:
        app.setStyleSheet(file.read())
    window = MainWindow()
    window.log_emitter = log_emitter
    log_emitter.record_received.connect(window.log_window.append_record)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()