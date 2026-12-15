from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QMessageBox, QHBoxLayout

from api.api import API
from ui.configure_page import ConfigurePage
from ui.monitoring_page import MonitoringPage
from ui.live_data_grid_page import LiveDataGrid
from ui.settings_window import SettingsWindow
from ui.log_window import LogWindow

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ESL Monitor")
        self.resize(840, 740)
        self.api = API()
        self.configure_page = ConfigurePage()
        self.monitoring_page = MonitoringPage()
        self.live_data_grid = LiveDataGrid()
        self.settings_window = SettingsWindow(self)
        self.log_window = LogWindow()
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        central_widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        upper_layout = QHBoxLayout()
        upper_layout.addWidget(self.configure_page)
        upper_layout.addWidget(self.monitoring_page)
        layout.addLayout(upper_layout)
        layout.addWidget(self.live_data_grid, 1)
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def _connect_signals(self):
        self.configure_page.connect_requested.connect(self.api.connect)
        self.configure_page.poll_interval_changed.connect(self.api.set_poll_interval)
        self.configure_page.disconnect_requested.connect(self.api.disconnect)
        self.configure_page.settings_requested.connect(self._open_settings)
        self.configure_page.start_polling_requested.connect(self.api.start_polling)
        self.configure_page.stop_polling_requested.connect(self.api.stop_polling)
        self.monitoring_page.logs_requested.connect(self._open_logs)
        self.monitoring_page.monitoring_enabled_requested.connect(self.api.set_monitoring_enabled)
        self.api.error_occurred.connect(self._show_error_message)
        self.api.connection_changed.connect(self.configure_page.set_connected)
        self.api.polling_changed.connect(self.configure_page.set_polling)
        self.api.data_received.connect(self.live_data_grid.update_data)
        self.api.state_changed.connect(self._handle_api_state_changed)
        self.api.state_changed.connect(self.monitoring_page.handle_state_changed)
        self.api.scan_status_changed.connect(self.settings_window.set_scan_status)
        self.api.operation_failed.connect(self.settings_window.set_scan_status)
        self.settings_window.scan_requested.connect(self.api.request_scan)
        self.settings_window.stop_scan_requested.connect(self.api.stop_scan)
        self.settings_window.register_all_requested.connect(self.api.register_all)
        self.settings_window.deregister_requested.connect(self.api.deregister_client)
        self.settings_window.set_poll_period_requested.connect(self.api.set_poll_period)
        self.settings_window.sync_group_requested.connect(self.api.sync_group)
        self.settings_window.start_train_requested.connect(self.api.start_train)
        self.settings_window.logical_stop_requested.connect(self.api.logical_stop)
        self.settings_window.full_train_stop_requested.connect(self.api.full_train_stop)
        self.api.scan_status_changed.connect(self.settings_window.set_scan_status)
        self.api.discovered_clients_received.connect(self.settings_window.set_discovered_clients)
        self.api.register_all_finished.connect(self.settings_window.set_register_all_finished)
        self.api.operation_failed.connect(self.settings_window.show_operation_error)
        self.api.monitoring_status_received.connect(self.configure_page.set_monitoring_status)
        self.api.monitoring_status_received.connect(self.settings_window.set_monitoring_status)
        self.api.monitoring_status_received.connect(self.monitoring_page.update_monitoring_status)

    def _handle_api_state_changed(self, name, value):
        self.settings_window._handle_state_changed(name, value)
        if name == "connected" and not value:
            self.live_data_grid.clear()
            self.monitoring_page.reset()
            self.settings_window.reset_for_disconnect()

    def _open_settings(self):
        if not hasattr(self, "settings_window") or self.settings_window is None:
            self.settings_window = SettingsWindow(self)
        self.settings_window.show()
        self.settings_window.activateWindow()
        self.settings_window.raise_()

    def _open_logs(self):
        if not hasattr(self, "log_window") or self.log_window is None:
            self.log_window = LogWindow()
        self.log_window.show()
        self.log_window.activateWindow()
        self.log_window.raise_()

    def _show_error_message(self, message):
        QMessageBox.critical(self, "Error", message)

    def closeEvent(self, event):
        for window in QApplication.topLevelWidgets():
            if window is not self:
                window.close()
        self.api.shutdown()
        event.accept()