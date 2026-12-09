"""主工作区视图：目录、检索、词频、推荐、文档。

每个视图独占主工作区，不再共用固定侧栏和常驻关系图。
"""
from __future__ import annotations

import heapq
import html
import math
import re
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QRectF, QTimer, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPen,
    QPixmap,
    QTextBlockFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

# 从上一级包的 models 模块导入本文件用到的文档和结果类型。
from ..models import (
    DocumentView as DocModel,
    FrequencyReport,
    GraphView,
    RecommendationItem,
    RecommendationView,
    SearchResult,
    TreeItem,
    WordCount,
)
# 从上一级包的 theme 模块导入主题类型。
from ..theme import Theme
# 从当前包的 animated 模块导入页面切换控件。
from .animated import FadeStack
# 从当前包的 graph_view 模块导入绘制关系图的控件。
from .graph_view import GraphViewWidget
# 从当前包的 widgets 模块导入本文件用到的控件和布局工具。
from .widgets import ClickableCard, clear_layout


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def html_with_spans(text: str, spans, theme: Theme) -> str:
    if not spans:
        return esc(text)
    out: list[str] = []
    pos = 0
    for span in sorted(spans, key=lambda s: s.start):
        start, end = max(pos, span.start), min(len(text), span.end)
        if start >= end:
            continue
        out.append(esc(text[pos:start]))
        out.append(
            f'<span style="background-color:{theme.mark_bg};color:{theme.mark_text};">'
            f"{esc(text[start:end])}</span>"
        )
        pos = end
    out.append(esc(text[pos:]))
    return "".join(out)


def doc_html(doc: DocModel, theme: Theme, title_spans=None, body_spans=None) -> str:
    title_html = html_with_spans(doc.title, title_spans or [], theme)
    paragraphs = [(m.start(), m.group()) for m in re.finditer(r"[^\n]+", doc.body)]
    body_html: list[str] = []
    for offset, paragraph in paragraphs:
        local_spans = []
        if body_spans:
            # 从上一级包的 models 模块导入字符区间 Span。
            from ..models import Span

            for span in body_spans:
                if span.start >= offset and span.end <= offset + len(paragraph):
                    local_spans.append(Span(span.start - offset, span.end - offset))
        content = html_with_spans(paragraph, local_spans, theme)
        body_html.append(
            f'<p style="margin:0 0 16px 0;text-align:justify;">{content}</p>'
        )
    return f"""
    <html><body style="font-family:{theme.serif};color:{theme.text};">
      <h1 style="font-family:{theme.serif};font-size:26px;font-weight:600;
                 color:{theme.text};margin:0 0 18px 0;">{title_html}</h1>
      <div style="font-family:{theme.serif};font-size:16px;color:{theme.text};">
        {''.join(body_html)}
      </div>
    </body></html>
    """


class ViewHeader(QFrame):
    """视图标题行：中文标题 + 一条动态副标题，右侧可放操作。"""

    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("ViewHead")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(28, 16, 28, 12)
        lay.setSpacing(16)
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        self.title = QLabel(title)
        self.title.setObjectName("ViewTitle")
        self.sub = QLabel("")
        self.sub.setObjectName("ViewSub")
        self.sub.setWordWrap(True)
        text_col.addWidget(self.title)
        text_col.addWidget(self.sub)
        lay.addLayout(text_col, 1)
        self.right = QWidget()
        self.right_lay = QHBoxLayout(self.right)
        self.right_lay.setContentsMargins(0, 0, 0, 0)
        self.right_lay.setSpacing(8)
        lay.addWidget(self.right, 0, Qt.AlignVCenter)

    def set_sub(self, text: str) -> None:
        self.sub.setText(text)


def _scroll_host(parent: QWidget) -> tuple[QScrollArea, QWidget, QVBoxLayout]:
    scroll = QScrollArea(parent)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    host = QWidget()
    lay = QVBoxLayout(host)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(0)
    scroll.setWidget(host)
    return scroll, host, lay






class FormatBar(QWidget):
    """格式分布的紧凑堆叠条：Markdown / 文本 / Word。"""

    LABELS = {".md": "Markdown", ".txt": "文本", ".docx": "Word"}
    ORDER = (".md", ".txt", ".docx")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._counts: dict[str, int] = {}
        self._theme: Optional[Theme] = None
        self._progress = 1.0
        self._pending = False
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.setMinimumHeight(48)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_counts(self, counts: dict[str, int]) -> None:
        self._counts = dict(counts)
        self._progress = 0.0
        self._pending = True
        self._timer.stop()
        if self.isVisible():
            self.animate()
        else:
            self.update()

    def animate(self) -> None:
        self._progress = 0.0
        self._pending = False
        self._timer.start()
        self.update()

    def _tick(self) -> None:
        self._progress = min(1.0, self._progress + 0.07)
        if self._progress >= 1.0:
            self._timer.stop()
        self.update()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._pending:
            self.animate()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        theme = self._theme
        if theme is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        total = sum(self._counts.values())
        if total <= 0:
            p.setPen(QColor(theme.muted))
            p.setFont(QFont(theme.sans, 10))
            p.drawText(self.rect(), Qt.AlignCenter, "暂无文档")
            p.end()
            return
        width = self.width()
        bar_height = 8.0
        colors = {
            ".md": QColor(theme.accent),
            ".txt": QColor(theme.signal),
            ".docx": QColor(theme.text_dim),
        }
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.line))
        p.drawRoundedRect(QRectF(0, 2, width, bar_height), 4, 4)
        x = 0.0
        for suffix in self.ORDER:
            count = self._counts.get(suffix, 0)
            if count <= 0:
                continue
            segment = width * count / total * self._progress
            p.setBrush(colors[suffix])
            p.drawRect(QRectF(x, 2, segment, bar_height))
            x += segment
        legend = []
        for suffix in self.ORDER:
            count = self._counts.get(suffix, 0)
            if count:
                legend.append(f"{self.LABELS[suffix]} {count}")
        p.setFont(QFont(theme.mono, 9))
        p.setPen(QColor(theme.muted))
        p.drawText(
            QRectF(0, 14, width, 16),
            Qt.AlignLeft | Qt.AlignVCenter,
            " · ".join(legend) if legend else "暂无文档",
        )
        p.end()


class DirectoryTree(QWidget):
    """文件夹与文档合在同一棵树里；单击文档预览，双击打开。"""

    folder_selected = Signal(str)
    folder_toggled = Signal(str)
    doc_selected = Signal(int)
    doc_activated = Signal(int)

    def __init__(self, controller, parent=None) -> None:
        super().__init__(parent)
        self.c = controller
        self._active_doc_id = controller.doc_id
        self._doc_cards: dict[int, ClickableCard] = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.scroll, self.host, self.tree_lay = _scroll_host(self)
        lay.addWidget(self.scroll)

    def set_active_doc(self, doc_id: int | None) -> None:
        self._active_doc_id = doc_id
        for item_id, card in self._doc_cards.items():
            card.set_active(item_id == doc_id)

    def rebuild(self) -> None:
        clear_layout(self.tree_lay)
        self._doc_cards = {}

        root = ClickableCard("TreeRow")
        root.setProperty("kind", "folder")
        root.set_active(self.c.folder == "")
        row = QHBoxLayout(root)
        row.setContentsMargins(6, 0, 6, 0)
        row.setSpacing(5)
        name = QLabel("全部文档")
        name.setObjectName("TreeName")
        count = QLabel(str(len(self.c.all_docs)))
        count.setObjectName("TreeCount")
        name.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        count.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        row.addWidget(name, 1)
        row.addWidget(count)
        root.setFixedHeight(26)
        root.clicked.connect(lambda: self.folder_selected.emit(""))
        self.tree_lay.addWidget(root)

        def walk(node: TreeItem, depth: int) -> None:
            for child in node.children:
                if child.kind == "folder":
                    expanded = child.relative_path in self.c.expanded
                    card = ClickableCard("TreeRow")
                    card.setProperty("kind", "folder")
                    card.set_active(child.relative_path == self.c.folder)
                    lay = QHBoxLayout(card)
                    lay.setContentsMargins(6 + depth * 12, 0, 6, 0)
                    lay.setSpacing(5)
                    caret = QToolButton()
                    caret.setObjectName("Caret")
                    caret.setText("▾" if expanded else "▸")
                    caret.setFixedWidth(13)
                    caret.setCursor(Qt.PointingHandCursor)
                    caret.clicked.connect(
                        lambda checked=False, p=child.relative_path: self.folder_toggled.emit(p)
                    )
                    name = QLabel(child.name)
                    name.setObjectName("TreeName")
                    name.setToolTip(child.relative_path)
                    count = QLabel(str(self.c._folder_count(child)))
                    count.setObjectName("TreeCount")
                    name.setAttribute(Qt.WA_TransparentForMouseEvents, True)
                    count.setAttribute(Qt.WA_TransparentForMouseEvents, True)
                    lay.addWidget(caret)
                    lay.addWidget(name, 1)
                    lay.addWidget(count)
                    card.setFixedHeight(26)
                    card.clicked.connect(
                        lambda p=child.relative_path: self.folder_selected.emit(p)
                    )
                    self.tree_lay.addWidget(card)
                    if expanded:
                        walk(child, depth + 1)
                else:
                    card = ClickableCard("TreeRow")
                    card.setProperty("kind", "doc")
                    card.set_active(child.doc_id == self._active_doc_id)
                    lay = QHBoxLayout(card)
                    lay.setContentsMargins(6 + depth * 12 + 13, 0, 6, 0)
                    lay.setSpacing(5)
                    dot = QLabel("•")
                    dot.setObjectName("Dot")
                    dot.setFixedWidth(7)
                    name = QLabel(child.name)
                    name.setObjectName("TreeName")
                    name.setToolTip(child.relative_path)
                    lay.addWidget(dot)
                    lay.addWidget(name, 1)
                    card.setFixedHeight(26)
                    card.clicked.connect(
                        lambda d=child.doc_id: self.doc_selected.emit(d)
                    )
                    card.double_clicked.connect(
                        lambda d=child.doc_id: self.doc_activated.emit(d)
                    )
                    dot.setAttribute(Qt.WA_TransparentForMouseEvents, True)
                    name.setAttribute(Qt.WA_TransparentForMouseEvents, True)
                    self._doc_cards[child.doc_id] = card
                    self.tree_lay.addWidget(card)

        walk(self.c.tree_root, 0)
        self.tree_lay.addStretch(1)


