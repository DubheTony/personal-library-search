"""页面切换：旧页快照左移擦出，不做透明度叠加。"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, Qt
from PySide6.QtGui import QColor, QPixmap, QRegion
from PySide6.QtWidgets import QFrame, QLabel, QStackedWidget, QWidget

from ..theme import Theme


class FadeStack(QStackedWidget):
    """旧页左移擦出；新页在下面直接露出，避免双层叠影。"""

    def __init__(self, parent=None, duration: int = 280) -> None:
        super().__init__(parent)
        self._overlay = QLabel(self)
        self._overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._overlay.setScaledContents(True)
        self._overlay.hide()
        self._bg = "#F0F3F5"
        self._edge = QFrame(self._overlay)
        self._edge.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._edge.setStyleSheet("background:#161616; border:none;")
        self._edge.hide()
        self._animation = QPropertyAnimation(self._overlay, b"pos", self)
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(QEasingCurve.InOutQuint)
        self._animation.finished.connect(self._finish)

    def set_theme(self, theme: Theme) -> None:
        self._bg = theme.bg
        self._edge.setStyleSheet(f"background:{theme.text}; border:none;")

    def setCurrentWidget(self, widget: QWidget) -> None:  # noqa: N802
        current = self.currentWidget()
        if widget is current or not self.isVisible() or current is None:
            super().setCurrentWidget(widget)
            return
        snapshot = self._snapshot(current)
        super().setCurrentWidget(widget)
        if snapshot.isNull() or self.width() <= 0 or self.height() <= 0:
            return
        self._animation.stop()
        self._overlay.setPixmap(snapshot)
        self._overlay.setGeometry(0, 0, self.width(), self.height())
        self._edge.setGeometry(self.width() - 2, 0, 2, self.height())
        self._overlay.move(0, 0)
        self._overlay.show()
        self._overlay.raise_()
        self._edge.show()
        self._edge.raise_()
        self._animation.setStartValue(QPoint(0, 0))
        self._animation.setEndValue(QPoint(-self.width(), 0))
        self._animation.start()

    def _snapshot(self, widget: QWidget) -> QPixmap:
        size = widget.size()
        if size.width() <= 0 or size.height() <= 0:
            return QPixmap()
        ratio = widget.devicePixelRatioF() or 1.0
        pixmap = QPixmap(
            max(1, int(size.width() * ratio)),
            max(1, int(size.height() * ratio)),
        )
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QColor(self._bg))
        widget.render(
            pixmap,
            QPoint(),
            QRegion(),
            QWidget.RenderFlag.DrawChildren,
        )
        return pixmap

    def _finish(self) -> None:
        self._overlay.hide()
        self._edge.hide()
        self._overlay.move(0, 0)

    def resizeEvent(self, event) -> None:  # noqa: N802
        if self._overlay.isVisible():
            self._animation.stop()
            self._overlay.hide()
            self._edge.hide()
        super().resizeEvent(event)
