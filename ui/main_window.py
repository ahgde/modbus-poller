from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget, QMessageBox

from api.api import API
from ui.configure_page import ConfigurePage
from ui.live_data_grid_page import LiveDataGrid

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ESL Monitor")
        self.resize(600, 700)
        self.api = API()
        self.configure_page = ConfigurePage()
        self.live_data_grid = LiveDataGrid()
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        central_widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        layout.addWidget(self.configure_page)
        layout.addWidget(self.live_data_grid, 1)
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def _connect_signals(self):
        self.configure_page.connect_requested.connect(self.api.connect)
        self.configure_page.poll_interval_changed.connect(self.api.set_poll_interval)
        self.configure_page.disconnect_requested.connect(self.api.disconnect)
        self.configure_page.start_polling_requested.connect(self.api.start_polling)
        self.configure_page.stop_polling_requested.connect(self.api.stop_polling)
        self.api.error_occurred.connect(self._show_error_message)
        self.api.connection_changed.connect(self.configure_page.set_connected)
        self.api.polling_changed.connect(self.configure_page.set_polling)
        self.api.data_received.connect(self.live_data_grid.update_data)

    def _show_error_message(self, message):
        QMessageBox.critical(self, "Error", message)

    def closeEvent(self, event):
        self.api.shutdown()
        event.accept()