class DirectoryView(QWidget):
    """左侧目录树 + 右侧概览：预览、继续上次、上次访问、阅读足迹、格式分布。"""

    def __init__(self, controller) -> None:
        super().__init__()
        self.c = controller
        self._theme: Theme = controller.theme
        self._preview_doc_id = None
        self._preview_is_continue = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.header = ViewHeader("目录")
        self.header.set_sub("按文件夹浏览")
        root.addWidget(self.header)

        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(28, 16, 28, 22)
        body_lay.setSpacing(20)
        root.addWidget(body, 1)

        left = QWidget()
        left.setFixedWidth(380)
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(8)
        tree_title = QLabel("文件夹")
        tree_title.setObjectName("SectionTitle")
        left_lay.addWidget(tree_title)
        self.tree = DirectoryTree(self.c)
        left_lay.addWidget(self.tree, 1)
        body_lay.addWidget(left)

        dashboard = QWidget()
        dash_lay = QVBoxLayout(dashboard)
        dash_lay.setContentsMargins(0, 0, 0, 0)
        dash_lay.setSpacing(10)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)
        head_title = QLabel("概览")
        head_title.setObjectName("SectionTitle")
        head.addWidget(head_title)
        head.addStretch(1)
        dash_lay.addLayout(head)

        cards = QHBoxLayout()
        cards.setContentsMargins(0, 0, 0, 0)
        cards.setSpacing(14)

        self.preview_card = QFrame()
        self.preview_card.setObjectName("AlgoCard")
        preview_lay = QVBoxLayout(self.preview_card)
        preview_lay.setContentsMargins(18, 16, 18, 16)
        preview_lay.setSpacing(10)
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        self.preview_mode = QLabel("")
        self.preview_mode.setObjectName("Kicker")
        mode_row.addWidget(self.preview_mode)
        mode_row.addStretch(1)
        preview_lay.addLayout(mode_row)
        self.preview_title = QLabel("")
        self.preview_title.setObjectName("PreviewTitle")
        self.preview_title.setWordWrap(True)
        self.preview_path = QLabel("")
        self.preview_path.setObjectName("PreviewPath")
        self.preview_path.setWordWrap(True)
        self.preview_path.setTextFormat(Qt.RichText)
        self.preview_meta = QLabel("")
        self.preview_meta.setObjectName("PreviewMeta")
        self.preview_meta.setWordWrap(True)
        self.preview_meta.setTextFormat(Qt.RichText)
        self.preview_excerpt = QTextBrowser()
        self.preview_excerpt.setObjectName("PreviewText")
        self.preview_excerpt.setFrameShape(QFrame.NoFrame)
        self.preview_excerpt.setOpenExternalLinks(False)
        self.preview_excerpt.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.preview_excerpt.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.preview_excerpt.document().setDocumentMargin(0)
        self.preview_excerpt.setStyleSheet(
            "QTextBrowser#PreviewText { background: transparent; border: none; padding: 0; }"
        )
        self.preview_excerpt.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        preview_font = QFont(self._theme.serif)
        preview_font.setPixelSize(15)
        self.preview_excerpt.setFont(preview_font)
        self.preview_excerpt.document().setDefaultFont(preview_font)
        preview_lay.addWidget(self.preview_title)
        preview_lay.addWidget(self.preview_path)
        preview_lay.addWidget(self.preview_meta)

        stats_row = QHBoxLayout()
        stats_row.setContentsMargins(0, 1, 0, 1)
        stats_row.setSpacing(8)
        self.preview_words = self._dash_stat(stats_row, "字数")
        self.preview_paras = self._dash_stat(stats_row, "段落")
        self.preview_format = self._dash_stat(stats_row, "格式")
        stats_row.addStretch(1)
        preview_lay.addLayout(stats_row)

        preview_lay.addWidget(self.preview_excerpt, 1)
        actions = QHBoxLayout()
        actions.setContentsMargins(0, 2, 0, 0)
        actions.setSpacing(10)
        self.open_btn = QPushButton("打开阅读")
        self.open_btn.setObjectName("BigPrimary")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.setFixedHeight(38)
        self.open_btn.setMinimumWidth(128)
        self.start_btn = QPushButton("设为推荐起点")
        self.start_btn.setObjectName("BigGhost")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setFixedHeight(38)
        self.start_btn.setMinimumWidth(118)
        actions.addStretch(1)
        actions.addWidget(self.open_btn)
        actions.addWidget(self.start_btn)
        actions.addStretch(1)
        preview_lay.addLayout(actions)

        rail = QWidget()
        rail_lay = QVBoxLayout(rail)
        rail_lay.setContentsMargins(0, 0, 0, 0)
        rail_lay.setSpacing(10)

        self.last_card = QFrame()
        self.last_card.setObjectName("AlgoCard")
        last_lay = QVBoxLayout(self.last_card)
        last_lay.setContentsMargins(14, 12, 14, 12)
        last_lay.setSpacing(2)
        last_head = QHBoxLayout()
        last_head.setContentsMargins(0, 0, 0, 0)
        last_head.setSpacing(6)
        last_title = QLabel("上次访问")
        last_title.setObjectName("AlgoTitle")
        self.clear_usage_btn = QPushButton("清除记录")
        self.clear_usage_btn.setObjectName("LinkButton")
        self.clear_usage_btn.setCursor(Qt.PointingHandCursor)
        self.clear_usage_btn.hide()
        last_head.addWidget(last_title)
        last_head.addStretch(1)
        last_head.addWidget(self.clear_usage_btn)
        last_lay.addLayout(last_head)
        self.freq_lay = QVBoxLayout()
        self.freq_lay.setContentsMargins(0, 0, 0, 0)
        self.freq_lay.setSpacing(0)
        last_lay.addLayout(self.freq_lay, 1)
        self.last_hint = QLabel("按最近访问排序 · 仅保存在本机")
        self.last_hint.setObjectName("BlockMeta")
        last_lay.addWidget(self.last_hint)
        rail_lay.addWidget(self.last_card, 3)

        self.stats_card = QFrame()
        self.stats_card.setObjectName("AlgoCard")
        stats_lay = QVBoxLayout(self.stats_card)
        stats_lay.setContentsMargins(14, 12, 14, 12)
        stats_lay.setSpacing(6)
        stats_title = QLabel("阅读足迹")
        stats_title.setObjectName("AlgoTitle")
        stats_lay.addWidget(stats_title)
        stats_numbers = QHBoxLayout()
        stats_numbers.setContentsMargins(0, 0, 0, 0)
        stats_numbers.setSpacing(20)
        total_col = QVBoxLayout()
        total_col.setContentsMargins(0, 0, 0, 0)
        total_col.setSpacing(0)
        self.stats_total = QLabel("0")
        self.stats_total.setObjectName("StatNumber")
        total_label = QLabel("累计打开")
        total_label.setObjectName("StatLabel")
        total_col.addWidget(self.stats_total)
        total_col.addWidget(total_label)
        docs_col = QVBoxLayout()
        docs_col.setContentsMargins(0, 0, 0, 0)
        docs_col.setSpacing(0)
        self.stats_docs = QLabel("0")
        self.stats_docs.setObjectName("StatNumberAlt")
        docs_label = QLabel("已读文档")
        docs_label.setObjectName("StatLabel")
        docs_col.addWidget(self.stats_docs)
        docs_col.addWidget(docs_label)
        stats_numbers.addLayout(total_col)
        stats_numbers.addLayout(docs_col)
        stats_numbers.addStretch(1)
        stats_lay.addLayout(stats_numbers)
        self.stats_last = QLabel("还没有阅读记录")
        self.stats_last.setObjectName("BlockMeta")
        self.stats_last.setWordWrap(True)
        stats_lay.addWidget(self.stats_last)
        stats_lay.addStretch(1)
        rail_lay.addWidget(self.stats_card, 2)

        self.format_card = QFrame()
        self.format_card.setObjectName("AlgoCard")
        format_lay = QVBoxLayout(self.format_card)
        format_lay.setContentsMargins(14, 12, 14, 12)
        format_lay.setSpacing(4)
        format_head = QHBoxLayout()
        format_head.setContentsMargins(0, 0, 0, 0)
        format_head.setSpacing(6)
        format_title = QLabel("格式分布")
        format_title.setObjectName("AlgoTitle")
        self.format_meta = QLabel("")
        self.format_meta.setObjectName("BlockMeta")
        format_head.addWidget(format_title)
        format_head.addStretch(1)
        format_head.addWidget(self.format_meta)
        format_lay.addLayout(format_head)
        self.format_bar = FormatBar()
        format_lay.addWidget(self.format_bar)
        format_lay.addStretch(1)
        rail_lay.addWidget(self.format_card, 2)

        cards.addWidget(self.preview_card, 2)
        cards.addWidget(rail, 1)
        dash_lay.addLayout(cards, 1)

        self.context_label = QLabel("")
        self.context_label.setObjectName("MonoMuted")
        self.context_label.setWordWrap(True)
        dash_lay.addWidget(self.context_label)
        body_lay.addWidget(dashboard, 1)

        self.tree.folder_selected.connect(self._on_folder_selected)
        self.tree.folder_toggled.connect(self.c.toggle_folder)
        self.tree.doc_selected.connect(self._preview_doc)
        self.tree.doc_activated.connect(self.c.open_doc)
        self.open_btn.clicked.connect(self._open_preview)
        self.start_btn.clicked.connect(self._start_preview)
        self.clear_usage_btn.clicked.connect(self._clear_usage)

    # ---------- 数据 ----------
    def refresh(self) -> None:
        existing = set(self.c.paths.values())
        preview_id = self._preview_doc_id
        if self._preview_is_continue or preview_id not in self.c.docs_by_id:
            last_path = self.c.usage.last_opened(existing)
            preview_id = next(
                (doc.doc_id for doc in self.c.all_docs if doc.relative_path == last_path),
                None,
            )
            self._preview_is_continue = preview_id is not None
        else:
            self._preview_is_continue = False
        self._preview_doc_id = preview_id
        self.tree.set_active_doc(preview_id)
        self.tree.rebuild()
        self._render_preview()
        self._refresh_last_access(existing)
        self._refresh_stats(existing)
        self._refresh_formats()
        self._update_context()

    def refresh_tree(self) -> None:
        self.tree.set_active_doc(self._preview_doc_id)
        self.tree.rebuild()

    def follow_last_opened(self) -> None:
        self._preview_doc_id = None
        self._preview_is_continue = True
        self.refresh()

    def _on_folder_selected(self, path: str) -> None:
        self.c.set_current_folder(path)
        self._refresh_formats()
        self._update_context()

    def _preview_doc(self, doc_id: int) -> None:
        if doc_id not in self.c.docs_by_id:
            return
        self._preview_doc_id = doc_id
        self._preview_is_continue = False
        self.tree.set_active_doc(doc_id)
        self._render_preview()

    def _open_preview(self) -> None:
        if self._preview_doc_id is not None:
            self.c.open_doc(self._preview_doc_id)

    def _start_preview(self) -> None:
        if self._preview_doc_id is not None:
            self.c.set_start_for_doc(self._preview_doc_id)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _dash_stat(row: QHBoxLayout, label: str) -> QLabel:
        cell = QFrame()
        cell.setObjectName("DashCell")
        cell_lay = QVBoxLayout(cell)
        cell_lay.setContentsMargins(10, 5, 10, 6)
        cell_lay.setSpacing(0)
        value = QLabel("—")
        value.setObjectName("DashValue")
        key = QLabel(label)
        key.setObjectName("DashLabel")
        cell_lay.addWidget(value)
        cell_lay.addWidget(key)
        row.addWidget(cell, 1)
        return value

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _mark(text: str) -> str:
        return (
            '<span style="background-color:#FFF4A3;color:#161616;'
            f'padding:1px 3px;">{esc(text)}</span>'
        )

    def _render_preview(self) -> None:
        doc = self.c.docs_by_id.get(self._preview_doc_id)
        if doc is None:
            self.preview_mode.setText("")
            self.preview_title.setText("从左侧目录选一篇文档")
            self.preview_path.setText("")
            self.preview_meta.setText("")
            for value in (self.preview_words, self.preview_paras, self.preview_format):
                value.setText("—")
            self._set_preview_body(
                "单击文档预览；双击文档或点击“打开阅读”进入正文。"
            )
            self.open_btn.hide()
            self.start_btn.hide()
            return
        self.open_btn.show()
        self.start_btn.show()
        self.preview_mode.setText("继续上次" if self._preview_is_continue else "预览")
        self.preview_title.setText(doc.title)
        self.preview_path.setText(self._mark(doc.relative_path))
        folder = doc.relative_path.rsplit("/", 1)[0] if "/" in doc.relative_path else "根目录"
        count, last = self.c.usage.stats(doc.relative_path)
        if count:
            usage_text = f"打开过 {count} 次"
            if last:
                usage_text += f" · 最近 {self._format_relative(last)}"
        else:
            usage_text = "尚未打开"
        self.preview_meta.setText(self._mark(f"所属目录 {folder} · {usage_text}"))
        visible_chars = len(re.sub(r"\s+", "", doc.body or ""))
        paragraphs = len(
            [part for part in re.split(r"\n\s*\n", doc.body or "") if part.strip()]
        )
        suffix = Path(doc.relative_path).suffix.lstrip(".").upper() or "TXT"
        self.preview_words.setText(f"{visible_chars:,}")
        self.preview_paras.setText(str(paragraphs))
        self.preview_format.setText(suffix)
        text = re.sub(r"\s+", " ", doc.body).strip()
        if len(text) > 240:
            text = text[:240] + "…"
        self._set_preview_body(text or "这篇文档没有正文。")

    def _set_preview_body(self, text: str) -> None:
        body = esc(text).replace(chr(10), "<br>")
        self.preview_excerpt.setHtml(
            f'<div style="font-family:{self._theme.serif};font-size:15px;'
            f'color:{self._theme.text_dim};text-align:justify;">{body}</div>'
        )
        cursor = QTextCursor(self.preview_excerpt.document())
        cursor.select(QTextCursor.Document)
        fmt = QTextBlockFormat()
        fmt.setLineHeight(188.0, QTextBlockFormat.ProportionalHeight.value)
        fmt.setAlignment(Qt.AlignJustify)
        cursor.mergeBlockFormat(fmt)
        cursor.clearSelection()
        cursor.setPosition(0)

    def _refresh_last_access(self, existing_paths) -> None:
        clear_layout(self.freq_lay)
        recent = self.c.usage.recent(4, existing_paths)
        self.clear_usage_btn.setVisible(bool(recent))
        if not recent:
            empty = QLabel("还没有打开记录")
            empty.setObjectName("Note")
            hint = QLabel("打开几篇文档后，这里会按最近访问排序。")
            hint.setObjectName("Note")
            hint.setWordWrap(True)
            self.freq_lay.addWidget(empty)
            self.freq_lay.addWidget(hint)
            self.freq_lay.addStretch(1)
            return
        docs_by_path = {doc.relative_path: doc for doc in self.c.all_docs}
        for rank, (path, count, last) in enumerate(recent, start=1):
            doc = docs_by_path.get(path)
            if doc is None:
                continue
            card = ClickableCard("DocRow")
            card.setToolTip(path)
            lay = QHBoxLayout(card)
            lay.setContentsMargins(0, 6, 0, 6)
            lay.setSpacing(8)
            rank_label = QLabel(f"{rank:02d}")
            rank_label.setObjectName("MonoFaint")
            rank_label.setFixedWidth(20)
            body = QVBoxLayout()
            body.setContentsMargins(0, 0, 0, 0)
            body.setSpacing(1)
            title = QLabel(doc.title)
            title.setObjectName("RowTitle")
            title.setWordWrap(False)
            title.setToolTip(path)
            meta = QLabel(f"{self._format_relative(last)} · 打开 {count} 次")
            meta.setObjectName("MonoFaint")
            meta.setWordWrap(False)
            body.addWidget(title)
            body.addWidget(meta)
            open_btn = QPushButton("打开")
            open_btn.setObjectName("LinkButton")
            open_btn.setCursor(Qt.PointingHandCursor)
            open_btn.clicked.connect(lambda d=doc.doc_id: self.c.open_doc(d))
            lay.addWidget(rank_label)
            lay.addLayout(body, 1)
            lay.addWidget(open_btn, 0, Qt.AlignTop)
            card.clicked.connect(lambda d=doc.doc_id: self._preview_doc(d))
            card.make_children_transparent()
            open_btn.setAttribute(Qt.WA_TransparentForMouseEvents, False)
            self.freq_lay.addWidget(card)
        self.freq_lay.addStretch(1)

    def _refresh_stats(self, existing_paths) -> None:
        total, opened, latest = self.c.usage.summary(existing_paths)
        self.stats_total.setText(str(total))
        self.stats_docs.setText(str(opened))
        if latest:
            self.stats_last.setText(f"最近 · {self._format_relative(latest)}")
        else:
            self.stats_last.setText("打开文档后开始记录")

    def _refresh_formats(self) -> None:
        docs = self.c.service.list_folder(self.c.folder)
        counts: dict[str, int] = {}
        for doc in docs:
            suffix = Path(doc.relative_path).suffix.lower()
            counts[suffix] = counts.get(suffix, 0) + 1
        self.format_bar.set_counts(counts)
        if self.c.folder:
            self.format_meta.setText(f"当前目录 · {len(docs)} 篇")
        else:
            self.format_meta.setText(f"全部文档 · {len(docs)} 篇")

    def _update_context(self) -> None:
        if self.c.folder:
            docs = self.c.service.list_folder(self.c.folder)
            subdirs = self._subdir_count(self.c.folder)
            self.context_label.setText(
                f"本目录：{self.c.folder} · {len(docs)} 篇 · {subdirs} 个子目录"
            )
        else:
            roots = sum(
                1 for child in self.c.tree_root.children if child.kind == "folder"
            )
            self.context_label.setText(
                f"全部文档 · {len(self.c.all_docs)} 篇 · {roots} 个目录"
            )

    def _subdir_count(self, path: str) -> int:
        node = self.c.tree_root
        if path:
            for part in path.split("/"):
                node = next(
                    (
                        child
                        for child in node.children
                        if child.kind == "folder" and child.name == part
                    ),
                    None,
                )
                if node is None:
                    return 0
        return sum(1 for child in node.children if child.kind == "folder")

    def _clear_usage(self) -> None:
        # 直接清除，不弹系统确认框：不同 Windows/Qt 环境下模态框行为不一致，
        # 这也是“别人电脑上点清除记录报错”的来源。
        if not self.c.usage.top(1):
            return
        self.c.usage.clear()
        self._preview_doc_id = None
        self._preview_is_continue = False
        self.refresh()
        toast = getattr(self.c, "toast", None)
        if toast is not None:
            toast.show_message("已清除打开记录")

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _format_relative(last: str | None) -> str:
        if not last:
            return ""
        try:
            from datetime import datetime

            moment = datetime.fromisoformat(last)
            seconds = max(0, int((datetime.now() - moment).total_seconds()))
        except ValueError:
            return last
        if seconds < 60:
            return "刚刚"
        if seconds < 3600:
            return f"{seconds // 60} 分钟前"
        if seconds < 86400:
            return f"{seconds // 3600} 小时前"
        if seconds < 172800:
            return "昨天"
        if seconds < 7 * 86400:
            return f"{seconds // 86400} 天前"
        return moment.strftime("%m-%d")

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.format_bar.set_theme(theme)
        preview_font = QFont(theme.serif)
        preview_font.setPixelSize(15)
        self.preview_excerpt.setFont(preview_font)
        self.preview_excerpt.document().setDefaultFont(preview_font)


