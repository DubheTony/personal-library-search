"""三套皮肤：纸质档案 / 观察台 / 制图台。

所有颜色与字体集中在这里。标准控件由 build_qss() 的样式表驱动；
自绘控件（Logo、左侧功能轨、关系图、皮肤切换器）直接读取 Theme 字段。
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from string import Template


@dataclass(frozen=True)  # 按字段生成构造方法，记录一套界面皮肤的颜色和字体；字段不能重新赋值。
class Theme:
    key: str
    name: str
    cn: str
    note: str
    is_dark: bool
    radius: int

    serif: str
    sans: str
    mono: str
    kai: str

    bg: str
    topbar: str
    rail: str
    panel: str
    panel_alt: str
    card: str
    card_hover: str
    canvas: str

    text: str
    text_dim: str
    muted: str
    faint: str

    line: str
    line_soft: str
    accent: str
    accent_deep: str
    on_accent: str
    accent_soft: str

    signal: str
    signal_soft: str
    danger: str

    mark_bg: str
    mark_text: str

    grid: str
    ring: str
    axis: str
    edge_struct: str
    edge_rec: str
    node_fill: str
    node_stroke: str
    node_id: str
    node_label: str
    center_fill: str
    center_id: str
    center_label: str

    meter_d: str
    meter_c: str
    meter_k: str
    scroll: str
    shadow: str
    row_hover: str


def _endfield_theme(
    *,
    key: str,
    name: str,
    cn: str,
    note: str,
    is_dark: bool,
    radius: int,
    bg: str,
    topbar: str,
    rail: str,
    panel: str,
    panel_alt: str,
    card: str,
    card_hover: str,
    canvas: str,
    text: str,
    text_dim: str,
    muted: str,
    faint: str,
    line: str,
    line_soft: str,
    edge_struct: str,
    node_stroke: str,
    node_id: str,
    node_fill: str,
    node_label: str,
    meter_c: str,
    scroll: str,
    shadow: str,
    row_hover: str,
) -> Theme:
    """终末地风味的单一强调色：黄只做填充，文字和线用墨色。"""
    soft = "#FFFA00"
    accent = "#EDEDED" if is_dark else "#161616"
    accent_deep = "#FFFFFF" if is_dark else "#000000"
    on_accent = "#161616" if is_dark else "#FFFFFF"
    return Theme(
        key=key,
        name=name,
        cn=cn,
        note=note,
        is_dark=is_dark,
        radius=radius,
        serif="Microsoft YaHei",
        sans="Microsoft YaHei",
        mono="Saira",
        kai="Microsoft YaHei",
        bg=bg,
        topbar=topbar,
        rail=rail,
        panel=panel,
        panel_alt=panel_alt,
        card=card,
        card_hover=card_hover,
        canvas=canvas,
        text=text,
        text_dim=text_dim,
        muted=muted,
        faint=faint,
        line=line,
        line_soft=line_soft,
        accent=accent,
        accent_deep=accent_deep,
        on_accent=on_accent,
        accent_soft=soft,
        signal="#FFFA00",
        signal_soft=soft,
        danger=text,
        mark_bg="#FFFA00",
        mark_text="#161616",
        grid=line,
        ring=node_stroke,
        axis=line,
        edge_struct=edge_struct,
        edge_rec=text,
        node_fill=node_fill,
        node_stroke=node_stroke,
        node_id=node_id,
        node_label=node_label,
        center_fill="#FFFA00",
        center_id="#161616",
        center_label="#161616",
        meter_d=text,
        meter_c=meter_c,
        meter_k="#FFFA00",
        scroll=scroll,
        shadow=shadow,
        row_hover=row_hover,
    )


PAPER = _endfield_theme(
    key="paper",
    name="Paper Archive",
    cn="纸质档案",
    note="暖色、编辑排版、阅读优先",
    is_dark=False,
    radius=2,
    bg="#F3F1EA",
    topbar="#FFFEFA",
    rail="#EFECE3",
    panel="#FFFEFA",
    panel_alt="#F3F1EA",
    card="#FFFEFA",
    card_hover="#FFFFFF",
    canvas="#F3F1EA",
    text="#161616",
    text_dim="#2E2E2E",
    muted="#5C5C5C",
    faint="#6F6F6F",
    line="#DCD8CC",
    line_soft="#E8E4D9",
    edge_struct="#A8A294",
    node_stroke="#8C8578",
    node_id="#5C5C5C",
    node_fill="#FFFEFA",
    node_label="#161616",
    meter_c="#8C8578",
    scroll="#CFCABD",
    shadow="#000000",
    row_hover="#FFFFFF",
)

OBSERVATORY = _endfield_theme(
    key="observatory",
    name="Observatory",
    cn="观察台",
    note="深色仪器台、读数优先",
    is_dark=True,
    radius=2,
    bg="#191919",
    topbar="#1F1F1F",
    rail="#1F1F1F",
    panel="#222222",
    panel_alt="#262626",
    card="#222222",
    card_hover="#2A2A2A",
    canvas="#191919",
    text="#EDEDED",
    text_dim="#C9C9C9",
    muted="#A3A3A3",
    faint="#8C8C8C",
    line="#353535",
    line_soft="#2A2A2A",
    edge_struct="#4A4A4A",
    node_stroke="#5A5A5A",
    node_id="#A3A3A3",
    node_fill="#222222",
    node_label="#EDEDED",
    meter_c="#8C8C8C",
    scroll="#4A4A4A",
    shadow="#000000",
    row_hover="#2A2A2A",
)

DRAFTING = _endfield_theme(
    key="drafting",
    name="Drafting Table",
    cn="制图台",
    note="冷蓝制图、图谱常驻",
    is_dark=False,
    radius=0,
    bg="#F0F3F5",
    topbar="#FFFFFF",
    rail="#E8EDF0",
    panel="#FFFFFF",
    panel_alt="#F0F3F5",
    card="#FFFFFF",
    card_hover="#F7FAFB",
    canvas="#F0F3F5",
    text="#161616",
    text_dim="#2E2E2E",
    muted="#5C5C5C",
    faint="#6F6F6F",
    line="#D3DADF",
    line_soft="#E4EAEE",
    edge_struct="#9AA6AE",
    node_stroke="#84929C",
    node_id="#5C5C5C",
    node_fill="#FFFFFF",
    node_label="#161616",
    meter_c="#84929C",
    scroll="#C8D2D9",
    shadow="#000000",
    row_hover="#FFFFFF",
)

THEMES: dict[str, Theme] = {
    "paper": PAPER,
    "observatory": OBSERVATORY,
    "drafting": DRAFTING,
}
THEME_ORDER = ["paper", "observatory", "drafting"]

_FONTS_REGISTERED = False


def register_fonts() -> None:
    """把随包提供的 Saira 注册给 Qt；中文由 Microsoft YaHei 兜底。"""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    _FONTS_REGISTERED = True
    try:
        from PySide6.QtGui import QFontDatabase

        font_path = Path(__file__).resolve().parent / "assets" / "fonts" / "Saira.ttf"
        if font_path.exists():
            QFontDatabase.addApplicationFont(str(font_path))
    except Exception:
        pass

QSS_TEMPLATE = Template(
    """
