import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QLineEdit,
    QGridLayout,
    QSizePolicy,
    QGroupBox,
    QScrollArea,
    QToolButton,
    QMessageBox
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIntValidator, QIcon, QPixmap, QPainter, QPen, QColor, QFont
from datetime import datetime

class SettingsWindow(QDialog):
    scan_requested = Signal()
    stop_scan_requested = Signal()
    register_all_requested = Signal(int)
    deregister_requested = Signal(int)
    set_poll_period_requested = Signal(int)
    sync_group_requested = Signal()
    start_train_requested = Signal()
    logical_stop_requested = Signal()
    full_train_stop_requested = Signal()

    @staticmethod
    def _resource_path(filename):
        if getattr(sys, "frozen", False):
            base_path = Path(sys.executable).resolve().parent
        else:
            base_path = Path(__file__).resolve().parent.parent
        return base_path / filename

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PAwR Settings")
        self.setObjectName("settingsWindow")
        self.setMinimumWidth(500)
        self._discovered_clients = []
        self.scanning = False
        self.registered = False
        self.synced = False
        self.train_running = False
        self.train_command_pending = False
        self.connected = False
        self.polling = False
        self.monitoring_ready = False
        self.selected_esl_id = None
        self._setup_ui()
        self._connect_signals()
        self._refresh_buttons()

    def _setup_ui(self):
        content = QWidget()
        content.setObjectName("configurationContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)

        scanner_group = QGroupBox()
        scanner_layout = QVBoxLayout(scanner_group)
        scanner_group.setObjectName("monitoringGroup")
        scanner_layout.setContentsMargins(0,0,0,0)

        title_bar = QWidget()
        title_bar.setObjectName("panelTitleBar")
        title_layout = QHBoxLayout(title_bar)
        title_bar.setFixedHeight(44)
        title_layout.setContentsMargins(12, 8, 12, 8)
        title_label = QLabel("Scanner")
        title_label.setObjectName("panelTitleLabel")
        title_layout.addWidget(title_label)
        scanner_layout.addWidget(title_bar)

        scan_layout = QHBoxLayout()
        scan_layout.setContentsMargins(12,8,12,8)
        self.scan_button = QPushButton("Scan Devices")
        scan_layout.addWidget(self.scan_button)
        scanner_layout.addLayout(scan_layout)

        clients_layout = QVBoxLayout()
        clients_layout.setContentsMargins(12, 0, 12, 0)
        clients_layout.setSpacing(8)
        self.client_grid = DiscoveredClientGrid("", registered=True)
        clients_layout.addWidget(self.client_grid)
        self.unregistered_clients_button = QPushButton("Unregistered clients: 0")
        self.unregistered_clients_button.setObjectName("unregButton")
        self.unregistered_clients_button.setEnabled(False)
        self.unregistered_clients_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scan_layout.addWidget(self.unregistered_clients_button)
        self.scan_status_log = QLabel()
        self.scan_status_log.setObjectName("scanStatusLog")
        self.scan_status_log.setWordWrap(False)
        self.scan_status_log.setFixedHeight(36)
        log_font = QFont("Courier Prime", 10)
        log_font.setStyleHint(QFont.StyleHint.Monospace)
        self.scan_status_log.setFont(log_font)
        self.scan_status_log.setStyleSheet(
            "QLabel#scanStatusLog {"
            "background-color: #130826;"
            "color: #5a9de6;"
            "padding: 8px;"
            "}")
        clients_layout.addWidget(self.scan_status_log)
        scanner_layout.addLayout(clients_layout)
        self.client_grid.selection_changed.connect(self._handle_client_selection_changed)

        register_layout = QHBoxLayout()
        register_layout.setContentsMargins(16,12,16,12)
        self.register_all_button = QPushButton("Register All")
        self.register_all_button.setToolTip("Register all discovered devices \n This includes previously discovered and newly discovered devices.")
        self.register_all_button.setObjectName("thinButton")
        self.register_all_button.setEnabled(False)
        self.deregister_button = QPushButton("Deregister")
        self.deregister_button.setToolTip("Deregister the selected client. \n The client will be available to discovery and registration again.")
        self.deregister_button.setObjectName("thinRedButton")
        self.deregister_button.setEnabled(False)
        register_layout.addWidget(self.register_all_button)
        register_layout.addWidget(self.deregister_button)
        scanner_layout.addLayout(register_layout)
        content_layout.addWidget(scanner_group)
        content_layout.addSpacing(6)

        bottom_group = QGroupBox()
        bottom_group.setObjectName("monitoringGroup")
        bottom_layout = QVBoxLayout(bottom_group)
        bottom_layout.setContentsMargins(0,0,0,0)

        title_bar = QWidget()
        title_bar.setObjectName("panelTitleBar")
        title_layout = QHBoxLayout(title_bar)
        title_bar.setFixedHeight(44)
        title_layout.setContentsMargins(12, 8, 12, 8)
        title_label = QLabel("Train Settings")
        title_label.setObjectName("panelTitleLabel")
        title_layout.addWidget(title_label)
        bottom_layout.addWidget(title_bar)

        poll_period_layout = QHBoxLayout()
        poll_period_layout.setContentsMargins(12,8,12,8)
        self.seconds_edit = QLineEdit()
        self.seconds_edit.setPlaceholderText("10 (Default)")
        self.seconds_edit.setValidator(QIntValidator(0, 65535, self))
        self.set_poll_period_button = QPushButton("Set")
        self.poll_period_label = QLabel("Set Poll Period")
        poll_period_layout.addWidget(self.poll_period_label)
        poll_period_layout.addWidget(self.seconds_edit)
        poll_period_layout.addWidget(self.set_poll_period_button)
        bottom_layout.addLayout(poll_period_layout)

        train_layout = QHBoxLayout()
        train_layout.setContentsMargins(12,8,12,8)
        column1_layout = QVBoxLayout()
        self.sync_group_button = QPushButton("Sync")
        self.logical_stop_button = QPushButton("Logical Stop")
        column1_layout.addWidget(self.sync_group_button)
        column1_layout.addWidget(self.logical_stop_button)
        train_layout.addLayout(column1_layout)

        self.start_train_button = QToolButton()
        self.start_train_button.setObjectName("startTrainButton")
        self.start_train_button.setText("Start Train")
        self.start_train_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.start_train_button.setIconSize(QSize(40, 40))
        self.start_train_button.setProperty("running", False)
        self._refresh_train_button_icon()
        train_layout.addWidget(self.start_train_button)
        bottom_layout.addLayout(train_layout)
        content_layout.addWidget(bottom_group)
        self.scan_button.setEnabled(False)
        self.register_all_button.setEnabled(False)
        self.deregister_button.setEnabled(False)
        self.set_poll_period_button.setEnabled(False)
        self.seconds_edit.setEnabled(False)
        self.sync_group_button.setEnabled(False)
        self.start_train_button.setEnabled(False)
        self.logical_stop_button.setEnabled(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(content)

    def _connect_signals(self):
        self.scan_button.clicked.connect(self._request_scan_toggle)
        self.register_all_button.clicked.connect(self._request_register_all)
        self.deregister_button.clicked.connect(self._request_deregister)
        self.set_poll_period_button.clicked.connect(self._request_poll_period)
        self.sync_group_button.clicked.connect(self._request_sync_group)
        self.start_train_button.clicked.connect(self._request_start_train)
        self.logical_stop_button.clicked.connect(self.logical_stop_requested.emit)

    def _refresh_buttons(self):
        ready = (
            self.connected
            and self.monitoring_ready
            and not self.scanning
            and not self.polling
            and not self.train_running
            and not self.train_command_pending)
        self.scan_button.setEnabled(
            self.connected
            and self.monitoring_ready
            and not self.polling
            and not self.train_command_pending
            and (self.scanning or not self.train_running))
        self.scan_button.setText("Stop Scan" if self.scanning else "Scan")
        self.scan_button.setObjectName("thinRedButton" if self.scanning else "thinButton")
        self.scan_button.style().unpolish(self.scan_button)
        self.scan_button.style().polish(self.scan_button)
        self.scan_button.update()
        self.client_grid.set_scanning(self.scanning)
        self.register_all_button.setEnabled(ready and bool(self._discovered_clients))
        self.deregister_button.setEnabled(ready and self.selected_esl_id is not None)
        self.set_poll_period_button.setEnabled(ready)
        self.seconds_edit.setEnabled(ready)
        self.sync_group_button.setEnabled(ready)
        self.start_train_button.setEnabled(
            self.connected
            and self.monitoring_ready
            and not self.scanning
            and not self.polling
            and not self.train_command_pending)
        self.logical_stop_button.setEnabled(
            self.connected
            and self.monitoring_ready
            and not self.scanning
            and not self.polling
            and not self.train_command_pending
            and self.train_running)
        self.start_train_button.setText("Stop Train" if self.train_running else "Start Train")
        self.start_train_button.setProperty("running", self.train_running)
        self._refresh_train_button_icon()
        self.start_train_button.style().unpolish(self.start_train_button)
        self.start_train_button.style().polish(self.start_train_button)
        self.start_train_button.update()

    def _handle_state_changed(self, name, value):
        setattr(self, name, value)
        if name == "connected" and not value:
            self.monitoring_ready = False
        self._refresh_buttons()

    def set_monitoring_status(self, status):
        required_keys = {
            "train_running",
            "registered_count",
            "synchronized_count",
            "clients_with_recent_valid_response",
            "unhealthy_count",
            "manual_scan_state"}
        self.monitoring_ready = self.connected and required_keys.issubset(status)
        self._refresh_buttons()

    def _handle_client_selection_changed(self, esl_ids):
        self.selected_esl_id = esl_ids[0] if esl_ids else None
        self._refresh_buttons()

    def _request_scan_toggle(self):
        if self.scanning:
            if QMessageBox.question(self,
                                     "Stop Scanning", "Are you sure you want to stop the ongoing scan?",
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                                            self.stop_scan_requested.emit()
        else:
            self.scan_requested.emit()

    def _request_register_all(self):
        if not self._discovered_clients:
            return
        if QMessageBox.question(self, "Register All", f"Are you sure you want to register all {len(self._discovered_clients)} discovered clients?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.register_all_requested.emit(len(self._discovered_clients))

    def _request_deregister(self):
        if self.selected_esl_id is None:
            return
        esl_id = self.selected_esl_id
        if QMessageBox.question(self, "Deregister Client", f"Are you sure you want to deregister ESL {esl_id}?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.deregister_requested.emit(esl_id)

    def _request_poll_period(self):
        try:
            seconds = int(self.seconds_edit.text())
        except ValueError:
            self.set_scan_status("Enter a valid poll period.", "ERROR")
            return
        self.set_poll_period_requested.emit(seconds)

    def _request_sync_group(self):
        self.sync_group_requested.emit()

    def _request_start_train(self):
        if self.train_command_pending:
            return
        if self.train_running:
            if QMessageBox.question(self, "Stop Train", "Are you sure you want to stop the train?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                self.full_train_stop_requested.emit()
        else:
            self.start_train_requested.emit()

    def set_scan_status(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.scan_status_log.setText(f"{message}")
        color = "#de4b6b" if level == "ERROR" else "#5a9de6"
        self.scan_status_log.setStyleSheet(
            "QLabel#scanStatusLog {"
            "background-color: #130826;"
            f"color: {color};"
            "padding: 8px;"
            "}")

    def set_discovered_clients(self, clients):
        self._discovered_clients = clients
        registered_clients = [client for client in clients if client["already_registered"] and 1 <= client["esl_id"] <= 20]
        unregistered_clients = [client for client in clients if not client["already_registered"] or client["esl_id"] == 255]
        self.client_grid.set_discovered_clients(registered_clients)
        self.unregistered_clients_button.setText(f"Unregistered clients: {len(unregistered_clients)}")
        self._refresh_buttons()

    def reset_for_disconnect(self):
        self._discovered_clients = []
        self.scanning = False
        self.registered = False
        self.synced = False
        self.train_running = False
        self.train_command_pending = False
        self.connected = False
        self.polling = False
        self.monitoring_ready = False
        self.selected_esl_id = None
        self.scan_status_log.clear()
        self.seconds_edit.clear()
        self.client_grid.set_scanning(False)
        self.client_grid.set_discovered_clients([])
        self.unregistered_clients_button.setText("Unregistered clients: 0")
        self._refresh_buttons()

    def set_register_all_finished(self, success, registered_count):
        self.set_scan_status(
            f"Registered {registered_count} clients."
            if success else f"Register All failed. Registered: {registered_count}",
            "INFO" if success else "ERROR")

    def _refresh_train_button_icon(self):
        pixmap = QPixmap(str(self._resource_path("icons/train_running.png")))
        if pixmap.isNull():
            return
        pixmap = pixmap.scaled(QSize(40, 40), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        if self.train_running:
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor("#5f121b"), 3))
            painter.drawLine(3, 3, pixmap.width() - 3, pixmap.height() - 3)
            painter.end()
        self.start_train_button.setIcon(QIcon(pixmap))

    def show_operation_error(self, message):
        self.set_scan_status(message, "ERROR")

class DiscoveredClientItem(QWidget):
    clicked = Signal(object)

    def __init__(self, identity, registered=True, parent=None):
        super().__init__(parent)
        self.identity = identity
        self.registered = registered
        self.flags = None
        self.selected = False
        self._has_client = False
        self._scanning = False
        self._deregistered = False
        self.setObjectName("discoveredClientItem")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("disabled", True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.name_label = QLabel(f"ESL {identity:02d}" if registered else "ESL")
        self.name_label.setObjectName("discoveredClientId")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.name_label)
        self.setToolTip("Not discovered")

    def set_client(self, client):
        self.flags = client["flags"]
        self._has_client = True
        self._deregistered = bool(client.get("deregistered", False))
        self.setProperty("disabled", False)
        self.setProperty("flag", int(client["already_registered"]))
        self._refresh_disabled_state()
        self.name_label.setText(f"ESL {client['esl_id']:02d}")
        self.setToolTip(
            f"ESL ID: {client['esl_id']}\n"
            f"RFID: {client.get('rfid', '')}\n"
            f"Flags: {self.flags}\n"
            f"Battery: {client['battery']}\n"
            f"Group ID: {client['group_id']}\n"
            f"Seen in latest scan: {client['seen_in_latest_scan']}\n"
            f"Already registered: {client['already_registered']}")
        self._refresh_style()

    def clear_client(self):
        self.flags = None
        self._has_client = False
        self._deregistered = False
        self.selected = False
        self.setProperty("flag", "")
        self.setProperty("selected", False)
        self.setToolTip("Not discovered")
        self._refresh_disabled_state()
        self._refresh_style()

    def set_selected(self, selected):
        self.selected = selected
        self.setProperty("selected", selected)
        self._refresh_style()

    def set_scanning(self, scanning):
        self._scanning = scanning
        self._refresh_disabled_state()
        self._refresh_style()

    def set_deregistered(self, deregistered):
        self._deregistered = deregistered
        self.setProperty("deregistered", deregistered)
        self._refresh_disabled_state()
        self._refresh_style()

    def _refresh_disabled_state(self):
        self.setProperty("disabled", not self._has_client or self._scanning)

    def _refresh_style(self):
        self.style().unpolish(self)
        self.style().polish(self)
        self.name_label.style().unpolish(self.name_label)
        self.name_label.style().polish(self.name_label)
        self.update()
        self.name_label.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.property("disabled"):
            self.clicked.emit(self.identity)
        super().mousePressEvent(event)

class DiscoveredClientGrid(QGroupBox):
    selection_changed = Signal(list)

    def __init__(self, title, registered=True, parent=None):
        super().__init__(parent)
        self.setObjectName("discoveredClientGrid")
        self.setTitle(title)
        self.registered = registered
        self.items = {}
        self.clients = {}
        self.selected_ids = set()
        self.setMinimumHeight(200 if registered else 50)

        self.device_container = QWidget()
        self.device_container.setObjectName("discoveredClientGridContent")
        self.rows_layout = QVBoxLayout(self.device_container)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(0)
        self.row_layouts = []
        row_count = 4 if self.registered else 1
        for _ in range(row_count):
            row_layout = QHBoxLayout()
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(0)
            self.rows_layout.addLayout(row_layout, 1)
            self.row_layouts.append(row_layout)
        if not self.registered:
            self.setMinimumHeight(0)
            self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        if self.registered:
            layout.addWidget(self.device_container)
        else:
            scroll_area = QScrollArea()
            scroll_area.setObjectName("discoveredClientScrollArea")
            scroll_area.setWidgetResizable(True)
            scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll_area.setWidget(self.device_container)
            layout.addWidget(scroll_area)

        if self.registered:
            for esl_id in range(1, 21):
                item = DiscoveredClientItem(esl_id, registered=True, parent=self)
                item.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
                item.clicked.connect(self.toggle_selection)
                self.items[esl_id] = item
                self.row_layouts[(esl_id - 1) // 5].addWidget(item, 1)

    def set_discovered_clients(self, clients):
        if self.registered:
            for item in self.items.values():
                item.clear_client()
            self.clients = {}
            discovered_ids = set()
            for client in clients:
                esl_id = client["esl_id"]
                if esl_id not in self.items:
                    continue
                self.items[esl_id].set_client(client)
                self.clients[esl_id] = client
                discovered_ids.add(esl_id)
            self.selected_ids.intersection_update(discovered_ids)
            for esl_id, item in self.items.items():
                item.set_selected(esl_id in self.selected_ids)
        else:
            row_layout = self.row_layouts[0]
            while row_layout.count():
                item_layout = row_layout.takeAt(0)
                widget = item_layout.widget()
                if widget is not None:
                    widget.deleteLater()
            self.items.clear()
            self.clients.clear()
            self.selected_ids.clear()
            for index, client in enumerate(clients):
                identity = f"unregistered-{index}"
                item = DiscoveredClientItem(identity, registered=False, parent=self)
                item.setFixedSize(120, 40)
                item.clicked.connect(self.toggle_selection)
                item.set_client(client)
                self.items[identity] = item
                self.clients[identity] = client
                row_layout.addWidget(item, 0, Qt.AlignmentFlag.AlignLeft)
            self.device_container.adjustSize()
            self.adjustSize()

    def set_scanning(self, scanning):
        for item in self.items.values():
            item.set_scanning(scanning)

    def toggle_selection(self, identity):
        if identity not in self.items or self.items[identity].property("disabled"):
            return
        if identity in self.selected_ids:
            self.selected_ids.clear()
        else:
            self.selected_ids.clear()
            self.selected_ids.add(identity)
        for item_id, item in self.items.items():
            item.set_selected(item_id in self.selected_ids)
        self.selection_changed.emit(self.get_selected_ids())

    def get_selected_ids(self):
        return sorted(self.selected_ids, key=str)