class SearchView(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.c = controller
        self._theme: Theme = controller.theme
        self._results: list[SearchResult] = []
        self._query = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        head = QFrame()
        head.setObjectName("ViewHead")
        h = QHBoxLayout(head)
        h.setContentsMargins(28, 16, 28, 12)
        h.setSpacing(12)
        self.back_btn = QPushButton("← 返回")
        self.back_btn.setObjectName("LinkButton")
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(self.c.close_search)
        title = QLabel("检索")
        title.setObjectName("ViewTitle")
        h.addWidget(self.back_btn)
        h.addWidget(title)
        h.addStretch(1)
        self.count = QLabel("")
        self.count.setObjectName("MonoMuted")
        h.addWidget(self.count)
        root.addWidget(head)

        top = QWidget()
        top_lay = QVBoxLayout(top)
        top_lay.setContentsMargins(28, 10, 28, 8)
        top_lay.setSpacing(6)

        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.setSpacing(4)
        self.mode_buttons: dict[str, QPushButton] = {}
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        for key, text in (("word", "按词检索"), ("phrase", "短语精确查找")):
            button = QPushButton(text)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=key: self.c.set_search_mode(value)
            )
            self.mode_group.addButton(button)
            self.mode_buttons[key] = button
            mode_row.addWidget(button)
        mode_row.addStretch(1)
        top_lay.addLayout(mode_row)

        query_row = QHBoxLayout()
        query_row.setContentsMargins(0, 0, 0, 0)
        query_row.setSpacing(8)
        self.query_label = QLabel("")
        self.query_label.setObjectName("ViewSub")
        self.mode_label = QLabel("")
        self.mode_label.setObjectName("Kicker")
        query_row.addWidget(self.query_label)
        query_row.addWidget(self.mode_label)
        query_row.addStretch(1)
        top_lay.addLayout(query_row)

        self.terms_lay = QHBoxLayout()
        self.terms_lay.setContentsMargins(0, 0, 0, 0)
        self.terms_lay.setSpacing(6)
        top_lay.addLayout(self.terms_lay)
        root.addWidget(top)

        self.scroll, self.host, self.results_lay = _scroll_host(self)
        body_wrap = QWidget()
        body_lay = QVBoxLayout(body_wrap)
        body_lay.setContentsMargins(28, 0, 28, 24)
        body_lay.setSpacing(0)
        body_lay.addWidget(self.scroll)
        root.addWidget(body_wrap, 1)

    def show_results(self, query: str, results: list[SearchResult]) -> None:
        self._query = query
        self._results = results
        mode = getattr(self.c, "search_mode", "word")
        for key, button in self.mode_buttons.items():
            button.setChecked(key == mode)
        self.mode_label.setText("短语精确匹配" if mode == "phrase" else "按词检索")
        self.count.setText(f"{len(results)} 条结果")
        if query:
            self.query_label.setText(f"「{query}」")
        else:
            self.query_label.setText(
                "在顶部输入完整短语后回车"
                if mode == "phrase"
                else "在顶部输入关键词后回车"
            )
        clear_layout(self.terms_lay)
        if mode != "phrase":
            tag = QLabel("倒排命中")
            tag.setObjectName("Kicker")
            self.terms_lay.addWidget(tag)
        if mode == "phrase":
            if query and results:
                total_hits = sum(result.match_count for result in results)
                chip = QLabel(f"{query} · {len(results)} 篇 / {total_hits} 处")
                chip.setObjectName("Chips")
                self.terms_lay.addWidget(chip)
        else:
            counts: dict[str, int] = {}
            docs: dict[str, int] = {}
            for result in results:
                seen: set[str] = set()
                for hit in result.hits:
                    counts[hit.word] = counts.get(hit.word, 0) + 1
                    seen.add(hit.word)
                for word in seen:
                    docs[word] = docs.get(word, 0) + 1
            for term in dict.fromkeys(query.split()):
                chip = QLabel(
                    f"{term} · {docs.get(term, 0)} 篇 / {counts.get(term, 0)} 处"
                )
                chip.setObjectName("Chips")
                self.terms_lay.addWidget(chip)
        self.terms_lay.addStretch(1)

        clear_layout(self.results_lay)
        if not results:
            if not query:
                self.results_lay.addStretch(1)
                return
            self.results_lay.addSpacing(24)
            if mode == "phrase":
                empty = QLabel("没有找到这个短语")
                empty.setObjectName("EmptyTitle")
                self.results_lay.addWidget(empty)
                hint = QLabel("换一个短语再试，或改用按词检索。")
                hint.setObjectName("Note")
                self.results_lay.addWidget(hint)
                switch = QPushButton("改用按词检索")
                switch.setObjectName("LinkButton")
                switch.setCursor(Qt.PointingHandCursor)
                switch.clicked.connect(lambda: self.c.set_search_mode("word"))
                self.results_lay.addWidget(switch)
            else:
                empty = QLabel("没有找到同时包含这些词的文档")
                empty.setObjectName("EmptyTitle")
                self.results_lay.addWidget(empty)
                hint = QLabel("减少关键词，或换一个词再试。")
                hint.setObjectName("Note")
                self.results_lay.addWidget(hint)
            self.results_lay.addStretch(1)
            return

        for result in results:
            card = ClickableCard("ResultCard")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(10, 12, 10, 12)
            lay.setSpacing(5)
            top_row = QHBoxLayout()
            top_row.setContentsMargins(0, 0, 0, 0)
            top_row.setSpacing(8)
            title = QLabel(self._title_html(result))
            title.setObjectName("RowTitle")
            title.setTextFormat(Qt.RichText)
            title.setWordWrap(True)
            badge = QLabel(f"{result.match_count} 处")
            badge.setObjectName("HitBadge")
            top_row.addWidget(title, 1)
            top_row.addWidget(badge, 0, Qt.AlignTop)
            path = QLabel(result.relative_path)
            path.setObjectName("RowPath")
            snippet = QLabel(self._snippet_html(result))
            snippet.setObjectName("Snippet")
            snippet.setTextFormat(Qt.RichText)
            snippet.setWordWrap(True)
            positions = QLabel(self._hit_positions(result))
            positions.setObjectName("AlgoLine")
            positions.setWordWrap(True)
            lay.addLayout(top_row)
            lay.addWidget(path)
            lay.addWidget(snippet)
            lay.addWidget(positions)
            terms = list(dict.fromkeys(hit.word for hit in result.hits))
            card.clicked.connect(
                lambda d=result.doc_id, t=terms: self.c.open_doc(
                    d, highlight_terms=t, selected=d
                )
            )
            card.make_children_transparent()
            self.results_lay.addWidget(card)
        self.results_lay.addStretch(1)

    def _title_html(self, result: SearchResult) -> str:
        spans = [hit.span for hit in result.hits if hit.field == "title"]
        return html_with_spans(result.title, spans, self._theme)

    def _snippet_html(self, result: SearchResult) -> str:
        return html_with_spans(result.snippet, result.snippet_spans, self._theme)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _hit_positions(result: SearchResult) -> str:
        by_field: dict[str, list[int]] = {}
        for hit in result.hits:
            by_field.setdefault(hit.field, []).append(hit.span.start)
        parts: list[str] = []
        for field, label in (("title", "标题"), ("body", "正文")):
            starts = by_field.get(field, [])
            if not starts:
                continue
            shown = "、".join(str(value + 1) for value in starts[:4])
            if len(starts) > 4:
                shown += "…"
            parts.append(f"{label} {len(starts)} 处（第 {shown} 字）")
        return "命中位置：" + " · ".join(parts) if parts else ""

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        if self._results:
            self.show_results(self._query, self._results)


