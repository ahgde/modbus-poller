
import logging
from datetime import datetime

from PySide6.QtCore import Slot
from PySide6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor, QFontMetricsF, QTextBlockFormat
from PySide6.QtWidgets import QDialog, QPlainTextEdit, QVBoxLayout, QTextEdit


class LogWindow(QDialog):
    LEVEL_COLORS = {
        logging.DEBUG: "#de864b",
        logging.INFO: "#5a9de6",
        logging.WARNING: "#deca4b",
        logging.ERROR: "#de4b6b",
        logging.CRITICAL: "#d42f4d"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Log")
        self.resize(950, 550)
        self.log_output = QTextEdit(self)
        self.log_output.setReadOnly(True)
        self.log_output.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        font = QFont("Courier Prime", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.log_output.setFont(font)
        self.log_output.setObjectName("log")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.log_output)

    @Slot(object)
    def append_record(self, record):
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        prefix = f"{timestamp}    >>    "
        lines = record.getMessage().splitlines() or [""]
        char_format = QTextCharFormat()
        char_format.setForeground(QColor(self.LEVEL_COLORS.get(record.levelno, "#d4d4d4")))
        metrics = QFontMetricsF(self.log_output.font())
        prefix_width = metrics.horizontalAdvance(prefix)
        first_block = QTextBlockFormat()
        first_block.setLeftMargin(prefix_width)
        first_block.setTextIndent(-prefix_width)
        continuation_block = QTextBlockFormat()
        continuation_block.setLeftMargin(prefix_width)
        continuation_block.setTextIndent(0)
        cursor = self.log_output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        block_format = QTextBlockFormat()
        block_format.setIndent(0)
        block_format.setLeftMargin(prefix_width)
        block_format.setTextIndent(-prefix_width)
        if not self.log_output.document().isEmpty():
            cursor.insertBlock()
        cursor.setBlockFormat(block_format)
        cursor.insertText(prefix + lines[0], char_format)
        for line in lines[1:]:
            cursor.insertBlock()
            cursor.setBlockFormat(block_format)
            cursor.insertText(line, char_format)
        if record.exc_info:
            for line in logging.Formatter().formatException(record.exc_info).splitlines():
                cursor.insertBlock()
                cursor.setBlockFormat(block_format)
                cursor.insertText(line, char_format)
        self.log_output.setTextCursor(cursor)
        self.log_output.ensureCursorVisible()