* { outline: none; }
QWidget {
    font-family: "$sans";
    font-size: 13px;
    color: $text;
}
QMainWindow, QWidget#Root { background: $bg; }

/* top bar */
QFrame#TopBar { background: $topbar; border-bottom: 1px solid $line; }
QLabel#BrandTitle { font-family: "$mono"; font-size: 14px; font-weight: 600; color: $text; }
QLabel#BrandCn { font-family: "$serif"; font-size: 14px; font-weight: 600; color: $text_dim; }
QLabel#BrandSub { font-family: "$mono"; font-size: 11px; color: $faint; }
QFrame#TopSearch { background: $card; border: 1px solid $line; border-radius: $radius; }
QLabel#SearchPrefix { font-family: "$mono"; font-size: 11px; color: $muted; border-right: 1px solid $line_soft; padding: 0 9px 0 10px; }
QLineEdit#SearchInput { background: transparent; border: none; color: $text; font-size: 14px; selection-background-color: $accent_soft; selection-color: $text; }
QPushButton#SearchButton { background: $accent; color: $on_accent; border: none; border-radius: $radius; font-family: "$mono"; font-size: 11px; padding: 0 12px; }
QPushButton#SearchButton:hover { background: $signal; color: #161616; }
QLabel#TopStat { font-family: "$mono"; font-size: 12px; color: $muted; }
QFrame#ZoomBar { background: $card; border: 1px solid $line; border-radius: $radius; }
QPushButton#ZoomButton { background: transparent; border: none; color: $muted; font-family: "$mono"; font-size: 14px; padding: 0; }
QPushButton#ZoomButton:hover { color: $text; background: $accent_soft; }
QPushButton#ZoomValue { background: transparent; border: none; color: $text_dim; font-family: "$mono"; font-size: 11px; padding: 0; }
QPushButton#ZoomValue:hover { color: $accent; }
QPushButton#IssueButton { border: none; background: transparent; color: $danger; font-family: "$mono"; font-size: 12px; padding: 1px 0; }
QPushButton#IssueButton:hover { color: $text; }
QFrame#VLine { background: $line; border: none; }