class HeapView(QWidget):
    """Top-K 最小堆：先浮现，再按层序遍历一次。"""

    REVEAL_MS = 1100
    VISIT_MS = 110
    EDGE_MS = 500

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: list[WordCount] = []
        self._theme: Optional[Theme] = None
        self._elapsed = self._total_ms()
        self._pending = False
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def _total_ms(self) -> int:
        return self.REVEAL_MS + max(0, len(self._items)) * self.VISIT_MS

    def set_items(self, items: list[WordCount]) -> None:
        self._items = list(items)
        self._timer.stop()
        self._elapsed = self._total_ms()
        self._pending = True
        self.updateGeometry()
        self.update()

    def animate(self) -> None:
        if not self._items:
            return
        self._elapsed = 0
        self._pending = False
        self._timer.start()
        self.update()

    def maybe_animate(self) -> None:
        if self._pending and self.isVisible():
            self.animate()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.maybe_animate()

    def _tick(self) -> None:
        total = self._total_ms()
        self._elapsed += 16
        if self._elapsed >= total:
            self._elapsed = total
            self._timer.stop()
        self.update()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        theme = self._theme
        if theme is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._items:
            p.setPen(QColor(theme.muted))
            p.setFont(QFont(theme.sans, 10))
            p.drawText(self.rect(), Qt.AlignCenter, "暂无词频数据")
            p.end()
            return

        heap = [(item.count, item.word) for item in self._items]
        heapq.heapify(heap)
        count = len(heap)
        positions: dict[int, tuple[float, int]] = {}

        def place(index: int, depth: int, left: float, right: float) -> None:
            if index >= count:
                return
            mid = (left + right) / 2
            positions[index] = (mid, depth)
            place(index * 2 + 1, depth + 1, left, mid)
            place(index * 2 + 2, depth + 1, mid, right)

        place(0, 0, 8.0, self.width() - 8.0)
        max_depth = max(depth for _, depth in positions.values())
        box_h = 46.0
        gap = max(58.0, min(88.0, (self.height() - box_h - 36) / max(1, max_depth)))
        content_h = max_depth * gap + box_h
        top = max(18.0, (self.height() - content_h) / 2.0)
        levels: dict[int, list[float]] = {}
        for x, depth in positions.values():
            levels.setdefault(depth, []).append(x)
        min_gap = min(
            (
                right - left
                for xs in levels.values()
                for left, right in zip(sorted(xs), sorted(xs)[1:])
            ),
            default=90.0,
        )
        box_w = max(58.0, min(96.0, min_gap - 14.0))

        points = {
            index: (x, top + depth * gap) for index, (x, depth) in positions.items()
        }
        active = -1
        if self.REVEAL_MS <= self._elapsed < self._total_ms():
            active = int((self._elapsed - self.REVEAL_MS) / self.VISIT_MS)
            if active >= count:
                active = -1

        def reveal_for(index: int) -> float:
            if self._elapsed >= self.REVEAL_MS:
                return 1.0
            local = (self._elapsed - index * 55) / self.EDGE_MS
            if local <= 0:
                return 0.0
            return 1.0 - (1.0 - min(1.0, local)) ** 4

        p.setPen(QPen(QColor(theme.line), 1.4))
        for index in range(count):
            for child in (index * 2 + 1, index * 2 + 2):
                if child < count:
                    p.setOpacity(reveal_for(child))
                    p.drawLine(
                        int(points[index][0]),
                        int(points[index][1] + box_h),
                        int(points[child][0]),
                        int(points[child][1]),
                    )
        p.setOpacity(1.0)

        word_font = QFont(theme.mono)
        word_font.setPixelSize(14 if box_w >= 72 else 13)
        word_font.setBold(True)
        count_font = QFont(theme.mono)
        count_font.setPixelSize(9)
        for index, (c, word) in enumerate(heap):
            local = reveal_for(index)
            if local <= 0:
                continue
            p.save()
            p.setOpacity(local * (0.62 if active >= 0 and index != active else 1.0))
            x, y = points[index]
            box = QRectF(x - box_w / 2, y, box_w, box_h)
            root = index == 0
            p.setBrush(QColor(theme.signal if root else theme.panel_alt))
            p.setPen(QPen(QColor(theme.accent if root else theme.line), 1.6 if root else 1.2))
            p.drawRoundedRect(box, theme.radius + 2, theme.radius + 2)
            if index == active:
                # 遍历到的节点加一圈酸黄外框；其余节点轻微变暗。
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(theme.signal), 3.2))
                p.drawRoundedRect(
                    box.adjusted(-2, -2, 2, 2),
                    theme.radius + 4,
                    theme.radius + 4,
                )
            if not root:
                p.fillRect(
                    QRectF(box.left() + 1, box.top() + 4, 3, box_h - 8),
                    QColor(theme.signal),
                )
            p.setFont(word_font)
            label = QFontMetrics(word_font).elidedText(
                word, Qt.ElideRight, int(box_w - 8)
            )
            p.setPen(QColor("#161616" if root else theme.text))
            p.drawText(
                QRectF(box.left() + 3, box.top() + 1, box_w - 6, box_h - 13),
                Qt.AlignCenter,
                label,
            )
            p.setFont(count_font)
            p.setPen(QColor("#161616" if root else theme.muted))
            p.drawText(
                int(box.left() + 3),
                int(box.top() + box_h - 13),
                int(box_w - 6),
                11,
                Qt.AlignRight | Qt.AlignVCenter,
                str(c),
            )
            p.restore()
        p.end()




