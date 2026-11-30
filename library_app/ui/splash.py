"""启动页：按终末地官网加载页的暗色结构，换成 ATLAS 自己的内容。"""
from __future__ import annotations

import math

from PySide6.QtCore import (
    QEasingCurve,
    QElapsedTimer,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QTimer,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication, QWidget

from ..theme import THEMES

INK = QColor("#F2F2F2")
MUTED = QColor("#8C8C8C")
FAINT = QColor("#5A5A5A")
SIGNAL = QColor("#FFFA00")
DARK = QColor("#0B0B0B")


class SplashScreen(QWidget):
    """暗色加载页：左侧竖黄线、顶部大百分比、中央字标、细线标语。"""

    MIN_MS = 1000

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint,
        )
        self.setWindowTitle("ATLAS")
        self._theme = THEMES["drafting"]
        self._ready = False
        self._started = False
        self._start = QElapsedTimer()
        self._window = None
        self._fullscreen = True
        self._exit_anim = None
        self._progress = 0.05
        self._target = 0.05
        self._status = "正在启动"
        self._yellow = 0.0
        self._exit_elapsed = 0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._exit_timer = QTimer(self)
        self._exit_timer.setInterval(16)
        self._exit_timer.timeout.connect(self._exit_tick)
        screen = QApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.geometry())
        self.setWindowOpacity(1.0)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if not self._started:
            self._started = True
            self._start.start()
            self._timer.start()

    def set_stage(self, progress: float, status: str) -> None:
        """真实阶段进度：服务、索引、界面和就绪。"""
        self._target = max(self._progress, min(1.0, progress))
        self._status = status
        self.update()

    def finish(self, window: QWidget, fullscreen: bool = True) -> None:
        self._window = window
        self._fullscreen = fullscreen
        self._ready = True
        self._target = 1.0
        self._status = "准备就绪"
        self.update()
        elapsed = self._start.elapsed() if self._start.isValid() else 0
        QTimer.singleShot(max(0, self.MIN_MS - elapsed), self._reveal)

    def _tick(self) -> None:
        delta = self._target - self._progress
        if abs(delta) < 0.002:
            self._progress = self._target
        else:
            self._progress += delta * 0.10
        self.update()

    def _reveal(self) -> None:
        window = self._window
        if window is None:
            self.close()
            return
        self._progress = 1.0
        self._target = 1.0
        self.update()
        self.repaint()
        if self._fullscreen:
            window.showFullScreen()
        else:
            window.show()
        window.raise_()
        self.raise_()
        self._yellow = 0.0
        self._exit_elapsed = 0
        self._exit_timer.start()

    def _exit_tick(self) -> None:
        """按官网顺序：0.5 s 后黄色从左扫满 0.6 s，停 0.3 s 再淡出。"""
        self._exit_elapsed += 16
        delay, wipe, hold = 500, 600, 300
        elapsed = self._exit_elapsed
        if elapsed < delay:
            self._yellow = 0.0
        elif elapsed < delay + wipe:
            phase = (elapsed - delay) / wipe
            self._yellow = phase * phase
        else:
            self._yellow = 1.0
        self.update()
        if elapsed >= delay + wipe + hold:
            self._exit_timer.stop()
            self._fade_out()

    def _fade_out(self) -> None:
        animation = QPropertyAnimation(self, b"windowOpacity", self)
        animation.setDuration(1000)
        animation.setEasingCurve(QEasingCurve.InOutQuint)
        animation.setStartValue(1.0)
        animation.setEndValue(0.0)
        animation.finished.connect(self._done)
        self._exit_anim = animation
        animation.start()

    def _done(self) -> None:
        self._timer.stop()
        self._exit_timer.stop()
        self.close()
        if self._window is not None:
            self._window.activateWindow()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        self._exit_timer.stop()
        super().closeEvent(event)

    # ---------- 背景 ----------
    def _draw_backdrop(self, p: QPainter, width: int, height: int) -> None:
        cx, cy = width * 0.58, height * 0.46
        base = min(width, height)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 9), 1))
        for factor in (0.17, 0.27, 0.37, 0.47):
            radius = base * factor
            p.drawEllipse(QPointF(cx, cy), radius, radius)
        p.setPen(QPen(QColor(255, 255, 255, 7), 1))
        for angle in range(0, 360, 30):
            radians = math.radians(angle)
            inner = base * 0.16
            outer = base * 0.47
            p.drawLine(
                QPointF(cx + math.cos(radians) * inner, cy + math.sin(radians) * inner),
                QPointF(cx + math.cos(radians) * outer, cy + math.sin(radians) * outer),
            )

        p.setPen(QPen(QColor(255, 255, 255, 11), 1))
        p.setBrush(QColor(255, 255, 255, 4))
        cards = [
            (-14, -0.20, 0.02, 0.20, 0.12),
            (8, 0.18, -0.13, 0.16, 0.10),
            (22, 0.25, 0.12, 0.13, 0.08),
            (-24, -0.32, 0.16, 0.11, 0.07),
        ]
        for angle, dx, dy, cw, ch in cards:
            p.save()
            p.translate(cx + width * dx, cy + height * dy)
            p.rotate(angle)
            p.drawRect(
                QRectF(
                    -width * cw / 2,
                    -height * ch / 2,
                    width * cw,
                    height * ch,
                )
            )
            p.restore()

    # ---------- 绘制 ----------
    def paintEvent(self, event) -> None:  # noqa: N802
        width, height = self.width(), self.height()
        theme = self._theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), DARK)
        self._draw_backdrop(p, width, height)

        elapsed = self._start.elapsed() if self._start.isValid() else 0
        reveal = min(1.0, elapsed / 650.0)

        # 左侧：竖黄线 + 百分比 + 状态
        progress = max(0.0, min(1.0, self._progress))
        p.fillRect(QRectF(0, 0, 3, height * progress), SIGNAL)
        percent = int(round(progress * 100))
        number_size = max(42, min(76, int(height * 0.065)))
        number_font = QFont(theme.mono)
        number_font.setPixelSize(number_size)
        number_font.setBold(True)
        p.setFont(number_font)
        p.setPen(SIGNAL)
        top = height * 0.10
        number = str(percent)
        p.drawText(
            QRectF(36, top, width * 0.20, number_size * 1.15),
            Qt.AlignLeft | Qt.AlignTop,
            number,
        )
        percent_font = QFont(theme.mono)
        percent_font.setPixelSize(max(16, int(number_size * 0.38)))
        p.setFont(percent_font)
        number_width = QFontMetrics(number_font).horizontalAdvance(number)
        p.drawText(
            QRectF(36 + number_width + 3, top + number_size * 0.58, 40, 24),
            Qt.AlignLeft | Qt.AlignTop,
            "%",
        )
        status_font = QFont(theme.sans)
        status_font.setPixelSize(11)
        p.setFont(status_font)
        p.setPen(MUTED)
        p.drawText(
            QRectF(36, top + number_size + 10, width * 0.22, 20),
            Qt.AlignLeft | Qt.AlignTop,
            self._status,
        )
        meta_font = QFont(theme.mono)
        meta_font.setPixelSize(9)
        meta_font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        p.setFont(meta_font)
        p.setPen(FAINT)
        p.drawText(
            QRectF(36, top + number_size + 34, width * 0.22, 16),
            Qt.AlignLeft | Qt.AlignTop,
            "LOCAL / OFFLINE",
        )

        # 中央字标
        p.save()
        p.setOpacity(reveal)
        brand_size = max(72, min(120, int(height * 0.105)))
        brand_font = QFont(theme.mono)
        brand_font.setPixelSize(brand_size)
        brand_font.setBold(True)
        p.setFont(brand_font)
        p.setPen(INK)
        logo_y = height * 0.205
        logo_center = width * 0.67
        p.drawText(
            QRectF(logo_center - width * 0.30, logo_y, width * 0.60, brand_size * 1.22),
            Qt.AlignCenter,
            "ATLAS",
        )
        cn_font = QFont(theme.serif)
        cn_font.setPixelSize(max(18, int(height * 0.023)))
        cn_font.setBold(True)
        p.setFont(cn_font)
        p.setPen(INK)
        p.drawText(
            QRectF(logo_center - width * 0.30, logo_y + brand_size * 0.98, width * 0.60, 32),
            Qt.AlignCenter,
            "个人资料库",
        )

        # 细线 + 黄色三角 + 标语
        line_y = height * 0.44
        line_left = width * 0.50
        line_right = width * 0.95
        p.setPen(QPen(QColor(180, 180, 180, 110), 1))
        p.drawLine(QPointF(line_left, line_y), QPointF(line_right, line_y))
        p.setPen(Qt.NoPen)
        p.setBrush(SIGNAL)
        marker_x = width * 0.62
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(marker_x, line_y - 3),
                    QPointF(marker_x + 9, line_y - 3),
                    QPointF(marker_x + 4.5, line_y + 4),
                ]
            )
        )
        tagline_font = QFont(theme.mono)
        tagline_font.setPixelSize(12)
        tagline_font.setLetterSpacing(QFont.AbsoluteSpacing, 2.2)
        p.setFont(tagline_font)
        p.setPen(QColor("#E8E8E8"))
        p.drawText(
            QRectF(line_left, line_y + 18, line_right - line_left, 22),
            Qt.AlignCenter,
            "LOCAL ARCHIVE / INTO THE INDEX",
        )
        p.restore()
        if self._yellow > 0.0:
            p.fillRect(
                QRectF(0, 0, width * self._yellow, height),
                SIGNAL,
            )
        p.end()