/* rail */
QFrame#Rail { background: $rail; border-right: 1px solid $line; }
QLabel#RailFoot { font-family: "$mono"; font-size: 11px; color: $faint; }

/* panel */
QFrame#Panel { background: $panel; border-right: 1px solid $line; }
QFrame#PanelHead { background: $panel_alt; border-bottom: 1px solid $line; }
QLabel#PanelTitle { font-family: "$mono"; font-size: 11px; color: $text_dim; }
QLabel#PanelHint { font-family: "$mono"; font-size: 11px; color: $faint; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QLabel#SectionTitle { font-family: "$serif"; font-size: 15px; font-weight: 600; color: $text; }
QLabel#Kicker { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#Note { font-size: 12px; color: $muted; background: transparent; border: none; }
QLabel#MonoMuted { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#MonoFaint { font-family: "$mono"; font-size: 11px; color: $faint; }

/* cards */
QFrame#ResultCard, QFrame#RecCard, QFrame#DocRow {
    background: transparent;
    border: none;
    border-left: 2px solid transparent;
    border-bottom: 1px solid $line_soft;
    border-radius: 0px;
}
QFrame#ResultCard[hovered="true"], QFrame#RecCard[hovered="true"], QFrame#DocRow[hovered="true"] {
    background: $card_hover;
}
QFrame#ResultCard[active="true"] {
    background: $signal_soft;
    border-left-color: $accent;
}
QFrame#TreeRow {
    background: transparent;
    border-left: 2px solid transparent;
    border-radius: 0px;
}
QFrame#TreeRow[hovered="true"] { background: $row_hover; }
QFrame#TreeRow[kind="folder"][active="true"] { background: $accent_soft; border-left-color: $accent; }
QFrame#TreeRow[kind="doc"][active="true"] { background: $signal_soft; }
QFrame#CenterCard { background: $panel_alt; border: 1px solid $line; border-left: 3px solid $accent; border-radius: $radius; }
QFrame#Notice { background: $signal_soft; border: none; border-radius: $radius; }
QFrame#NoticeBar { background: $signal; border: none; }
QFrame#TimingCell { background: $card; border: 1px solid $line; border-radius: $radius; }
QFrame#TimingCell[active="true"] { background: $accent_soft; border-color: $accent; }
QFrame#TreeScroll { background: transparent; border: none; border-bottom: 1px solid $line; }