class HashGrid(QWidget):
    """词云：前 20 个词按名次套用预设字号，进入页面时交错浮现。"""

    MAX_WORDS = 20
    WORD_SIZES = (
        36, 33, 30, 28, 26, 24, 22, 21, 20, 19,
        18, 17, 16, 15, 14, 13, 12, 11, 10, 9,
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: list[WordCount] = []
        self._theme: Optional[Theme] = None
        self._elapsed = 980
        self._pending = False
        self._layout_cache = None
        self._layout_key = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_items(self, items: list[WordCount]) -> None:
        self._items = list(items)
        self._elapsed = 0
        self._pending = True
        self._layout_cache = None
        self._timer.stop()
        self.update()

    def maybe_animate(self) -> None:
        if not self._items:
            return
        if self.isVisible():
            self.animate()

    def animate(self) -> None:
        if not self._items:
            return
        self._elapsed = 0
        self._pending = False
        self._timer.start()
        self.update()

    def _tick(self) -> None:
        self._elapsed += 16
        if self._elapsed >= 980:
            self._elapsed = 980
            self._timer.stop()
        self.update()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self._layout_cache = None
        self.update()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._pending and self._items:
            self.animate()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._layout_cache = None
        super().resizeEvent(event)

    def _cloud_layout(self):
        theme = self._theme
        width, height = self.width(), self.height()
        items = self._items[: self.MAX_WORDS]
        key = (
            width,
            height,
            theme.serif if theme else "",
            tuple((item.word, item.count) for item in items),
        )
        if self._layout_key == key and self._layout_cache is not None:
            return self._layout_cache
        center_x, center_y = width / 2.0, height / 2.0
        placed: list[tuple[WordCount, QRectF, QFont, QColor]] = []
        for index, item in enumerate(items):
            size = self.WORD_SIZES[min(index, len(self.WORD_SIZES) - 1)]
            font = QFont(theme.serif if theme else "serif")
            font.setPixelSize(max(9, size))
            font.setBold(index < 3)
            metrics = QFontMetrics(font)
            word_width = metrics.horizontalAdvance(item.word) + 10
            word_height = metrics.height() + 4
            chosen = None
            for step in range(1, 280):
                angle = index * 2.399963 + step * 0.47
                distance = 2.0 + step * 3.0
                x = center_x + math.cos(angle) * distance * 1.55
                y = center_y + math.sin(angle) * distance * 0.60
                rect = QRectF(
                    x - word_width / 2,
                    y - word_height / 2,
                    word_width,
                    word_height,
                )
                if (
                    rect.left() < 6
                    or rect.right() > width - 6
                    or rect.top() < 4
                    or rect.bottom() > height - 4
                ):
                    continue
                inflated = rect.adjusted(-2, -2, 2, 2)
                if all(not inflated.intersects(other) for _, other, _, _ in placed):
                    chosen = rect
                    break
            if chosen is None:
                for factor in (0.86, 0.72):
                    smaller = QFont(font)
                    smaller.setPixelSize(max(8, int(font.pixelSize() * factor)))
                    smaller_metrics = QFontMetrics(smaller)
                    word_width = smaller_metrics.horizontalAdvance(item.word) + 8
                    word_height = smaller_metrics.height() + 4
                    for step in range(1, 180):
                        angle = index * 2.399963 + step * 0.47
                        distance = 2.0 + step * 3.0
                        x = center_x + math.cos(angle) * distance * 1.55
                        y = center_y + math.sin(angle) * distance * 0.60
                        rect = QRectF(
                            x - word_width / 2,
                            y - word_height / 2,
                            word_width,
                            word_height,
                        )
                        if (
                            rect.left() < 6
                            or rect.right() > width - 6
                            or rect.top() < 4
                            or rect.bottom() > height - 4
                        ):
                            continue
                        inflated = rect.adjusted(-2, -2, 2, 2)
                        if all(not inflated.intersects(other) for _, other, _, _ in placed):
                            chosen = rect
                            font = smaller
                            break
                    if chosen is not None:
                        break
            if chosen is None:
                chosen = QRectF(
                    8,
                    max(4, height - word_height - 4),
                    word_width,
                    word_height,
                )
            color = QColor(
                theme.accent
                if index < 3
                else (theme.text if index < 8 else theme.text_dim)
            )
            placed.append((item, chosen, font, color))
        if placed:
            union = placed[0][1]
            for _, rect, _, _ in placed[1:]:
                union = union.united(rect)
            dx = width / 2.0 - union.center().x()
            dy = height / 2.0 - union.center().y()
            min_left = min(rect.left() for _, rect, _, _ in placed) + dx
            max_right = max(rect.right() for _, rect, _, _ in placed) + dx
            min_top = min(rect.top() for _, rect, _, _ in placed) + dy
            max_bottom = max(rect.bottom() for _, rect, _, _ in placed) + dy
            if min_left < 6:
                dx += 6 - min_left
            if max_right > width - 6:
                dx -= max_right - (width - 6)
            if min_top < 4:
                dy += 4 - min_top
            if max_bottom > height - 4:
                dy -= max_bottom - (height - 4)
            placed = [
                (item, rect.translated(dx, dy), font, color)
                for item, rect, font, color in placed
            ]
        self._layout_key = key
        self._layout_cache = placed
        return placed

    def paintEvent(self, event) -> None:  # noqa: N802
        theme = self._theme
        if theme is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._items:
            p.setPen(QColor(theme.muted))
            p.setFont(QFont(theme.sans, 10))
            p.drawText(self.rect(), Qt.AlignCenter, "暂无词频数据")
            p.end()
            return
        placed = self._cloud_layout()
        for index, (item, rect, font, color) in enumerate(placed):
            local = max(0.0, min(1.0, (self._elapsed - index * 38) / 230.0))
            if local <= 0.0:
                continue
            eased = 1.0 - (1.0 - local) ** 5
            p.save()
            p.setClipRect(
                QRectF(rect.left(), rect.top(), rect.width() * eased, rect.height())
            )
            p.setFont(font)
            p.setPen(color)
            p.drawText(rect, Qt.AlignCenter, item.word)
            p.restore()
        p.end()


class SortAnimWidget(QWidget):
    """用柱状条步进演示排序过程，数据来自本次词频的前 20 个词。"""

    TARGET_MS = 6500
    changed = Signal(int)
    playing_changed = Signal(bool)

    def __init__(self, mode: str, parent=None) -> None:
        super().__init__(parent)
        self.mode = mode
        self._theme: Optional[Theme] = None
        self._items: list[tuple[str, int]] = []
        self._steps: list[tuple[list[tuple[str, int]], set[int], set[int]]] = []
        self._index = 0
        self._playing = False
        self._timer = QTimer(self)
        self._timer.setInterval(180)
        self._timer.timeout.connect(self._tick)
        self._hatch = QPixmap(
            str(
                Path(__file__).resolve().parents[1]
                / "assets"
                / "patterns"
                / "sort-hatch.png"
            )
        )
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def set_items(self, items: list[WordCount]) -> None:
        self._items = [(item.word, item.count) for item in items]
        self._steps = self._build_steps()
        self._timer.setInterval(self._interval_for_steps())
        self._index = 0
        self._timer.stop()
        self._playing = False
        self.update()
        self.changed.emit(0)
        self.playing_changed.emit(False)

    def _interval_for_steps(self) -> int:
        """把一次演示控制在 5–7 秒左右，数据越多步进越快。"""
        steps = max(1, len(self._steps) - 1)
        return max(90, min(240, round(self.TARGET_MS / steps)))

    def step_interval(self) -> int:
        return self._timer.interval()

    def duration_ms(self) -> int:
        return max(0, (len(self._steps) - 1) * self._timer.interval())

    def step_count(self) -> int:
        return len(self._steps)

    def current_index(self) -> int:
        return self._index

    def is_playing(self) -> bool:
        return self._playing

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _key(item: tuple[str, int]) -> tuple[int, str]:
        return (-item[1], item[0])

    def _build_steps(self):
        if len(self._items) < 2:
            return [(list(self._items), set(), set())]
        array = sorted(self._items, key=lambda item: item[0])
        steps: list[tuple[list[tuple[str, int]], set[int], set[int]]] = []
        if self.mode == "quick":
            self._quick(array, steps, 0, len(array) - 1)
        else:
            self._merge(array, steps)
        if not steps:
            steps.append((list(array), set(), set()))
        steps.append((list(array), set(), set(range(len(array)))))
        return steps

    def _quick(self, array, steps, low: int, high: int) -> None:
        if low >= high:
            return
        pivot = array[high]
        store = low
        for index in range(low, high):
            if self._key(array[index]) < self._key(pivot):
                array[store], array[index] = array[index], array[store]
                steps.append((list(array), {store, index, high}, set()))
                store += 1
        array[store], array[high] = array[high], array[store]
        steps.append((list(array), {store, high}, set()))
        self._quick(array, steps, low, store - 1)
        self._quick(array, steps, store + 1, high)

    def _merge(self, array, steps) -> None:
        width = 1
        while width < len(array):
            for low in range(0, len(array), 2 * width):
                middle = min(low + width, len(array))
                high = min(low + 2 * width, len(array))
                array[low:high] = sorted(array[low:high], key=self._key)
                steps.append((list(array), set(range(low, high)), set()))
            width *= 2

    def play(self) -> None:
        if not self._steps:
            return
        if self._index >= len(self._steps) - 1:
            self._index = 0
            self.changed.emit(0)
        self._playing = True
        self._timer.start()
        self.playing_changed.emit(True)
        self.update()

    def pause(self) -> None:
        self._timer.stop()
        self._playing = False
        self.playing_changed.emit(False)
        self.update()

    def toggle(self) -> None:
        if self._playing:
            self.pause()
        else:
            self.play()

    def step(self) -> None:
        if not self._steps:
            return
        if self._index < len(self._steps) - 1:
            self._index += 1
            self.changed.emit(self._index)
            self.update()
        else:
            self.pause()

    def reset(self) -> None:
        self._timer.stop()
        self._playing = False
        self._index = 0
        self.changed.emit(0)
        self.playing_changed.emit(False)
        self.update()

    def _tick(self) -> None:
        if self._index >= len(self._steps) - 1:
            self.pause()
            return
        self.step()

    def paintEvent(self, event) -> None:  # noqa: N802
        theme = self._theme
        if theme is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._steps:
            p.setPen(QColor(theme.muted))
            p.setFont(QFont(theme.sans, 10))
            p.drawText(self.rect(), Qt.AlignCenter, "暂无词频数据")
            p.end()
            return
        array, active, finished = self._steps[self._index]
        count = len(array)
        if count == 0:
            p.end()
            return
        compact = count > 10
        gap = 2.0 if compact else 8.0
        bar_w = max(8.0, (self.width() - gap * (count + 1)) / max(1, count))
        max_value = max((value for _, value in self._items), default=1) or 1
        baseline = self.height() - 30.0
        chart_h = max(40.0, self.height() - 70.0)
        font = QFont(theme.sans)
        font.setPixelSize(8 if compact else 10)
        mono = QFont(theme.mono)
        mono.setPixelSize(8 if compact else 9)
        done = self._index >= len(self._steps) - 1
        for index, (word, value) in enumerate(array):
            x = gap + index * (bar_w + gap)
            height = max(8.0, chart_h * value / max_value)
            rect = QRectF(x, baseline - height, bar_w, height)
            if done:
                border = QColor("#000000")
                pen_width = 1.8
            elif index in active:
                border = QColor("#161616")
                pen_width = 2.4
            else:
                border = QColor("#161616")
                pen_width = 1.3
            if done:
                # 动画过程保留纹样；最终静止结果统一回到墨色。
                p.setBrush(QColor(theme.accent))
            elif not self._hatch.isNull():
                p.setBrush(QBrush(self._hatch))
            else:
                p.setBrush(QColor(theme.signal))
            p.setPen(QPen(border, pen_width))
            p.drawRoundedRect(rect, theme.radius + 2, theme.radius + 2)
            if done:
                # 最终静止状态：黑色外框包住柱体，中心一道对比色竖线。
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(theme.on_accent), 2.0))
                center_x = rect.center().x()
                p.drawLine(
                    int(center_x),
                    int(rect.top() + 4),
                    int(center_x),
                    int(rect.bottom() - 4),
                )
            p.setFont(mono)
            p.setPen(QColor(theme.text_dim))
            p.drawText(
                QRectF(x, rect.top() - 16, bar_w, 14),
                Qt.AlignCenter,
                str(value),
            )
            p.setFont(font)
            p.setPen(QColor(theme.text_dim))
            label_chars = (3 if bar_w >= 23 else 2) if compact else 4
            label = (
                word
                if len(word) <= label_chars
                else word[: max(1, label_chars - 1)] + "…"
            )
            p.drawText(
                QRectF(x, baseline + 2, bar_w, 16),
                Qt.AlignCenter,
                label,
            )
        p.end()


class SortPage(QFrame):
    def __init__(self, title: str, mode: str, parent=None) -> None:
        super().__init__(parent)
        self.mode = mode
        self.setObjectName("AlgoCard")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(4)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)
        title_label = QLabel(title)
        title_label.setObjectName("SectionTitle")
        head.addWidget(title_label)
        head.addStretch(1)
        lay.addLayout(head)
        self.compare_label = QLabel("")
        self.compare_label.setObjectName("AlgoLine")
        self.compare_label.setWordWrap(True)
        lay.addWidget(self.compare_label)
        self.anim = SortAnimWidget(mode)
        lay.addWidget(self.anim, 1)
        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(6)
        self.play_btn = QPushButton("播放")
        self.play_btn.setObjectName("LinkButton")
        self.play_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn = QPushButton("下一步")
        self.next_btn.setObjectName("LinkButton")
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.reset_btn = QPushButton("重置")
        self.reset_btn.setObjectName("LinkButton")
        self.reset_btn.setCursor(Qt.PointingHandCursor)
        self.step_label = QLabel("")
        self.step_label.setObjectName("MonoFaint")
        controls.addWidget(self.play_btn)
        controls.addWidget(self.next_btn)
        controls.addWidget(self.reset_btn)
        controls.addStretch(1)
        controls.addWidget(self.step_label)
        lay.addLayout(controls)
        self.play_btn.clicked.connect(self.anim.toggle)
        self.next_btn.clicked.connect(self.anim.step)
        self.reset_btn.clicked.connect(self.anim.reset)
        self.anim.changed.connect(self._on_changed)
        self.anim.playing_changed.connect(self._on_playing)

    def set_data(
        self,
        items: list[WordCount],
        quick_ms: float,
        merge_ms: float,
        show_timing: bool = True,
    ) -> None:
        if show_timing:
            self.compare_label.setText(
                f"本次前 {len(items)} 个词：快速 {quick_ms:.2f} ms · 归并 {merge_ms:.2f} ms"
            )
        else:
            self.compare_label.setText(f"本次前 {len(items)} 个词")
        self.anim.set_items(items)

    def maybe_autoplay(self) -> None:
        """每次切回该算法都从头播放，避免直接停在结果页。"""
        if self.anim.step_count() <= 1:
            return
        self.anim.reset()
        self.anim.play()

    def set_theme(self, theme: Theme) -> None:
        self.anim.set_theme(theme)

    def _on_changed(self, index: int) -> None:
        total = max(1, self.anim.step_count())
        self.step_label.setText(f"第 {min(index + 1, total)} / {total} 步")

    def _on_playing(self, playing: bool) -> None:
        self.play_btn.setText("暂停" if playing else "播放")


