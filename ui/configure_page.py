from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QStyle
)
from PySide6.QtGui import QIntValidator, QFont

from serial.tools import list_ports


class ConfigurePage(QGroupBox):
    connect_requested = Signal(dict)
    disconnect_requested = Signal()
    start_polling_requested = Signal()
    stop_polling_requested = Signal()
    poll_interval_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("configurationGroup")
        self._connected = False
        self._polling = False
        self.com_port_combo = QComboBox()
        self.com_refresh_button = QPushButton()
        self.baud_rate_combo = QComboBox()
        self.slave_id_edit = QLineEdit()
        self.parity_combo = QComboBox()
        self.poll_interval_edit = QLineEdit()
        self.connect_button = QPushButton("Connect")
        self.poll_button = QPushButton("Start poll")
        for field in (
            self.com_port_combo,
            self.baud_rate_combo,
            self.slave_id_edit,
            self.parity_combo,
            self.poll_interval_edit):
            field.setFixedWidth(80)
        self._setup_ui()
        self._connect_signals()
        self._refresh_com_ports()
        self._refresh_buttons()

    def _setup_ui(self):
        self.com_refresh_button.setFixedSize(28, 28)
        self.com_refresh_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.com_refresh_button.setObjectName("comRefreshButton")
        self.com_refresh_button.setToolTip("Refresh COM ports.")
        self.baud_rate_combo.addItems([
            "4800",
            "9600",
            "19200",
            "38400",
            "57600",
            "115200"])
        self.baud_rate_combo.setCurrentText("19200")
        self.slave_id_edit.setText("1")
        self.slave_id_edit.setValidator(QIntValidator(1, 247, self))
        self.parity_combo.addItem("None", 0)
        self.parity_combo.addItem("Odd", 1)
        self.parity_combo.addItem("Even", 2)
        self.parity_combo.setCurrentText("None")
        self.poll_interval_edit.setText("1000")
        self.poll_interval_edit.setValidator(QIntValidator(1, 3600000, self))
        self.poll_interval_edit.setToolTip("Set a time interval for sending requests (default 1000ms).\n 1ms to 3600000ms only")
        self.connect_button.setToolTip("Connect to selected port using current settings.")
        self.poll_button.setToolTip("Start sending requests at set poll interval.")

        title_bar = QWidget()
        title_bar.setObjectName("panelTitleBar")
        title_layout = QVBoxLayout(title_bar)
        title_layout.setContentsMargins(12, 8, 12, 8)
        title_label = QLabel("Configuration")
        title_label.setObjectName("panelTitleLabel")
        title_layout.addWidget(title_label)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.connect_button)
        button_layout.addWidget(self.poll_button)

        com_layout = QHBoxLayout()
        com_layout.addWidget(self.com_port_combo)
        com_layout.addWidget(self.com_refresh_button)

        information_widget = QWidget()
        information_widget.setObjectName("configurationContent")
        information_layout = QVBoxLayout()
        information_widget.setLayout(information_layout)
        information_layout.setContentsMargins(4,4,4,4)

        left_form_layout = QFormLayout()
        left_form_layout.addRow("COM Port:", com_layout)
        left_form_layout.addRow("Slave ID:", self.slave_id_edit)
        left_form_layout.addRow("Poll Interval (ms):", self.poll_interval_edit)
        right_layout = QVBoxLayout()
        right_form_layout = QFormLayout()
        right_form_layout.addRow("Baud Rate:", self.baud_rate_combo)
        right_form_layout.addRow("Parity:", self.parity_combo)
        right_layout.addLayout(right_form_layout)
        right_layout.addLayout(button_layout)
        form_layout = QHBoxLayout()
        form_layout.addLayout(left_form_layout)
        form_layout.addLayout(right_layout)
        form_layout.addWidget(information_widget)

        content = QWidget()
        content.setObjectName("configurationContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.addLayout(form_layout)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(title_bar)
        layout.addWidget(content)

    def _connect_signals(self):
        self.com_refresh_button.clicked.connect(self._refresh_com_ports)
        self.connect_button.clicked.connect(self._handle_connect)
        self.poll_button.clicked.connect(self._handle_poll)

    def _refresh_com_ports(self):
        current_port = self.com_port_combo.currentText()
        self.com_port_combo.clear()
        for port in list_ports.comports():
            self.com_port_combo.addItem(port.device)
        if current_port:
            index = self.com_port_combo.findText(current_port)
            if index >= 0:
                self.com_port_combo.setCurrentIndex(index)
                return
        index = self.com_port_combo.findText("COM8")
        if index >= 0:
            self.com_port_combo.setCurrentIndex(index)

    def _handle_connect(self):
        if self._connected:
            self.disconnect_requested.emit()
            return
        configuration = self.get_configuration()
        if configuration is None:
            return
        self.connect_requested.emit(configuration)

    def _handle_poll(self):
        if self._polling:
            self.stop_polling_requested.emit()
        else:
            poll_interval = self.get_poll_interval()
            if poll_interval is None:
                return
            self.poll_interval_changed.emit(poll_interval)
            self.start_polling_requested.emit()

    def get_configuration(self):
        port = self.com_port_combo.currentText().strip()
        if not port:
            return None
        try:
            slave_id = int(self.slave_id_edit.text())
            baudrate = int(self.baud_rate_combo.currentText())
            parity = int(self.parity_combo.currentData())
        except ValueError:
            return None
        return {
            "port": port,
            "baudrate": baudrate,
            "slave_id": slave_id,
            "parity": parity}

    def get_poll_interval(self):
        try:
            poll_interval = int(self.poll_interval_edit.text())
        except ValueError:
            return None
        return poll_interval

    def set_connected(self, connected):
        self._connected = connected
        self._refresh_buttons()

    def set_polling(self, polling):
        self._polling = polling
        self._refresh_buttons()

    def _refresh_buttons(self):
        self.com_refresh_button.setEnabled(not self._connected)
        self.connect_button.setText("Disconnect" if self._connected else "Connect")
        self.poll_button.setText("Stop Polling" if self._polling else "Start Polling")
        self.poll_button.setEnabled(self._connected)
        self.com_port_combo.setEnabled(not self._connected)
        self.baud_rate_combo.setEnabled(not self._connected)
        self.slave_id_edit.setEnabled(not self._connected)
        self.parity_combo.setEnabled(not self._connected)
        self.poll_interval_edit.setEnabled(not self._polling)