QLabel#RowTitle { font-family: "$serif"; font-size: 14px; font-weight: 600; color: $text; }
QLabel#RowPath { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#Snippet { font-size: 12px; color: $muted; }
QLabel#Reason { font-size: 12px; color: $muted; }
QLabel#HitBadge { font-family: "$mono"; font-size: 11px; color: $muted; border: 1px solid $line; padding: 1px 4px; }
QLabel#RecTotal { font-family: "$mono"; font-size: 16px; color: $accent; }
QLabel#ScoreKey { font-family: "$kai"; font-size: 12px; color: $faint; }
QLabel#Chips { font-size: 11px; color: $text_dim; }
QLabel#TimingLabel { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#TimingValue { font-family: "$mono"; font-size: 14px; color: $text_dim; }
QFrame#TimingCell[active="true"] QLabel#TimingValue { color: $accent; }
QLabel#TimingUnit { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#ScopeName { font-size: 12px; color: $muted; }
QLabel#FreqFoot { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#FreqOK { font-family: "$mono"; font-size: 11px; color: $text; }
QLabel#AlgoName { font-family: "$mono"; font-size: 11px; color: $muted; }

/* tree */
QLabel#TreeName { font-size: 13px; color: $text_dim; }
QLabel#TreeCount { font-family: "$mono"; font-size: 11px; color: $faint; }
QFrame#TreeRow[kind="folder"] QLabel#TreeName { font-weight: 600; }
QFrame#TreeRow[kind="folder"][active="true"] QLabel#TreeName { color: $accent_deep; }
QFrame#TreeRow[kind="doc"][active="true"] QLabel#TreeName { color: $text; }
QLabel#Dot { font-family: "$mono"; font-size: 12px; color: $faint; }
QToolButton#Caret { background: transparent; border: none; color: $faint; font-family: "$mono"; font-size: 11px; padding: 0; }
QToolButton#Caret:hover { color: $text; }

/* segments */
QPushButton#Segment {
    background: transparent;
    border: 1px solid $line;
    border-radius: $radius;
    color: $muted;
    font-family: "$mono";
    font-size: 11px;
    padding: 5px 8px;
}
QPushButton#Segment:hover { border-color: $accent; color: $text; }
QPushButton#Segment:checked { background: $accent; border-color: $accent; color: $on_accent; }
QPushButton#Ghost { background: transparent; border: none; color: $muted; font-family: "$mono"; font-size: 11px; padding: 3px 0; }
QPushButton#Ghost:hover { color: $text; }
QPushButton#Primary { background: transparent; border: none; color: $accent; font-family: "$mono"; font-size: 11px; padding: 3px 0; }
QPushButton#Primary:hover { color: $accent_deep; }
QPushButton#CloseButton { background: transparent; border: none; color: $muted; font-family: "$mono"; font-size: 15px; }
QPushButton#CloseButton:hover { background: $line_soft; color: $text; }

/* empty */
QLabel#EmptyGlyph { font-family: "$mono"; font-size: 28px; color: $line; }
QLabel#EmptyTitle { font-size: 13px; color: $muted; }
QLabel#EmptyHint { font-size: 12px; color: $faint; }

/* bars / meters */
QProgressBar { background: $line_soft; border: none; border-radius: 2px; }
QProgressBar::chunk { background: $accent; border-radius: 2px; }
QProgressBar#BarHot::chunk { background: $signal; }
QProgressBar#Bar::chunk { background: $text_dim; }
QProgressBar#MeterD::chunk { background: $meter_d; }
QProgressBar#MeterC::chunk { background: $meter_c; }
QProgressBar#MeterK::chunk { background: $meter_k; }

/* canvas */
QWidget#CanvasArea { background: $canvas; }
QFrame#MapHead { background: transparent; border-bottom: 1px solid $line; }
QLabel#MapKicker { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#MapTitle { font-family: "$serif"; font-size: 19px; font-weight: 600; color: $text; }
QLabel#MapTitleEn { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#MapCenter { font-size: 12px; color: $muted; }
QFrame#KickLine { background: $accent; border: none; }
QFrame#StatsBox { background: $card; border: 1px solid $line; border-radius: $radius; }
QFrame#StatCell { background: transparent; border-right: 1px solid $line_soft; }
QLabel#StatLabel { font-family: "$mono"; font-size: 11px; color: $faint; }
QLabel#StatValue { font-family: "$mono"; font-size: 14px; color: $text; }
QLabel#StatValueHot { font-family: "$mono"; font-size: 14px; color: $text; }