class FrequencyView(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.c = controller
        self._theme: Theme = controller.theme
        self._report: Optional[FrequencyReport] = None
        self._last_report = None
        self._last_algo: Optional[str] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.header = ViewHeader("词频")
        root.addWidget(self.header)

        controls = QWidget()
        control_lay = QHBoxLayout(controls)
        control_lay.setContentsMargins(28, 0, 28, 12)
        control_lay.setSpacing(16)

        scope_box = QHBoxLayout()
        scope_box.setContentsMargins(0, 0, 0, 0)
        scope_box.setSpacing(4)
        self.scope_group = QButtonGroup(self)
        self.scope_group.setExclusive(True)
        self.scope_buttons: dict[str, QPushButton] = {}
        for key, text in (("doc", "当前文档"), ("folder", "当前目录"), ("all", "全库")):
            button = QPushButton(text)
            button.setObjectName("FreqSegment")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=key: self.c.set_freq_scope(value)
            )
            self.scope_group.addButton(button)
            self.scope_buttons[key] = button
            scope_box.addWidget(button)
        control_lay.addLayout(scope_box)

        algo_box = QHBoxLayout()
        algo_box.setContentsMargins(0, 0, 0, 0)
        algo_box.setSpacing(4)
        self.algo_group = QButtonGroup(self)
        self.algo_group.setExclusive(True)
        self.algo_buttons: dict[str, QPushButton] = {}
        for key, text in (("top", "Top-K 堆"), ("quick", "快速排序"), ("merge", "归并排序")):
            button = QPushButton(text)
            button.setObjectName("FreqSegment")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=key: self.c.set_freq_algo(value)
            )
            self.algo_group.addButton(button)
            self.algo_buttons[key] = button
            algo_box.addWidget(button)
        control_lay.addLayout(algo_box)
        control_lay.addStretch(1)
        root.addWidget(controls)

        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(28, 0, 28, 22)
        body_lay.setSpacing(18)
        root.addWidget(body, 1)

        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(12)

        words_card = QFrame()
        words_card.setObjectName("AlgoCard")
        words_lay = QVBoxLayout(words_card)
        words_lay.setContentsMargins(14, 12, 14, 12)
        words_lay.setSpacing(8)
        words_title = QLabel("出现次数最多的词")
        words_title.setObjectName("SectionTitle")
        words_lay.addWidget(words_title)
        self.words_scroll, self.words_host, self.words_lay = _scroll_host(self)
        words_lay.addWidget(self.words_scroll, 1)
        left_lay.addWidget(words_card, 1)

        hash_card = QFrame()
        hash_card.setObjectName("AlgoCard")
        hash_card.setFixedHeight(215)
        hash_lay = QVBoxLayout(hash_card)
        hash_lay.setContentsMargins(14, 10, 14, 10)
        hash_lay.setSpacing(4)
        hash_head = QHBoxLayout()
        hash_head.setContentsMargins(0, 0, 0, 0)
        hash_title = QLabel("词频词云")
        hash_title.setObjectName("AlgoTitle")
        self.hash_count = QLabel("")
        self.hash_count.setObjectName("MonoMuted")
        hash_head.addWidget(hash_title)
        hash_head.addStretch(1)
        hash_head.addWidget(self.hash_count)
        hash_lay.addLayout(hash_head)
        self.hash_grid = HashGrid()
        hash_lay.addWidget(self.hash_grid, 1)
        left_lay.addWidget(hash_card)
        body_lay.addWidget(left, 1)

        self.algo_stack = FadeStack()
        heap_page = QFrame()
        heap_page.setObjectName("AlgoCard")
        heap_lay = QVBoxLayout(heap_page)
        heap_lay.setContentsMargins(14, 12, 14, 12)
        heap_lay.setSpacing(4)
        heap_title = QLabel("Top-K 最小堆")
        heap_title.setObjectName("SectionTitle")
        self.heap_caption = QLabel("")
        self.heap_caption.setObjectName("AlgoLine")
        self.heap_caption.setWordWrap(True)
        self.heap_view = HeapView()
        heap_lay.addWidget(heap_title)
        heap_lay.addWidget(self.heap_view, 1)
        heap_lay.addWidget(self.heap_caption)
        self.algo_stack.addWidget(heap_page)

        self.quick_page = SortPage("快速排序", "quick")
        self.merge_page = SortPage("归并排序", "merge")
        self.algo_stack.addWidget(self.quick_page)
        self.algo_stack.addWidget(self.merge_page)
        body_lay.addWidget(self.algo_stack, 1)

    def refresh(self) -> None:
        for key, button in self.scope_buttons.items():
            button.setChecked(key == self.c.freq_scope)
            if key == "doc":
                button.setEnabled(self.c.doc_id is not None)
        for key, button in self.algo_buttons.items():
            button.setChecked(key == self.c.freq_algo)
        index = {"top": 0, "quick": 1, "merge": 2}.get(self.c.freq_algo, 0)
        algo_changed = self.c.freq_algo != self._last_algo
        self._last_algo = self.c.freq_algo
        self.algo_stack.setCurrentWidget(self.algo_stack.widget(index))

        report = self.c._ensure_freq()
        is_new_report = report is not self._last_report
        self._report = report
        if report is None or not report.top_k:
            self._last_report = report
            self.header.set_sub(f"范围：{self.c._freq_scope_name()} · 常用词已过滤")
            clear_layout(self.words_lay)
            hint = QLabel("这个范围里没有可统计的词，换一个范围试试。")
            hint.setObjectName("Note")
            hint.setWordWrap(True)
            self.words_lay.addWidget(hint)
            self.words_lay.addStretch(1)
            self.hash_count.setText("")
            self.hash_grid.set_items([])
            self.heap_view.set_items([])
            self.heap_caption.setText("")
            self.quick_page.set_data([], 0.0, 0.0)
            self.merge_page.set_data([], 0.0, 0.0)
            return

        scope = self.c._freq_scope_name()
        distinct = len(report.quick_sorted)
        tokens = sum(item.count for item in report.quick_sorted)
        self.header.set_sub(f"范围：{scope} · 常用词已过滤")
        self.hash_count.setText(f"{distinct} 个词 · {tokens} 个词次")
        if is_new_report:
            self.hash_grid.set_items(report.quick_sorted)
            self.hash_grid.maybe_animate()

        clear_layout(self.words_lay)
        top_words = report.quick_sorted[:20]
        max_count = max((item.count for item in top_words), default=1) or 1
        if len(top_words) > 10:
            grid_host = QWidget()
            grid = QGridLayout(grid_host)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(0)
            for position, item in enumerate(top_words, start=1):
                grid.addWidget(
                    self._word_row(item, position, max_count),
                    (position - 1) % 10,
                    (position - 1) // 10,
                )
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)
            self.words_lay.addWidget(grid_host)
        else:
            for position, item in enumerate(top_words, start=1):
                self.words_lay.addWidget(self._word_row(item, position, max_count))
        self.words_lay.addStretch(1)

        self.heap_view.set_items(report.top_k)
        heap_root = min(
            ((item.count, item.word) for item in report.top_k), default=None
        )
        self.heap_caption.setText(
            f"堆顶：{heap_root[1]}（{heap_root[0]} 次）" if heap_root is not None else ""
        )
        if is_new_report:
            demo_items = top_words
            show_timing = not getattr(self.c, "is_demo", False)
            self.quick_page.set_data(
                demo_items, report.quick_ms, report.merge_ms, show_timing
            )
            self.merge_page.set_data(
                demo_items, report.quick_ms, report.merge_ms, show_timing
            )
            self._last_report = report
        if algo_changed and index == 1:
            self.quick_page.maybe_autoplay()
        elif algo_changed and index == 2:
            self.merge_page.maybe_autoplay()
        elif algo_changed and index == 0 and self.isVisible():
            self.heap_view.animate()

    def _word_row(self, item: WordCount, position: int, max_count: int) -> QWidget:
        row = QWidget()
        row.setProperty("word-row", True)
        row_lay = QHBoxLayout(row)
        row_lay.setContentsMargins(0, 2, 0, 2)
        row_lay.setSpacing(8)
        rank = QLabel(f"{position:02d}")
        rank.setObjectName("MonoFaint")
        rank.setFixedWidth(20)
        word = QLabel(item.word)
        word.setObjectName("RowTitle")
        word.setFixedWidth(76)
        bar = QProgressBar()
        bar.setObjectName("BarHot" if position <= 3 else "Bar")
        bar.setRange(0, max_count)
        bar.setValue(item.count)
        bar.setTextVisible(False)
        bar.setFixedHeight(5)
        bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        count = QLabel(str(item.count))
        count.setObjectName("MonoMuted")
        count.setFixedWidth(34)
        count.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row_lay.addWidget(rank)
        row_lay.addWidget(word)
        row_lay.addWidget(bar, 1)
        row_lay.addWidget(count)
        row.setFixedHeight(24)
        return row

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.c.freq_algo == "top":
            QTimer.singleShot(0, self.heap_view.maybe_animate)

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.algo_stack.set_theme(theme)
        self.hash_grid.set_theme(theme)
        self.heap_view.set_theme(theme)
        self.quick_page.set_theme(theme)
        self.merge_page.set_theme(theme)


