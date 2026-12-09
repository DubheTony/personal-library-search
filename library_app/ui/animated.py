"""页面切换：用酸性黄遮罩盖住旧页，在遮罩下换页，再滑出遮罩。"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QRect, QTimer, Qt
from PySide6.QtCore import QPropertyAnimation
from PySide6.QtWidgets import QStackedWidget, QWidget

# 从上一级包的 theme 模块导入主题类型。
from ..theme import Theme


class FadeStack(QStackedWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._busy = False
        self._pending: QWidget | None = None
        self._mask = QWidget(self)
        self._mask.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._mask.setStyleSheet("background:#FFFA00; border:none;")
        self._mask.hide()
        self._cover = QPropertyAnimation(self._mask, b"geometry", self)
        self._cover.setDuration(200)
        self._cover.setEasingCurve(QEasingCurve.InOutQuint)
        self._cover.finished.connect(self._covered)
        self._reveal = QPropertyAnimation(self._mask, b"geometry", self)
        self._reveal.setDuration(220)
        self._reveal.setEasingCurve(QEasingCurve.InOutQuint)
        self._reveal.finished.connect(self._revealed)

    def set_theme(self, theme: Theme) -> None:
        return

    def setCurrentWidget(self, widget: QWidget) -> None:  # noqa: N802
        current = self.currentWidget()
        if widget is current or not self.isVisible() or current is None:
            super().setCurrentWidget(widget)
            return
        if self._busy:
            self._pending = widget
            return
        self._busy = True
        self._pending = widget
        width, height = self.width(), self.height()
        if width <= 0 or height <= 0:
            self._busy = False
            self._pending = None
            super().setCurrentWidget(widget)
            return
        self._mask.setGeometry(QRect(0, 0, 0, height))
        self._mask.show()
        self._mask.raise_()
        self._cover.stop()
        self._cover.setStartValue(QRect(0, 0, 0, height))
        self._cover.setEndValue(QRect(0, 0, width, height))
        self._cover.start()

    def _covered(self) -> None:
        if self._pending is not None:
            super().setCurrentWidget(self._pending)
        self._mask.show()
        self._mask.raise_()
        QTimer.singleShot(60, self._start_reveal)

    def _start_reveal(self) -> None:
        width, height = self.width(), self.height()
        self._mask.setGeometry(QRect(0, 0, width, height))
        self._mask.raise_()
        self._reveal.stop()
        self._reveal.setStartValue(QRect(0, 0, width, height))
        self._reveal.setEndValue(QRect(width, 0, width, height))
        self._reveal.start()

    def _revealed(self) -> None:
        self._mask.hide()
        self._busy = False
        pending = self._pending
        self._pending = None
        if pending is not None and pending is not self.currentWidget():
            self.setCurrentWidget(pending)

    def resizeEvent(self, event) -> None:  # noqa: N802
        if self._mask.isVisible():
            self._cover.stop()
            self._reveal.stop()
            self._mask.hide()
            self._busy = False
            self._pending = None
        super().resizeEvent(event)
