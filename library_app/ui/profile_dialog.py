"""更换本机资料卡：预设头像 + 受限的名字输入。"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# 从上一级包的 profile 模块导入本机资料卡和头像相关对象。
from ..profile import (
    AVATAR_BY_KEY,
    AVATAR_PRESETS,
    MAX_NAME_BYTES,
    MAX_NAME_CHARS,
    Profile,
    paint_avatar,
    validate_name,
)
# 从上一级包的 theme 模块导入主题类型。
from ..theme import Theme


class AvatarOption(QAbstractButton):
    def __init__(self, key: str, label: str, theme: Theme, parent=None) -> None:
        super().__init__(parent)
        self.key = key
        self.label = label
        self._theme = theme
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(label)
        self.setFixedSize(66, 78)

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(66, 78)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(9, 3, 48, 48)
        paint_avatar(p, rect, self.key, self._theme)
        if self.isChecked():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(self._theme.accent), 2))
            p.drawRoundedRect(
                QRectF(2, -3, 62, 62), self._theme.radius + 2, self._theme.radius + 2
            )
            p.setBrush(QColor(self._theme.signal))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(47, 47, 8, 8))
        font = QFont(self._theme.sans)
        font.setPixelSize(10)
        p.setFont(font)
        p.setPen(QColor(self._theme.text_dim if self.isChecked() else self._theme.muted))
        p.drawText(QRectF(0, 55, self.width(), 18), Qt.AlignCenter, self.label)
        p.end()


class ProfileDialog(QDialog):
    def __init__(self, profile: Profile, theme: Theme, parent=None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._selected_avatar = profile.avatar
        self.result_profile = profile
        self.setObjectName("ProfileDialog")
        self.setWindowTitle("更换头像和名字")
        self.setModal(True)
        self.setMinimumWidth(430)
        self.setMaximumWidth(470)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 18)
        root.setSpacing(12)

        title = QLabel("资料卡")
        title.setObjectName("SectionTitle")
        sub = QLabel("名字和头像只保存在本机，不需要上传图片。")
        sub.setObjectName("Note")
        sub.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(sub)

        name_label = QLabel("名字")
        name_label.setObjectName("AlgoTitle")
        self.name_edit = QLineEdit(profile.name)
        self.name_edit.setObjectName("ProfileName")
        self.name_edit.setMaxLength(MAX_NAME_CHARS)
        self.name_edit.setPlaceholderText("输入名字")
        self.name_edit.textChanged.connect(self._validate)
        root.addWidget(name_label)
        root.addWidget(self.name_edit)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(8)
        self.counter = QLabel("")
        self.counter.setObjectName("ProfileCounter")
        self.error = QLabel("")
        self.error.setObjectName("ProfileError")
        self.error.setWordWrap(True)
        meta_row.addWidget(self.error, 1)
        meta_row.addWidget(self.counter, 0)
        root.addLayout(meta_row)

        avatar_label = QLabel("预设头像")
        avatar_label.setObjectName("AlgoTitle")
        root.addWidget(avatar_label)
        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(8)
        self.avatar_group = QButtonGroup(self)
        self.avatar_group.setExclusive(True)
        self.avatar_buttons: dict[str, AvatarOption] = {}
        for index, preset in enumerate(AVATAR_PRESETS):
            option = AvatarOption(preset.key, preset.name, theme)
            option.setChecked(preset.key == profile.avatar)
            option.clicked.connect(lambda checked=False, key=preset.key: self._choose(key))
            self.avatar_group.addButton(option)
            self.avatar_buttons[preset.key] = option
            self.grid.addWidget(option, index // 4, index % 4)
        root.addLayout(self.grid)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 2, 0, 0)
        buttons.setSpacing(8)
        buttons.addStretch(1)
        cancel = QPushButton("取消")
        cancel.setObjectName("LinkButton")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.clicked.connect(self.reject)
        save = QPushButton("保存")
        save.setObjectName("SearchButton")
        save.setFixedSize(74, 32)
        save.setCursor(Qt.PointingHandCursor)
        save.clicked.connect(self._save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)
        self._validate()

    def _choose(self, key: str) -> None:
        if key in AVATAR_BY_KEY:
            self._selected_avatar = key

    def _validate(self) -> None:
        text = self.name_edit.text()
        name = " ".join(text.split())
        self.counter.setText(
            f"{len(name)}/{MAX_NAME_CHARS} 字 · "
            f"{len(name.encode('utf-8'))}/{MAX_NAME_BYTES} 字节"
        )
        ok, _, message = validate_name(text)
        self.error.setText("" if ok else message)
        return ok

    def _save(self) -> None:
        ok, name, message = validate_name(self.name_edit.text())
        if not ok:
            self.error.setText(message)
            self.name_edit.setFocus()
            return
        self.result_profile = Profile(name, self._selected_avatar)
        self.accept()