/* doc panel */
QFrame#DocPanel { background: $panel; border-left: 1px solid $line; }
QFrame#DocHead { background: $panel_alt; border-bottom: 1px solid $line; }
QLabel#DocLabel { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#DocLabelStrong { font-family: "$mono"; font-size: 11px; color: $text; }
QLabel#CenterBadge { font-family: "$mono"; font-size: 11px; color: $accent; }
QTextBrowser#DocText {
    background: $panel;
    border: none;
    color: $text;
    selection-background-color: $accent_soft;
    selection-color: $text;
}
QTextBrowser#DocText QScrollBar:vertical { background: transparent; }

/* status */
QFrame#StatusBar { background: $panel_alt; border-top: 1px solid $line; }
QLabel#StatusText { font-family: "$mono"; font-size: 11px; color: $faint; }

/* issue */
QFrame#IssuePopup { background: $panel; border: 1px solid $line; }
QLabel#IssueTitle { font-family: "$mono"; font-size: 11px; color: $text_dim; }
QLabel#IssueFile { font-family: "$mono"; font-size: 12px; color: $accent; }
QLabel#IssueText { font-size: 12px; color: $muted; }

/* scrollbars / tooltips */
QScrollBar:vertical { background: transparent; width: 9px; margin: 0; }
QScrollBar::handle:vertical { background: $scroll; min-height: 22px; border-radius: 4px; }
QScrollBar::handle:vertical:hover { background: $muted; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 9px; }
QScrollBar::handle:horizontal { background: $scroll; min-width: 22px; border-radius: 4px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QToolTip { background: $card; color: $text; border: 1px solid $line; padding: 4px 6px; font-size: 12px; }

/* workspace views */
QFrame#ViewHead { background: transparent; border-bottom: 1px solid $line; }
QLabel#ViewTitle { font-family: "$serif"; font-size: 20px; font-weight: 600; color: $text; }
QLabel#ViewSub { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#DemoBadge { font-family: "$mono"; font-size: 10px; color: $accent; border: 1px solid $accent; border-radius: $radius; padding: 1px 6px; }
QPushButton#LinkButton { background: transparent; border: none; color: $accent; font-family: "$mono"; font-size: 11px; padding: 2px 0; }
QPushButton#LinkButton:hover { color: $accent_deep; }
QFrame#AlgoCard, QFrame#Card { background: $card; border: 1px solid $line; border-radius: $radius; }
QLabel#AlgoTitle { font-family: "$mono"; font-size: 11px; color: $text_dim; }
QLabel#AlgoLine { font-family: "$mono"; font-size: 10px; color: $muted; }
QLabel#AlgoStep { font-family: "$mono"; font-size: 10px; color: $text_dim; }
QFrame#DocBar { background: $panel_alt; border-bottom: 1px solid $line; }
QFrame#RecCard[active="true"] { background: $card_hover; border-left: 2px solid $accent; }
QLabel#ClusterBadge { font-family: "$mono"; font-size: 10px; color: $muted; border: 1px solid $line; border-radius: $radius; padding: 1px 5px; }
QLabel#PathChain { font-size: 11px; color: $text_dim; }
QCheckBox#FilterCheck { font-size: 11px; color: $muted; spacing: 4px; }
QFrame#DocTreePanel { background: $panel_alt; border-right: 1px solid $line; }
QLabel#PreviewTitle { font-family: "$serif"; font-size: 21px; font-weight: 600; color: $text; }
QLabel#StatNumber { font-family: "$mono"; font-size: 26px; color: $accent; }
QLabel#StatNumberAlt { font-family: "$mono"; font-size: 26px; color: $text; }
QLabel#StatLabel { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#BlockMeta { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#PreviewPath { font-family: "$mono"; font-size: 11px; color: $muted; }
QLabel#PreviewMeta { font-family: "$mono"; font-size: 11px; color: $muted; }
QTextBrowser#PreviewText { background: transparent; border: none; color: $text_dim; }
QFrame#TreeRow[active="true"] QLabel { color: #161616; }
QFrame#ResultCard[active="true"] QLabel { color: #161616; }
QFrame#ResultCard[active="true"] QPushButton, QFrame#ResultCard[active="true"] QPushButton:hover { color: #161616; }
QFrame#TimingCell[active="true"] QLabel { color: #161616; }
QFrame#Notice QLabel { color: #161616; }
QLineEdit#SearchInput { selection-color: #161616; }
QPushButton#ZoomButton:hover { color: #161616; }
QPushButton#FreqSegment {
    background: transparent;
    border: 1px solid $line;
    border-radius: $radius;
    color: $muted;
    font-family: "$mono";
    font-size: 12px;
    padding: 7px 13px;
}
QPushButton#FreqSegment:hover { border-color: $accent; color: $text; }
QPushButton#FreqSegment:checked {
    background: $accent;
    border-color: $accent;
    color: $on_accent;
}
QProgressBar#BarHot { border: 1px solid #161616; }
QProgressBar#BarHot::chunk { background: $signal; }