class RecommendView(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.c = controller
        self._theme: Theme = controller.theme
        self._view: Optional[RecommendationView] = None
        self._center_title = ""
        self._selected_doc_id: Optional[int] = None
        self._path_mode = "strength"
        self._only_same = False
        self._has_paths = False
        self._has_clusters = False
        self._items_by_id: dict[int, RecommendationItem] = {}
        self._cards: dict[int, ClickableCard] = {}
        self._last_doc_id: int | None = None
        self._show_graph = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.header = ViewHeader("推荐")
        root.addWidget(self.header)

        preset_row = QWidget()
        preset_lay = QHBoxLayout(preset_row)
        preset_lay.setContentsMargins(28, 0, 28, 10)
        preset_lay.setSpacing(4)
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons: dict[str, QPushButton] = {}
        for key, text in (
            ("balanced", "均衡"),
            ("structure", "结构优先"),
            ("content", "内容优先"),
        ):
            button = QPushButton(text)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=key: self.c.set_preset(value)
            )
            self.preset_group.addButton(button)
            self.preset_buttons[key] = button
            preset_lay.addWidget(button)
        preset_lay.addStretch(1)
        self.only_same = QCheckBox("只看同簇")
        self.only_same.setObjectName("FilterCheck")
        self.only_same.setCursor(Qt.PointingHandCursor)
        self.only_same.toggled.connect(self._filter_changed)
        self.only_same.hide()
        preset_lay.addWidget(self.only_same)
        preset_lay.addSpacing(12)
        self.weights = QLabel("")
        self.weights.setObjectName("MonoMuted")
        self.weights.hide()
        preset_lay.addWidget(self.weights)
        root.addWidget(preset_row)

        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(28, 0, 28, 22)
        body_lay.setSpacing(18)
        root.addWidget(body, 1)

        self.list_scroll, self.list_host, self.list_lay = _scroll_host(self)
        body_lay.addWidget(self.list_scroll, 3)

        graph_card = QFrame()
        graph_card.setObjectName("AlgoCard")
        right_lay = QVBoxLayout(graph_card)
        right_lay.setContentsMargins(14, 12, 14, 12)
        right_lay.setSpacing(8)

        right_head = QHBoxLayout()
        right_head.setContentsMargins(0, 0, 0, 0)
        right_head.setSpacing(6)
        self.right_title = QLabel("阅读线索")
        self.right_title.setObjectName("SectionTitle")
        self.graph_toggle = QPushButton("查看关系图")
        self.graph_toggle.setObjectName("GraphToggle")
        self.graph_toggle.setCursor(Qt.PointingHandCursor)
        self.graph_toggle.setFixedHeight(28)
        self.graph_toggle.setMinimumWidth(96)
        self.graph_toggle.setToolTip("展开两跳关系图")
        self.graph_toggle.clicked.connect(self._toggle_graph)
        right_head.addWidget(self.right_title)
        right_head.addStretch(1)
        right_head.addWidget(self.graph_toggle)
        right_lay.addLayout(right_head)
        self.right_center = QLabel("")
        self.right_center.setObjectName("InsightCenter")
        self.right_center.setWordWrap(True)
        right_lay.addWidget(self.right_center)

        self.right_stack = QStackedWidget()
        self.insight_page = QWidget()
        insight_lay = QVBoxLayout(self.insight_page)
        insight_lay.setContentsMargins(0, 0, 0, 0)
        insight_lay.setSpacing(10)

        last_block = QFrame()
        last_block.setObjectName("InsightBlock")
        last_lay = QVBoxLayout(last_block)
        last_lay.setContentsMargins(12, 11, 12, 11)
        last_lay.setSpacing(4)
        last_head = QHBoxLayout()
        last_head.setContentsMargins(0, 0, 0, 0)
        last_head.setSpacing(6)
        last_kicker = QLabel("因为你读过")
        last_kicker.setObjectName("AlgoTitle")
        self.last_badge = QLabel("自动中心")
        self.last_badge.setObjectName("InsetChip")
        last_head.addWidget(last_kicker)
        last_head.addStretch(1)
        last_head.addWidget(self.last_badge)
        self.last_title = QLabel("还没有阅读记录")
        self.last_title.setObjectName("InsightTitle")
        self.last_title.setWordWrap(True)
        self.last_path = QLabel("")
        self.last_path.setObjectName("InsightPath")
        self.last_path.setWordWrap(True)
        self.last_meta = QLabel("")
        self.last_meta.setObjectName("InsightMeta")
        self.last_meta.setWordWrap(True)
        self.last_snippet = QLabel("")
        self.last_snippet.setObjectName("InsightSnippet")
        self.last_snippet.setWordWrap(True)
        self.last_snippet.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.last_tags = QHBoxLayout()
        self.last_tags.setContentsMargins(0, 2, 0, 0)
        self.last_tags.setSpacing(4)
        last_actions = QHBoxLayout()
        last_actions.setContentsMargins(0, 4, 0, 0)
        last_actions.setSpacing(8)
        self.last_continue = QPushButton("继续阅读")
        self.last_continue.setObjectName("InsightAction")
        self.last_continue.setCursor(Qt.PointingHandCursor)
        self.last_continue.clicked.connect(self._open_last)
        last_actions.addWidget(self.last_continue)
        last_actions.addStretch(1)
        last_lay.addLayout(last_head)
        last_lay.addWidget(self.last_title)
        last_lay.addWidget(self.last_path)
        last_lay.addWidget(self.last_meta)
        last_lay.addWidget(self.last_snippet)
        last_lay.addLayout(self.last_tags)
        last_lay.addLayout(last_actions)
        insight_lay.addWidget(last_block)

        why_block = QFrame()
        why_block.setObjectName("InsightBlock")
        why_lay = QVBoxLayout(why_block)
        why_lay.setContentsMargins(12, 11, 12, 11)
        why_lay.setSpacing(6)
        why_kicker = QLabel("为什么推荐")
        why_kicker.setObjectName("AlgoTitle")
        why_head = QHBoxLayout()
        why_head.setContentsMargins(0, 0, 0, 0)
        why_head.setSpacing(6)
        self.why_title = QLabel("点一条相关阅读")
        self.why_title.setObjectName("InsightTitle")
        self.why_title.setWordWrap(True)
        self.why_badge = QLabel("")
        self.why_badge.setObjectName("ClusterBadge")
        self.why_badge.hide()
        why_head.addWidget(self.why_title, 1)
        why_head.addWidget(self.why_badge, 0, Qt.AlignTop)
        why_stats = QHBoxLayout()
        why_stats.setContentsMargins(0, 0, 0, 0)
        why_stats.setSpacing(6)
        self.why_overlap = self._insight_stat(why_stats, "重合度")
        self.why_folder = self._insight_stat(why_stats, "目录")
        self.why_hops = self._insight_stat(why_stats, "路径")
        self.why_tags = QHBoxLayout()
        self.why_tags.setContentsMargins(0, 0, 0, 0)
        self.why_tags.setSpacing(4)
        why_box = QFrame()
        why_box.setObjectName("WhyBox")
        why_box_lay = QVBoxLayout(why_box)
        why_box_lay.setContentsMargins(9, 7, 9, 7)
        self.why_path = QLabel("左下每条推荐都有一组标签；选中后这里显示它和中心的关联。")
        self.why_path.setObjectName("WhyText")
        self.why_path.setWordWrap(True)
        self.why_shared = QLabel("")
        self.why_shared.setObjectName("WhyMeta")
        self.why_shared.setWordWrap(True)
        self.why_reason = QLabel("")
        self.why_reason.setObjectName("WhyReason")
        self.why_reason.setWordWrap(True)
        why_box_lay.addWidget(self.why_path)
        why_box_lay.addWidget(self.why_reason)
        why_box_lay.addWidget(self.why_shared)
        why_box_lay.addStretch(1)
        why_lay.addWidget(why_kicker)
        why_lay.addLayout(why_head)
        why_lay.addLayout(why_stats)
        why_lay.addLayout(self.why_tags)
        why_lay.addWidget(why_box, 1)
        insight_lay.addWidget(why_block, 1)
        self.right_stack.addWidget(self.insight_page)

        self.graph_page = QWidget()
        graph_lay = QVBoxLayout(self.graph_page)
        graph_lay.setContentsMargins(0, 0, 0, 0)
        graph_lay.setSpacing(4)

        self.path_panel = QWidget()
        path_lay = QVBoxLayout(self.path_panel)
        path_lay.setContentsMargins(0, 0, 0, 6)
        path_lay.setSpacing(4)
        path_head = QHBoxLayout()
        path_head.setContentsMargins(0, 0, 0, 0)
        path_head.setSpacing(6)
        path_title = QLabel("关联链")
        path_title.setObjectName("AlgoTitle")
        path_head.addWidget(path_title)
        path_head.addStretch(1)
        self.path_mode_group = QButtonGroup(self)
        self.path_mode_group.setExclusive(True)
        self.path_mode_buttons: dict[str, QPushButton] = {}
        for key, text in (("hops", "最少跳数"), ("strength", "最强关联")):
            button = QPushButton(text)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, value=key: self._set_path_mode(value)
            )
            self.path_mode_group.addButton(button)
            self.path_mode_buttons[key] = button
            path_head.addWidget(button)
        path_lay.addLayout(path_head)
        self.path_chain = QLabel("选择一条推荐查看关联链")
        self.path_chain.setObjectName("PathChain")
        self.path_chain.setTextFormat(Qt.PlainText)
        self.path_chain.setWordWrap(True)
        path_lay.addWidget(self.path_chain)
        self.path_hint = QLabel("")
        self.path_hint.setObjectName("Kicker")
        self.path_hint.setWordWrap(True)
        self.path_hint.hide()
        path_lay.addWidget(self.path_hint)
        self.path_panel.hide()
        graph_lay.addWidget(self.path_panel)

        graph_title = QLabel("两跳关系")
        graph_title.setObjectName("SectionTitle")
        self.graph_sub = QLabel("")
        self.graph_sub.setObjectName("AlgoLine")
        self.graph_sub.setWordWrap(True)
        self.graph_sub.hide()
        self.graph = GraphViewWidget()
        self.graph.node_clicked.connect(self.c.open_doc)
        graph_lay.addWidget(graph_title)
        graph_lay.addWidget(self.graph_sub)
        graph_lay.addWidget(self.graph, 1)
        self.right_stack.addWidget(self.graph_page)
        self.right_stack.setCurrentWidget(self.insight_page)
        right_lay.addWidget(self.right_stack, 1)
        body_lay.addWidget(graph_card, 2)

    # ---------- 数据 ----------
    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _insight_stat(row: QHBoxLayout, label: str) -> QLabel:
        cell = QFrame()
        cell.setObjectName("InsightStat")
        lay = QVBoxLayout(cell)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.setSpacing(0)
        value = QLabel("—")
        value.setObjectName("InsightStatValue")
        key = QLabel(label)
        key.setObjectName("InsightStatLabel")
        lay.addWidget(value)
        lay.addWidget(key)
        row.addWidget(cell, 1)
        return value

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _tag_label(text: str, hot: bool = False) -> QLabel:
        label = QLabel(text)
        label.setObjectName("RecTagHot" if hot else "RecTag")
        label.setToolTip(text)
        return label

    def _fill_tags(self, layout: QHBoxLayout, tags: list[str]) -> None:
        clear_layout(layout)
        for index, text in enumerate(tags[:4]):
            layout.addWidget(self._tag_label(text, hot=index == 0))
        layout.addStretch(1)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _directory_tag(score: float) -> str:
        if score >= 0.95:
            return "同一直接目录"
        if score >= 0.5:
            return "同一上级"
        return "跨目录"

    def _item_tags(self, item: RecommendationItem) -> list[str]:
        tags = [self._directory_tag(item.scores.directory)]
        if self._has_clusters:
            tags.append("同簇" if getattr(item, "same_cluster", False) else "跨簇")
        overlap = max(0, min(100, round(item.scores.keywords * 100)))
        tags.append(f"重合度 {overlap}%")
        return tags

    def _snippet(self, doc_id: int, limit: int = 118) -> str:
        doc = self.c.docs_by_id.get(doc_id)
        if doc is None:
            return "暂无正文预览"
        text = re.sub(r"\s+", " ", doc.body or "").strip()
        if not text:
            return "这篇文档没有正文。"
        if len(text) > limit:
            text = text[:limit].rstrip("，。；、 ") + "…"
        return text

    def set_data(
        self,
        view: Optional[RecommendationView],
        center_title: str,
        preset: str,
    ) -> None:
        self._view = view
        self._center_title = center_title
        for key, button in self.preset_buttons.items():
            button.setChecked(key == preset)
        wd, wc, wk = self.c.preset_weights[preset]
        self.weights.setText(f"权重：目录 {wd:.1f} · 正文 {wc:.1f} · 关键词 {wk:.1f}")

        items = list(view.items) if view is not None else []
        self._items_by_id = {item.doc_id: item for item in items}
        self._has_paths = any(bool(getattr(item, "paths", None)) for item in items)
        self._has_clusters = bool(
            view is not None and getattr(view, "cluster_sizes", None)
        )
        self.only_same.setVisible(self._has_clusters)
        if not self._has_clusters:
            self.only_same.blockSignals(True)
            self.only_same.setChecked(False)
            self.only_same.blockSignals(False)
            self._only_same = False
        self.path_panel.setVisible(self._has_paths)
        self.path_hint.hide()

        shown = min(len(items), 5)
        subtitle = (
            f"推荐中心《{center_title}》 · {shown} 篇相关阅读"
            if center_title
            else "打开一篇文档后，它会自动成为推荐中心"
        )
        self.header.set_sub(subtitle)
        self.right_center.setText(
            f"当前中心 · 《{center_title}》" if center_title else "还没有推荐中心"
        )

        if self._selected_doc_id not in self._items_by_id:
            self._selected_doc_id = None

        if view is None:
            clear_layout(self.list_lay)
            self._refresh_last_access()
            self.graph.set_graph(GraphView(nodes=[], edges=[]), "", "")
            self.graph.set_highlight_path([])
            self._update_insight()
            return
        self.graph.set_graph(view.graph, center_title, preset)
        self.graph.set_paths(self.c.paths)
        self._rebuild_list()
        self._refresh_last_access()
        if self._selected_doc_id is None and self._cards:
            self._selected_doc_id = next(iter(self._cards))
            self._cards[self._selected_doc_id].set_active(True)
        self._update_path_panel()
        self._update_insight()

    def _filtered_items(self):
        items = list(self._view.items) if self._view is not None else []
        if self._only_same:
            items = [item for item in items if getattr(item, "same_cluster", False)]
        return items

    def _rebuild_list(self) -> None:
        clear_layout(self.list_lay)
        self._cards: dict[int, ClickableCard] = {}
        if self._view is None:
            return
        items = self._filtered_items()[:5]
        if not items:
            empty = QLabel("没有其他文档可以推荐")
            empty.setObjectName("EmptyTitle")
            hint = QLabel("至少需要两篇文档。")
            hint.setObjectName("Note")
            self.list_lay.addWidget(empty)
            self.list_lay.addWidget(hint)
            self.list_lay.addStretch(1)
            return

        visible_ids = set()
        for index, item in enumerate(items, start=1):
            visible_ids.add(item.doc_id)
            card = ClickableCard("RecCard")
            lay = QHBoxLayout(card)
            lay.setContentsMargins(0, 11, 6, 11)
            lay.setSpacing(10)
            rank = QLabel(f"{index:02d}")
            rank.setObjectName("MonoFaint")
            rank.setFixedWidth(22)
            rank.setAlignment(Qt.AlignTop | Qt.AlignRight)

            body = QVBoxLayout()
            body.setContentsMargins(0, 0, 0, 0)
            body.setSpacing(5)
            title = QLabel(item.title)
            title.setObjectName("RecTitle")
            title.setWordWrap(True)
            snippet = QLabel(self._snippet(item.doc_id))
            snippet.setObjectName("RecSnippet")
            snippet.setWordWrap(True)
            snippet.setToolTip(item.reason)
            body.addWidget(title)
            body.addWidget(snippet)
            body.addStretch(1)

            side = QWidget()
            side.setFixedWidth(118)
            side_lay = QVBoxLayout(side)
            side_lay.setContentsMargins(0, 0, 0, 0)
            side_lay.setSpacing(4)
            for tag_index, text in enumerate(self._item_tags(item)):
                side_lay.addWidget(
                    self._tag_label(text, hot=tag_index == 0), 0, Qt.AlignRight
                )
            side_lay.addStretch(1)
            open_btn = QPushButton("打开")
            open_btn.setObjectName("CardOpen")
            open_btn.setCursor(Qt.PointingHandCursor)
            open_btn.clicked.connect(lambda d=item.doc_id: self.c.open_doc(d))
            side_lay.addWidget(open_btn, 0, Qt.AlignRight)

            lay.addWidget(rank)
            lay.addLayout(body, 1)
            lay.addWidget(side, 0, Qt.AlignTop)
            card.set_active(item.doc_id == self._selected_doc_id)
            card.clicked.connect(lambda d=item.doc_id: self._select_item(d))
            card.make_children_transparent()
            open_btn.setAttribute(Qt.WA_TransparentForMouseEvents, False)
            self._cards[item.doc_id] = card
            self.list_lay.addWidget(card)

        if self._selected_doc_id not in visible_ids:
            self._selected_doc_id = next(iter(self._cards), None)
        if self._selected_doc_id is not None:
            self._cards[self._selected_doc_id].set_active(True)
        self.list_lay.addStretch(1)

    def _select_item(self, doc_id: int) -> None:
        if doc_id not in self._items_by_id:
            return
        self._selected_doc_id = doc_id
        for item_id, card in self._cards.items():
            card.set_active(item_id == doc_id)
        self._update_path_panel()
        self._update_insight()

    def _toggle_graph(self) -> None:
        self._show_graph = not getattr(self, "_show_graph", False)
        if self._show_graph:
            self.right_title.setText("关系图")
            self.graph_toggle.setText("返回阅读线索")
            self.right_stack.setCurrentWidget(self.graph_page)
            self._update_path_panel()
        else:
            self.right_title.setText("阅读线索")
            self.graph_toggle.setText("查看关系图")
            self.right_stack.setCurrentWidget(self.insight_page)
            self._update_insight()

    def _set_path_mode(self, mode: str) -> None:
        if mode not in ("hops", "strength"):
            return
        self._path_mode = mode
        self._update_path_panel()
        self._update_insight()

    def _refresh_last_access(self) -> None:
        existing = set(self.c.paths.values())
        last_path = self.c.usage.last_opened(existing)
        doc = next(
            (doc for doc in self.c.all_docs if doc.relative_path == last_path),
            None,
        )
        self._last_doc_id = doc.doc_id if doc is not None else None
        self._fill_tags(self.last_tags, [])
        if doc is None:
            self.last_title.setText("还没有阅读记录")
            self.last_path.setText("打开一篇文档后，这里会自动成为推荐中心。")
            self.last_meta.setText("")
            self.last_snippet.setText("")
            self.last_snippet.hide()
            self.last_continue.hide()
            self.last_badge.hide()
            return
        _count, last = self.c.usage.stats(doc.relative_path)
        self.last_title.setText(doc.title)
        self.last_path.setText(doc.relative_path)
        self.last_snippet.setText(self._snippet(doc.doc_id, 88))
        self.last_snippet.show()
        when = self._format_relative(last)
        if doc.doc_id == self.c.center_id:
            self.last_meta.setText(f"当前推荐中心 · {when}")
            self.last_badge.show()
            self._fill_tags(self.last_tags, ["最近阅读", "自动中心"])
        else:
            self.last_meta.setText(f"上次阅读 · {when}")
            self.last_badge.hide()
            self._fill_tags(self.last_tags, ["最近阅读"])
        self.last_continue.show()

    def _open_last(self) -> None:
        if self._last_doc_id is not None:
            self.c.open_doc(self._last_doc_id)

    def _update_insight(self) -> None:
        item = self._items_by_id.get(self._selected_doc_id)
        if item is None:
            self.why_title.setText("点一条相关阅读")
            self.why_badge.hide()
            self.why_overlap.setText("—")
            self.why_folder.setText("—")
            self.why_hops.setText("—")
            self._fill_tags(self.why_tags, [])
            self.why_path.setText("左侧每条推荐都有一组标签；选中后这里显示它和中心的关联。")
            self.why_shared.setText("")
            self.why_reason.setText("")
            return
        self.why_title.setText(item.title)
        if self._has_clusters:
            self.why_badge.setText(
                "同簇" if getattr(item, "same_cluster", False) else "跨簇"
            )
            self.why_badge.show()
        else:
            self.why_badge.hide()
        self.why_overlap.setText(f"{max(0, min(100, round(item.scores.keywords * 100)))}%")
        self.why_folder.setText(self._directory_tag(item.scores.directory))
        self._fill_tags(self.why_tags, self._item_tags(item))

        self.why_reason.setText(item.reason)
        shared = list(getattr(item, "shared_keywords", []) or [])
        self.why_shared.setText(
            "共同词 · " + " / ".join(shared[:6]) if shared else "没有明显共同词"
        )
        paths = getattr(item, "paths", {}) or {}
        key = "dijkstra" if self._path_mode == "strength" else "bfs"
        path = paths.get(key)
        if path is None or not path.nodes:
            self.why_hops.setText("—")
            self.why_path.setText(item.reason)
            return
        self.why_hops.setText(f"{path.hops} 跳")
        parts = [f"《{path.nodes[0].title}》"]
        for segment, node in zip(path.segments, path.nodes[1:]):
            parts.append(f" → {segment.basis} → 《{node.title}》")
        self.why_path.setText("".join(parts))

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _format_relative(last: str | None) -> str:
        if not last:
            return ""
        try:
            from datetime import datetime

            moment = datetime.fromisoformat(last)
            seconds = max(0, int((datetime.now() - moment).total_seconds()))
        except ValueError:
            return last
        if seconds < 60:
            return "刚刚"
        if seconds < 3600:
            return f"{seconds // 60} 分钟前"
        if seconds < 86400:
            return f"{seconds // 3600} 小时前"
        if seconds < 172800:
            return "昨天"
        if seconds < 7 * 86400:
            return f"{seconds // 86400} 天前"
        return moment.strftime("%m-%d")

    def _update_path_panel(self) -> None:
        for key, button in self.path_mode_buttons.items():
            button.setChecked(key == self._path_mode)
        if not self._has_paths:
            self.path_panel.hide()
            self.graph.set_highlight_path([])
            return
        self.path_panel.show()
        item = self._items_by_id.get(self._selected_doc_id)
        if item is None:
            self.path_chain.setText("选择一条推荐查看关联链")
            self.path_hint.hide()
            self.graph.set_highlight_path([])
            return

        paths = getattr(item, "paths", {}) or {}
        if not paths:
            self.path_chain.setText("关联链不可用")
            self.path_hint.hide()
            self.graph.set_highlight_path([])
            return
        key = "dijkstra" if self._path_mode == "strength" else "bfs"
        path = paths.get(key)
        if path is None:
            self.path_chain.setText("关联链不可用")
            self.path_hint.hide()
            self.graph.set_highlight_path([])
            return
        if not path.nodes:
            self.path_chain.setText(
                "无关联链，仅按内容相似推荐"
                if self._path_mode == "strength"
                else "两跳内不可达"
            )
            self.path_hint.hide()
            self.graph.set_highlight_path([])
            return

        parts = [f"起点《{path.nodes[0].title}》"]
        for segment, node in zip(path.segments, path.nodes[1:]):
            parts.append(
                f"→《{node.title}》（{segment.basis}，代价 {segment.cost:.2f}）"
            )
        chain = " ".join(parts)
        chain += f"\n跳数 {path.hops} · 总代价 {path.total_cost:.2f}"
        self.path_chain.setText(chain)

        visible = (
            {node.doc_id for node in self._view.graph.nodes}
            if self._view is not None
            else set()
        )
        hidden = any(node.doc_id not in visible for node in path.nodes)
        hint = "图中虚线为这条关联链"
        if self._has_clusters:
            hint += "；节点数字为资料簇编号"
        if hidden:
            hint += "；不在当前两跳图中的节点只显示在文字里"
        self.path_hint.setText(hint + "。")
        self.path_hint.show()
        self.graph.set_highlight_path([node.doc_id for node in path.nodes])

    def _filter_changed(self, checked: bool) -> None:
        self._only_same = bool(checked)
        item = self._items_by_id.get(self._selected_doc_id)
        if checked and item is not None and not getattr(item, "same_cluster", False):
            self._selected_doc_id = None
        self._rebuild_list()
        if self._selected_doc_id is None and self._cards:
            self._selected_doc_id = next(iter(self._cards))
            self._cards[self._selected_doc_id].set_active(True)
        self._update_path_panel()
        self._update_insight()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.graph.set_theme(theme)


