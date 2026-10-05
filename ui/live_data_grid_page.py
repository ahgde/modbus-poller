from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget
)


class LiveDataGrid(QGroupBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("liveDataGrid")
        self.setMinimumHeight(350)

        title_bar = QWidget()
        title_bar.setObjectName("panelTitleBar")

        title_layout = QVBoxLayout(title_bar)
        title_layout.setContentsMargins(12, 8, 12, 8)

        title_label = QLabel("ESL Data")
        title_label.setObjectName("panelTitleLabel")
        title_layout.addWidget(title_label)

        self.table = QTableWidget(20, 5)
        self.table.setObjectName("liveDataTable")
        self.table.setHorizontalHeaderLabels([
            "ESL",
            "RFID",
            "Battery",
            "Vibration",
            "Timestamp"
        ])
        self.table.horizontalHeader().setObjectName("liveDataHorizontalHeader")
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setFocusPolicy(Qt.NoFocus)

        for row in range(20):
            esl_item = QTableWidgetItem(str(row+1))
            esl_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row, 0, esl_item)
            self.table.setItem(row, 1, QTableWidgetItem("-"))
            self.table.setItem(row, 2, QTableWidgetItem("-"))
            self.table.setItem(row, 3, QTableWidgetItem("-"))
            self.table.setItem(row, 4, QTableWidgetItem("-"))

        for column in range(5):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.Stretch)

        for column in range(5):
            self.table.item(0, column).setData(Qt.UserRole, "firstRow")

        content = QWidget()
        content.setObjectName("liveDataGridContent")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)
        content_layout.addWidget(self.table)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(title_bar)
        layout.addWidget(content)

    def update_data(self, esls):
        for esl in esls:
            row = esl.esl_id - 1
            self._update_row(row, esl)

    def _update_row(self, row, esl):
        self.table.item(row, 0).setText(str(esl.esl_id))
        self.table.item(row, 1).setText(esl.rfid)
        self.table.item(row, 2).setText(str(esl.battery))
        self.table.item(row, 3).setText(str(esl.vibration))
        self.table.item(row, 4).setText(str(esl.timestamp))
    