/* 目录概览：更大的元信息、明显的高亮垫线、统计格 */
QLabel#PreviewTitle { font-size: 24px; }
QLabel#PreviewPath {
    font-size: 13px;
    color: $text_dim;
    padding: 0 0 3px 0;
    border: none;
    background: transparent;
}
QLabel#PreviewMeta {
    font-size: 13px;
    color: $text_dim;
    padding: 0 0 3px 0;
    border: none;
    background: transparent;
}
QFrame#DashCell {
    background: $panel_alt;
    border: 1px solid $line_soft;
    border-left: 2px solid $signal;
    border-radius: $radius;
}
QLabel#DashValue { font-family: "$mono"; font-size: 17px; color: $text; }
QLabel#DashLabel { font-family: "$mono"; font-size: 9px; color: $muted; }
QPushButton#BigPrimary {
    background: $accent;
    color: $on_accent;
    border: 1px solid $accent;
    border-radius: $radius;
    font-family: "$mono";
    font-size: 12px;
    padding: 0 18px;
}
QPushButton#BigPrimary:hover { background: $signal; color: #161616; border-color: $signal; }
QPushButton#BigGhost {
    background: transparent;
    color: $text;
    border: 1px solid $line;
    border-radius: $radius;
    font-family: "$mono";
    font-size: 12px;
    padding: 0 16px;
}
QPushButton#BigGhost:hover { background: $signal; color: #161616; border-color: $signal; }

/* 左上角资料卡 */
QWidget#ProfileChip { background: transparent; border: 1px solid transparent; border-radius: $radius; }
QWidget#ProfileChip:hover { background: $card_hover; border-color: $line; }
QDialog#ProfileDialog { background: $panel; }
QLineEdit#ProfileName {
    background: $card;
    border: 1px solid $line;
    border-radius: $radius;
    color: $text;
    font-size: 14px;
    padding: 7px 9px;
}
QLineEdit#ProfileName:focus { border-color: $accent; }
QLabel#ProfileCounter { font-family: "$mono"; font-size: 10px; color: $muted; }
QLabel#ProfileError { font-size: 11px; color: $text; }

/* 推荐卡：标题 + 正文摘要 + 右侧标签 */
QFrame#RecCard {
    background: $card;
    border: 1px solid $line_soft;
    border-left: 3px solid transparent;
    border-radius: $radius;
    margin: 1px 0;
}
QFrame#RecCard[hovered="true"] { background: $card_hover; border-color: $line; }
QFrame#RecCard[active="true"] {
    background: $card_hover;
    border-color: $accent;
    border-left: 3px solid $signal;
}
QLabel#RecTitle { font-family: "$serif"; font-size: 15px; font-weight: 600; color: $text; }
QLabel#RecSnippet { font-size: 12px; color: $text_dim; }
QLabel#RecTag {
    font-family: "$mono";
    font-size: 9px;
    color: $text_dim;
    border: 1px solid $line;
    border-radius: $radius;
    padding: 1px 5px;
}
QLabel#RecTagHot {
    font-family: "$mono";
    font-size: 9px;
    color: #161616;
    background: $signal;
    border: 1px solid #161616;
    border-radius: $radius;
    padding: 1px 5px;
}
QPushButton#CardOpen {
    background: transparent;
    border: none;
    color: $accent;
    font-family: "$mono";
    font-size: 10px;
    padding: 2px 0;
}
QPushButton#CardOpen:hover { color: $signal; }

