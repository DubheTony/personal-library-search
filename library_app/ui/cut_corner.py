"""给按钮和可点击卡片切掉右下角；切角只表示“可以按”。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint
from PySide6.QtGui import QPolygon, QRegion
from PySide6.QtWidgets import QPushButton, QWidget

# 从当前包的 widgets 模块导入可点击卡片。
from .widgets import ClickableCard

CUT = 7
BUTTONS = {"SearchButton", "Segment"}
CARDS = {"ResultCard", "RecCard", "DocRow"}


def _cut_region(widget: QWidget) -> QRegion:
    width, height = widget.width(), widget.height()
    cut = min(CUT, width // 3, height // 3)
    if cut <= 0:
        return QRegion()
    polygon = QPolygon(
        [
            QPoint(0, 0),
            QPoint(width, 0),
            QPoint(width, height - cut),
            QPoint(width - cut, height),
            QPoint(0, height),
        ]
    )
    return QRegion(polygon)


def wants_cut(widget: QWidget) -> bool:
    if isinstance(widget, QPushButton):
        return widget.objectName() in BUTTONS
    if isinstance(widget, ClickableCard):
        return widget.objectName() in CARDS
    return False


class CutCornerFilter(QObject):
    """在控件首次显示或改变尺寸时重设切角遮罩。"""

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if event.type() in (QEvent.Resize, QEvent.Show, QEvent.Polish):
            if isinstance(watched, QWidget) and wants_cut(watched):
                watched.setMask(_cut_region(watched))
        return False
