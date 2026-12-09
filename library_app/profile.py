"""本机资料卡：名字与预设头像。

资料不联网，保存到项目根目录的隐藏 JSON 文件。头像只用代码绘制，
不读取用户图片，避免路径、尺寸和格式问题。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

# 从当前包的 theme 模块导入主题类型。
from .theme import Theme

DEFAULT_NAME = "ATLAS"
MAX_NAME_CHARS = 12
MAX_NAME_BYTES = 24


@dataclass(frozen=True)  # 按字段生成构造方法，记录预设头像的编号、配色和图形；字段不能重新赋值。
class AvatarPreset:
    key: str
    name: str
    background: str  # signal / accent / panel_alt / card
    shape: str


AVATAR_PRESETS: tuple[AvatarPreset, ...] = (
    AvatarPreset("signal", "信号", "signal", "diamond"),
    AvatarPreset("orbit", "轨道", "accent", "orbit"),
    AvatarPreset("grid", "网格", "panel_alt", "grid"),
    AvatarPreset("slash", "斜线", "signal", "slash"),
    AvatarPreset("stack", "层叠", "accent", "stack"),
    AvatarPreset("ring", "环形", "signal", "ring"),
    AvatarPreset("notch", "切角", "panel_alt", "notch"),
    AvatarPreset("cross", "十字", "card", "cross"),
)
AVATAR_BY_KEY = {preset.key: preset for preset in AVATAR_PRESETS}
DEFAULT_AVATAR = AVATAR_PRESETS[0].key


def default_profile_path() -> Path:
    return Path(__file__).resolve().parents[1] / ".atlas_profile.json"


@dataclass(frozen=True)  # 按字段生成构造方法，记录本机资料卡的名称和头像编号；字段不能重新赋值。
class Profile:
    name: str = DEFAULT_NAME
    avatar: str = DEFAULT_AVATAR


def validate_name(raw: str) -> tuple[bool, str, str]:
    """返回 (是否有效, 清理后的名字, 错误提示)。"""
    name = " ".join(str(raw).split())
    if not name:
        return False, "", "名字不能为空"
    if len(name) > MAX_NAME_CHARS:
        return False, name, f"名字最多 {MAX_NAME_CHARS} 个字符"
    size = len(name.encode("utf-8"))
    if size > MAX_NAME_BYTES:
        return False, name, f"名字最多 {MAX_NAME_BYTES} 字节"
    return True, name, ""


def normalize_profile(name: object, avatar: object) -> Profile:
    clean_name = DEFAULT_NAME
    if isinstance(name, str):
        ok, candidate, _ = validate_name(name)
        if ok:
            clean_name = candidate
    clean_avatar = avatar if isinstance(avatar, str) and avatar in AVATAR_BY_KEY else DEFAULT_AVATAR
    return Profile(clean_name, clean_avatar)


class ProfileStore:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path is not None else default_profile_path()

    def load(self) -> Profile:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return Profile()
        if not isinstance(payload, dict):
            return Profile()
        return normalize_profile(payload.get("name"), payload.get("avatar"))

    def save(self, profile: Profile) -> bool:
        payload = {"version": 1, "name": profile.name, "avatar": profile.avatar}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_name(self.path.name + ".tmp")
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(self.path)
        except OSError:
            return False
        return True


def _base_path(rect: QRectF) -> QPainterPath:
    cut = min(rect.width(), rect.height()) * 0.18
    path = QPainterPath()
    path.moveTo(rect.left(), rect.top())
    path.lineTo(rect.right(), rect.top())
    path.lineTo(rect.right(), rect.bottom() - cut)
    path.lineTo(rect.right() - cut, rect.bottom())
    path.lineTo(rect.left(), rect.bottom())
    path.closeSubpath()
    return path


def paint_avatar(p: QPainter, rect: QRectF, key: str, theme: Theme) -> None:
    """在 rect 里画一个预设头像；调用方负责 QPainter 的生命周期。"""
    preset = AVATAR_BY_KEY.get(key, AVATAR_PRESETS[0])
    background = {
        "signal": theme.signal,
        "accent": theme.accent,
        "panel_alt": theme.panel_alt,
        "card": theme.card,
    }.get(preset.background, theme.signal)
    fg = "#161616" if preset.background == "signal" else theme.on_accent
    if preset.background in ("panel_alt", "card"):
        fg = theme.text
    base = _base_path(rect)
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(background))
    p.drawPath(base)
    p.setClipPath(base)
    p.setBrush(QColor(fg))
    p.setPen(Qt.NoPen)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    cx, cy = rect.center().x(), rect.center().y()
    shape = preset.shape
    if shape == "diamond":
        path = QPainterPath()
        path.moveTo(cx, y + h * 0.18)
        path.lineTo(x + w * 0.82, cy)
        path.lineTo(cx, y + h * 0.82)
        path.lineTo(x + w * 0.18, cy)
        path.closeSubpath()
        p.drawPath(path)
    elif shape == "orbit":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(theme.signal), max(2.0, w * 0.08)))
        p.drawEllipse(rect.adjusted(w * 0.18, h * 0.18, -w * 0.18, -h * 0.18))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.signal))
        p.drawEllipse(QRectF(x + w * 0.58, y + h * 0.15, w * 0.17, h * 0.17))
    elif shape == "grid":
        gap = w * 0.08
        cell = (w - gap * 3) / 2
        for row in range(2):
            for col in range(2):
                if (row + col) % 2:
                    p.setBrush(QColor(theme.signal))
                else:
                    p.setBrush(QColor(theme.accent))
                p.drawRect(
                    QRectF(
                        x + gap + col * (cell + gap),
                        y + gap + row * (cell + gap),
                        cell,
                        cell,
                    )
                )
    elif shape == "slash":
        p.setPen(QPen(QColor(fg), max(2.0, w * 0.09)))
        for offset in (-0.25, 0.05, 0.35, 0.65):
            p.drawLine(
                x + w * offset,
                y + h * 0.9,
                x + w * (offset + 0.35),
                y + h * 0.1,
            )
    elif shape == "stack":
        p.setBrush(QColor(theme.signal))
        for offset in (0.2, 0.43, 0.66):
            p.drawRect(QRectF(x + w * 0.18, y + h * offset, w * 0.64, h * 0.13))
    elif shape == "ring":
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(fg), max(2.0, w * 0.09)))
        p.drawEllipse(rect.adjusted(w * 0.22, h * 0.22, -w * 0.22, -h * 0.22))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.signal))
        p.drawEllipse(QRectF(cx - w * 0.08, cy - h * 0.08, w * 0.16, h * 0.16))
    elif shape == "notch":
        path = QPainterPath()
        path.moveTo(x + w * 0.18, y + h * 0.18)
        path.lineTo(x + w * 0.82, y + h * 0.18)
        path.lineTo(x + w * 0.82, y + h * 0.62)
        path.lineTo(x + w * 0.58, y + h * 0.82)
        path.lineTo(x + w * 0.18, y + h * 0.82)
        path.closeSubpath()
        p.setBrush(QColor(theme.signal))
        p.drawPath(path)
    else:  # cross
        p.setBrush(QColor(theme.signal))
        p.drawRect(QRectF(x + w * 0.42, y + h * 0.16, w * 0.16, h * 0.68))
        p.drawRect(QRectF(x + w * 0.16, y + h * 0.42, w * 0.68, h * 0.16))
    p.restore()
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(theme.line), max(1.0, w * 0.025)))
    p.drawPath(base)
    p.restore()