class DocumentView(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.c = controller
        self._theme: Theme = controller.theme
        self._doc: Optional[DocModel] = None
        self._terms: Optional[list[str]] = None
        self._hits = None
        self._is_center = False
        self._tree_collapsed = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        bar = QFrame()
        bar.setObjectName("DocBar")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(24, 10, 24, 10)
        bar_lay.setSpacing(12)
        self.back_btn = QPushButton("← 返回")
        self.back_btn.setObjectName("LinkButton")
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(self.c.go_back_from_document)
        self.path = QLabel("")
        self.path.setObjectName("MonoFaint")
        self.path.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.center_badge = QLabel("当前推荐中心")
        self.center_badge.setObjectName("CenterBadge")
        self.freq_btn = QPushButton("查看词频")
        self.freq_btn.setObjectName("Ghost")
        self.freq_btn.setCursor(Qt.PointingHandCursor)
        self.freq_btn.setToolTip("查看这篇文档的词频")
        self.freq_btn.clicked.connect(self.c.open_freq_for_doc)
        bar_lay.addWidget(self.back_btn)
        bar_lay.addWidget(self.path, 1)
        bar_lay.addWidget(self.center_badge)
        bar_lay.addWidget(self.freq_btn)
        root.addWidget(bar)

        body = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 24, 24)
        body_lay.setSpacing(0)

        self.tree_panel = QFrame()
        self.tree_panel.setObjectName("DocTreePanel")
        self.tree_panel.setFixedWidth(280)
        tree_lay = QVBoxLayout(self.tree_panel)
        tree_lay.setContentsMargins(10, 10, 10, 10)
        tree_lay.setSpacing(6)
        tree_head = QHBoxLayout()
        tree_head.setContentsMargins(0, 0, 0, 0)
        tree_head.setSpacing(6)
        self.tree_title = QLabel("目录")
        self.tree_title.setObjectName("Kicker")
        self.tree_toggle = QPushButton("收起")
        self.tree_toggle.setObjectName("LinkButton")
        self.tree_toggle.setCursor(Qt.PointingHandCursor)
        self.tree_toggle.clicked.connect(self._toggle_tree)
        tree_head.addWidget(self.tree_title)
        tree_head.addStretch(1)
        tree_head.addWidget(self.tree_toggle)
        tree_lay.addLayout(tree_head)
        self.tree = DirectoryTree(self.c)
        self.tree.folder_selected.connect(self.c.set_current_folder)
        self.tree.folder_toggled.connect(self.c.toggle_folder)
        self.tree.doc_selected.connect(self.c.open_doc)
        self.tree.doc_activated.connect(self.c.open_doc)
        tree_lay.addWidget(self.tree, 1)
        tree_lay.addStretch(1)
        self._tree_layout = tree_lay
        tree_lay.setStretch(1, 1)
        tree_lay.setStretch(2, 0)
        body_lay.addWidget(self.tree_panel)

        reader = QWidget()
        reader_lay = QHBoxLayout(reader)
        reader_lay.setContentsMargins(24, 18, 0, 0)
        reader_lay.addStretch(1)
        self.text = QTextBrowser()
        self.text.setObjectName("DocText")
        self.text.setFrameShape(QFrame.NoFrame)
        self.text.setOpenExternalLinks(False)
        self.text.setMaximumWidth(900)
        self.text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.text.document().setDocumentMargin(0)
        self.text.setStyleSheet("QTextBrowser#DocText { padding: 0 32px; }")
        reader_lay.addWidget(self.text, 12)
        reader_lay.addStretch(1)
        body_lay.addWidget(reader, 1)
        root.addWidget(body, 1)

    def show_document(
        self,
        doc: DocModel,
        terms: Optional[list[str]],
        hits,
        is_center: bool,
    ) -> None:
        self._doc = doc
        self._terms = terms
        self._hits = hits
        self._is_center = is_center
        self.path.setText(doc.relative_path)
        self.center_badge.setVisible(is_center)
        self.tree.set_active_doc(doc.doc_id)
        self.tree.rebuild()
        self._render()

    def _render(self) -> None:
        doc = self._doc
        if doc is None:
            return
        title_spans = [hit.span for hit in (self._hits or []) if getattr(hit, "field", "") == "title"]
        body_spans = [hit.span for hit in (self._hits or []) if getattr(hit, "field", "") == "body"]
        self.text.setHtml(doc_html(doc, self._theme, title_spans, body_spans))
        cursor = QTextCursor(self.text.document())
        cursor.select(QTextCursor.Document)
        fmt = QTextBlockFormat()
        fmt.setLineHeight(180.0, QTextBlockFormat.ProportionalHeight.value)
        cursor.mergeBlockFormat(fmt)
        cursor.clearSelection()
        cursor.setPosition(0)
        self.text.setTextCursor(cursor)
        self.text.verticalScrollBar().setValue(0)

    def refresh_tree(self) -> None:
        self.tree.rebuild()

    def _toggle_tree(self) -> None:
        self._tree_collapsed = not self._tree_collapsed
        if self._tree_collapsed:
            self.tree_panel.setFixedWidth(44)
            self.tree_title.hide()
            self.tree.hide()
            self._tree_layout.setStretch(1, 0)
            self._tree_layout.setStretch(2, 1)
            self.tree_toggle.setText("目录")
        else:
            self.tree_panel.setFixedWidth(280)
            self.tree_title.show()
            self.tree.show()
            self._tree_layout.setStretch(1, 1)
            self._tree_layout.setStretch(2, 0)
            self.tree_toggle.setText("收起")

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self._render()
