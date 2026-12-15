import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QIcon, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
    QLineEdit,
    QPushButton
)

class MonitoringPage(QGroupBox):

    logs_requested = Signal()
    monitoring_enabled_requested = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("configurationGroup")
        self._monitoring_enabled = False
        self._connected = False
        self._polling = False
        self._monitoring_ready = False
        self._scanning = False
        self._train_running = False
        self._train_command_pending = False
        self.train_status_icon = TrainStatusIcon(str(self._resource_path("icons/train_running.png")))
        self.train_status_icon.setFixedSize(24, 24)
        self.train_status_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._setup_ui()
        self.set_train_running(False)

    @staticmethod
    def _resource_path(filename):
        if getattr(sys, "frozen", False):
            base_path = Path(sys.executable).resolve().parent
        else:
            base_path = Path(__file__).resolve().parent.parent
        return base_path / filename

    def _setup_ui(self):
        title_bar = QWidget()
        title_bar.setObjectName("panelTitleBar")
        title_layout = QHBoxLayout(title_bar)
        title_bar.setFixedHeight(44)
        title_layout.setContentsMargins(12, 8, 12, 8)
        title_label = QLabel("Monitoring")
        title_label.setObjectName("panelTitleLabel")
        title_layout.addWidget(title_label)

        content = QWidget()
        content.setObjectName("configurationContent")
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.setSpacing(12)

        left_widget = QWidget()
        left_widget.setObjectName("monitoringLeftWidget")
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        registered_layout = QHBoxLayout()
        registered_label = QLabel("Registered:")
        self.registered_value = QLineEdit()
        self.registered_value.setEnabled(False)
        self.registered_value.setFixedWidth(70)
        registered_layout.addWidget(registered_label)
        registered_layout.addWidget(self.registered_value)

        synchronized_layout = QHBoxLayout()
        synchronized_label = QLabel("Synchronized:")
        self.synchronized_value = QLineEdit()
        self.synchronized_value.setEnabled(False)
        self.synchronized_value.setFixedWidth(70)
        synchronized_layout.addWidget(synchronized_label)
        synchronized_layout.addWidget(self.synchronized_value)

        active_layout = QHBoxLayout()
        active_label = QLabel("Active:")
        self.active_value = QLineEdit()
        self.active_value.setEnabled(False)
        self.active_value.setFixedWidth(70)
        active_layout.addWidget(active_label)
        active_layout.addWidget(self.active_value)

        left_layout.addLayout(registered_layout)
        left_layout.addLayout(synchronized_layout)
        left_layout.addLayout(active_layout)

        right_widget = QWidget()
        right_widget.setObjectName("monitoringRightWidget")
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        unhealthy_layout = QHBoxLayout()
        unhealthy_label = QLabel("Unhealthy:")
        self.unhealthy_value = QLineEdit()
        self.unhealthy_value.setEnabled(False)
        self.unhealthy_value.setFixedWidth(70)
        unhealthy_layout.addWidget(unhealthy_label)
        unhealthy_layout.addWidget(self.unhealthy_value)

        scan_state_layout = QHBoxLayout()
        scan_state_label = QLabel("Manual Scan State:")
        self.manual_scan_state_value = QLineEdit()
        self.manual_scan_state_value.setEnabled(False)
        self.manual_scan_state_value.setFixedWidth(70)
        scan_state_layout.addWidget(scan_state_label)
        scan_state_layout.addWidget(self.manual_scan_state_value)

        train_widget = QWidget()
        train_widget.setObjectName("monitoringRightWidget")
        train_widget.setFixedSize(24, 24)
        train_layout = QHBoxLayout(train_widget)
        train_layout.setContentsMargins(0, 0, 0, 0)
        self.train_status_icon.setFixedSize(24, 24)
        train_layout.addWidget(self.train_status_icon)

        self.monitoring_button = QPushButton("▶")
        self.monitoring_button.setFixedWidth(35)

        self.monitoring_button.setToolTip("Start monitoring")
        log_button = QPushButton("Open Logs")
        logs_layout = QHBoxLayout()
        logs_layout.addWidget(self.monitoring_button)
        logs_layout.addWidget(log_button)

        right_layout.addLayout(unhealthy_layout)
        right_layout.addLayout(scan_state_layout)
        right_layout.addWidget(train_widget, 0, Qt.AlignmentFlag.AlignRight)
        right_layout.addLayout(logs_layout)

        content_layout.addWidget(left_widget)
        content_layout.addWidget(right_widget)
        content_layout.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(title_bar)
        layout.addWidget(content)

        log_button.clicked.connect(self.logs_requested)
        self.monitoring_button.clicked.connect(
            lambda: self.monitoring_enabled_requested.emit(not self._monitoring_enabled))
        self._refresh_monitoring_button()

    def set_train_running(self, running):
        self.train_status_icon.set_running(running)
        self.train_status_icon.setToolTip("Train running" if running else "Train stopped")

    def update_monitoring_status(self, status):
        required_keys = {
            "train_running",
            "registered_count",
            "synchronized_count",
            "clients_with_recent_valid_response",
            "unhealthy_count",
            "manual_scan_state"}
        self._monitoring_ready = self._connected and required_keys.issubset(status)
        self._train_running = status["train_running"]
        self.registered_value.setText(str(status["registered_count"]))
        self.synchronized_value.setText(str(status["synchronized_count"]))
        self.active_value.setText(str(status["clients_with_recent_valid_response"]))
        self.unhealthy_value.setText(str(status["unhealthy_count"]))
        self.manual_scan_state_value.setText(str(status["manual_scan_state"]))
        self.set_train_running(status["train_running"])
        self._refresh_monitoring_button()

    def handle_state_changed(self, name, value):
        state_attributes = {
            "connected": "_connected",
            "polling": "_polling",
            "scanning": "_scanning",
            "train_running": "_train_running",
            "train_command_pending": "_train_command_pending",
            "_monitoring_enabled": "_monitoring_enabled"}
        attribute = state_attributes.get(name)
        if attribute is not None:
            setattr(self, attribute, value)
        if name == "connected" and not value:
            self._monitoring_ready = False
        self._refresh_monitoring_button()

    def _refresh_monitoring_button(self):
        self.monitoring_button.setText("⏹" if self._monitoring_enabled else "▶")
        self.monitoring_button.setToolTip(
            "Pause monitoring" if self._monitoring_enabled else "Start monitoring")
        self.monitoring_button.setEnabled(
            self._connected
            and self._monitoring_ready
            and not self._polling
            and not self._scanning
            and not self._train_command_pending
            and (self._monitoring_enabled or self._train_running))

    def reset(self):
        for field in (
            self.registered_value,
            self.synchronized_value,
            self.active_value,
            self.unhealthy_value,
            self.manual_scan_state_value):
            field.clear()
        self.set_train_running(False)
        self._monitoring_enabled = False
        self._connected = False
        self._polling = False
        self._monitoring_ready = False
        self._scanning = False
        self._train_running = False
        self._train_command_pending = False
        self._refresh_monitoring_button()

class TrainStatusIcon(QLabel):
    def __init__(self, icon_path, parent=None):
        super().__init__(parent)
        self._icon = QIcon(icon_path)
        self._running = False
        self.setFixedSize(24, 24)

    def set_running(self, running):
        self._running = running
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._icon.paint(painter, self.rect())

        if not self._running:
            pen = QPen(QColor("#000000"), 1.25)
            painter.setPen(pen)
            painter.drawLine(0, 0, 24, 24)

        painter.end()