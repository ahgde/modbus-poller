from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
    QGraphicsOpacityEffect,
    QScrollArea,
    QSizePolicy,
    QPushButton
)
from PySide6.QtCore import Qt, Signal, QRectF, QTimer, QPropertyAnimation
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from datetime import datetime


class ESLWidget(QWidget):
    def __init__(self, esl_id, parent=None):
        super().__init__(parent)
        self.esl_id = esl_id
        self.last_alert_timestamp = None
        self._vibration_active = False

        self.setObjectName("eslWidget")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty("disabled", True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_widget.setObjectName("eslWidgetHeader")
        self.name_label = QLabel(f"ESL {self.esl_id}")
        self.name_label.setObjectName("eslWidgetLabel")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.battery_label = QLabel()
        self.battery_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.status_label = QPushButton("VIBRATION")
        self.status_label.setVisible(False)
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        header_layout.addWidget(self.name_label)
        header_layout.addStretch()
        header_layout.addWidget(self.status_label)
        header_layout.addWidget(self.battery_label)

        self.rfid_label = QLabel("RFID: ")
        self.rfid_label.setObjectName("rfidLabel")

        timestamp_layout = QHBoxLayout()
        self.timestamp_label = QLabel("Timestamp: ")
        self.vibration_label = QLabel("Last Vibration: ")
        self.timestamp_label.setObjectName("tinyLabel")
        self.vibration_label.setObjectName("tinyLabel")
        timestamp_layout.addWidget(self.timestamp_label)
        timestamp_layout.addStretch()
        timestamp_layout.addWidget(self.vibration_label)
        timestamp_layout.addStretch()

        layout.addWidget(header_widget)
        layout.addWidget(self.rfid_label)
        layout.addLayout(timestamp_layout)

    def _refresh_style(self):
        for widget in (self, *self.findChildren(QWidget)):
            style = widget.style()
            style.unpolish(widget)
            style.polish(widget)
            widget.update()

    def activate(self):
        if self.property("disabled") is False:
            return
        self.setProperty("disabled", False)
        self.style().unpolish(self)
        self.style().polish(self)
        self._refresh_style()
        self.update()

    def _update_battery_icon(self, battery):
        pixmap = QPixmap(44, 24)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        outline = QColor("#2B656B")
        painter.setPen(QPen(outline, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(2, 4, 34, 16), 3, 3)
        painter.drawRoundedRect(QRectF(37, 9, 4, 6), 1, 1)
        if battery is None:
            painter.setPen(outline)
            painter.drawText(
                QRectF(2, 4, 34, 16),
                Qt.AlignmentFlag.AlignCenter,
                "?")
        else:
            level = max(0, min(100, int(battery)))
            if level < 20:
                fill = QColor("#F67474")
            elif level < 50:
                fill = QColor("#FCDE70")
            else:
                fill = QColor("#8BFC8F")
            fill_width = 26 * level / 100
            if fill_width > 0:
                painter.fillRect(QRectF(5, 7, fill_width, 10), fill)
            painter.setPen(outline)
            painter.drawText(
                QRectF(2, 4, 34, 16),
                Qt.AlignmentFlag.AlignCenter,
                f"{int(battery)}")
        painter.end()
        self.battery_label.setPixmap(pixmap)
        self.battery_label.setToolTip("Battery level unknown" if battery is None else f"Battery: {level}%")

    def _refresh_vibration(self, vibration):
        if vibration:
            self.status_label.setVisible(True)
        else:
            self.status_label.setVisible(False)

    def update_data(self, esl):
        self.rfid_label.setText(f"RFID: {esl.rfid}")
        self.timestamp_label.setText(f"Timestamp: {self._format_timestamp(esl.timestamp)}")
        self.timestamp_label.setToolTip(f"{self._format_timestamp(esl.timestamp)}")
        self._update_battery_icon(esl.battery)
        vibration = bool(esl.vibration)
        self._refresh_vibration(vibration)
        if vibration and not self._vibration_active:
            self.last_alert_timestamp = datetime.now().timestamp()
        self._vibration_active = vibration
        if self.last_alert_timestamp is None:
            self.vibration_label.setText("Last Vibration:")
        else:
            last_alert = datetime.now().timestamp() - self.last_alert_timestamp
            self.vibration_label.setText(f"Last Vibration: {self._digest_timestamp(last_alert)}")
            self.vibration_label.setToolTip(f"Last Vibration: {self._format_timestamp(self.last_alert_timestamp)}")

    def _format_timestamp(self, timestamp):
        return datetime.fromtimestamp(timestamp).strftime("%d-%m-%Y %H:%M:%S")

    def _digest_timestamp(self, seconds):
        seconds = int(seconds)
        if seconds < 60:
            return f"{seconds} second{'s' if seconds != 1 else ''}"
        if seconds < 3600:
            minutes = seconds // 60
            remaining = seconds % 60
            return f"{minutes}m"
        if seconds < 86400:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        return f"{days}d {hours}h"

class LiveDataGrid(QGroupBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("liveDataGrid")
        self.setMinimumHeight(350)
        self.esl_widgets = {}

        self.device_container = QWidget()
        self.device_container.setObjectName("liveDataGridContent")

        self.device_layout = QVBoxLayout(self.device_container)
        self.device_layout.setContentsMargins(8, 8, 8, 8)
        self.device_layout.setSpacing(8)

        for row in range(10):
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            for column in range(2):
                esl_id = row * 2 + column + 1
                widget = ESLWidget(esl_id)
                widget.setMinimumSize(250, 120)
                widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                self.esl_widgets[esl_id] = widget
                row_layout.addWidget(widget)
            self.device_layout.addLayout(row_layout)
        self.device_layout.addStretch()

        scroll_area = QScrollArea()
        scroll_area.setObjectName("liveDataScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setWidget(self.device_container)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(scroll_area)

    def _isempty(self, esl):
        return (esl.timestamp == 0 and not esl.rfid.strip("\x00 \t\r\n") and esl.battery == 0 and esl.vibration == 0)

    def clear(self):
        for widget in self.esl_widgets.values():
            widget.setProperty("disabled", True)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            widget.update()
            widget.last_alert_timestamp = None
            widget._vibration_active = False
            widget.rfid_label.setText("RFID: ")
            widget.timestamp_label.setText("Timestamp: ")
            widget.timestamp_label.setToolTip("")
            widget.vibration_label.setText("Last Vibration: ")
            widget.vibration_label.setToolTip("")
            widget.status_label.setVisible(False)
            widget._update_battery_icon(None)

    def update_data(self, esls):
        for esl in esls:
            if self._isempty(esl):
                continue
            widget = self.esl_widgets.get(esl.esl_id)
            if widget is not None:
                widget.activate()
                widget.update_data(esl)