/* 推荐右侧线索：和目录概览同一套块面 */
QPushButton#GraphToggle {
    background: $card;
    border: 1px solid $line;
    border-radius: $radius;
    color: $text_dim;
    font-family: "$mono";
    font-size: 10px;
    padding: 3px 10px;
}
QPushButton#GraphToggle:hover {
    background: $signal;
    border-color: #161616;
    color: #161616;
}
QLabel#InsightCenter { font-family: "$mono"; font-size: 10px; color: $muted; }
QFrame#InsightBlock {
    background: $panel_alt;
    border: 1px solid $line_soft;
    border-radius: $radius;
}
QLabel#InsightTitle { font-family: "$serif"; font-size: 16px; font-weight: 600; color: $text; }
QLabel#InsightPath { font-family: "$mono"; font-size: 10px; color: $faint; }
QLabel#InsightMeta { font-family: "$mono"; font-size: 10px; color: $muted; }
QLabel#InsetChip {
    font-family: "$mono";
    font-size: 9px;
    color: $text_dim;
    border: 1px solid $line;
    border-radius: $radius;
    padding: 1px 5px;
}
QPushButton#InsightAction {
    background: $accent;
    color: $on_accent;
    border: 1px solid $accent;
    border-radius: $radius;
    font-family: "$mono";
    font-size: 11px;
    padding: 6px 12px;
}
QPushButton#InsightAction:hover { background: $signal; color: #161616; border-color: $signal; }
QFrame#InsightStat {
    background: $card;
    border: 1px solid $line_soft;
    border-left: 2px solid $signal;
    border-radius: $radius;
}
QLabel#InsightStatValue { font-family: "$mono"; font-size: 15px; color: $text; }
QLabel#InsightStatLabel { font-family: "$mono"; font-size: 9px; color: $muted; }
QFrame#WhyBox { background: $card; border: 1px solid $line_soft; border-radius: $radius; }
QLabel#WhyText { font-size: 11px; color: $text_dim; }
QLabel#WhyMeta { font-family: "$mono"; font-size: 10px; color: $muted; }
QLabel#WhyReason { font-size: 11px; color: $text_dim; }
QLabel#InsightSnippet { font-size: 12px; color: $text_dim; }
    """
)


def build_qss(theme: Theme) -> str:
    return QSS_TEMPLATE.substitute(
        sans=theme.sans,
        serif=theme.serif,
        mono=theme.mono,
        kai=theme.kai,
        radius=str(theme.radius),
        bg=theme.bg,
        topbar=theme.topbar,
        rail=theme.rail,
        panel=theme.panel,
        panel_alt=theme.panel_alt,
        card=theme.card,
        card_hover=theme.card_hover,
        canvas=theme.canvas,
        text=theme.text,
        text_dim=theme.text_dim,
        muted=theme.muted,
        faint=theme.faint,
        line=theme.line,
        line_soft=theme.line_soft,
        accent=theme.accent,
        accent_deep=theme.accent_deep,
        on_accent=theme.on_accent,
        accent_soft=theme.accent_soft,
        signal=theme.signal,
        signal_soft=theme.signal_soft,
        danger=theme.danger,
        mark_bg=theme.mark_bg,
        mark_text=theme.mark_text,
        grid=theme.grid,
        ring=theme.ring,
        axis=theme.axis,
        edge_struct=theme.edge_struct,
        edge_rec=theme.edge_rec,
        node_fill=theme.node_fill,
        node_stroke=theme.node_stroke,
        node_id=theme.node_id,
        node_label=theme.node_label,
        center_fill=theme.center_fill,
        center_id=theme.center_id,
        center_label=theme.center_label,
        meter_d=theme.meter_d,
        meter_c=theme.meter_c,
        meter_k=theme.meter_k,
        scroll=theme.scroll,
        shadow=theme.shadow,
        row_hover=theme.row_hover,
    )
