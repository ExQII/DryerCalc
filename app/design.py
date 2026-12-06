"""Оформление DryerCalc: современный тёплый минимализм.

Чистый, воздушный интерфейс. Много свободного пространства, мягкие скругления,
спокойные поверхности и чёткая иерархия. Смысловые цвета сохранены:
  * золото — главное действие и выбранное;
  * сталь — данные и фокус;
  * зелёный — всё в порядке;
  * ржавчина — предупреждения.
Шрифты: Segoe UI + Bahnschrift (или ближайшие).
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, fields
from typing import Dict, Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QApplication

MODES = ("system", "light", "dark")
MODE_NAMES = {"system": "Как в Windows", "light": "Светлое", "dark": "Тёмное (ночная смена)"}


@dataclass(frozen=True)
class Tokens:
    dark: bool
    paper: str
    paper2: str
    surface: str
    surface2: str
    field: str
    line: str
    line_soft: str
    line_strong: str
    ink: str
    ink2: str
    muted: str
    accent: str
    accent_hover: str
    accent_edge: str
    accent_ink: str
    accent_deep: str
    accent_tint: str
    steel: str
    steel_tint: str
    good: str
    good_tint: str
    good_ink: str
    rust: str
    rust_tint: str
    rust_ink: str
    amber_ink: str
    hover: str
    pressed: str
    scroll: str
    scroll_hover: str
    glass: str
    glass_hi: str
    glass_lo: str
    shadow: str
    glow: str
    series1: str
    series2: str
    target: str
    ref: str


LIGHT = Tokens(
    dark=False,
    paper="#F7F6F3", paper2="#F0EEE9",
    surface="#FFFFFF", surface2="#F8F7F4", field="#FFFFFF",
    line="#E8E4DC", line_soft="#F2F0EB", line_strong="#D4CFC5",
    ink="#1C1917", ink2="#57534E", muted="#5C5752",
    accent="#9A3412", accent_hover="#B45309", accent_edge="#7C2D12", accent_ink="#FFFFFF", accent_deep="#9A3412",
    accent_tint="#FEF3C7",
    steel="#2563EB", steel_tint="#EFF6FF",
    good="#16A34A", good_tint="#F0FDF4", good_ink="#14532D",
    rust="#B91C1C", rust_tint="#FEF2F2", rust_ink="#7F1D1D", amber_ink="#92400E",
    hover="#F5F4F1", pressed="#EDEBE6", scroll="#D6D3D1", scroll_hover="#A8A29E",
    glass="rgba(255, 255, 255, 180)", glass_hi="rgba(255, 255, 255, 240)", glass_lo="rgba(28, 25, 23, 20)",
    shadow="rgba(28, 25, 23, 30)", glow="rgba(217, 119, 6, 18)",
    series1="#2563EB", series2="#DB2777", target="#D97706", ref="#A8A29E",
)

DARK = Tokens(
    dark=True,
    paper="#0C0A09", paper2="#1C1917",
    surface="#1C1917", surface2="#292524", field="#292524",
    line="#44403C", line_soft="#292524", line_strong="#57534E",
    ink="#FAFAF9", ink2="#D6D3D1", muted="#A8A29E",
    accent="#F59E0B", accent_hover="#FBBF24", accent_edge="#D97706", accent_ink="#1C1917", accent_deep="#FBBF24",
    accent_tint="#451A03",
    steel="#60A5FA", steel_tint="#1E3A8A",
    good="#4ADE80", good_tint="#14532D", good_ink="#BBF7D0",
    rust="#F87171", rust_tint="#7F1D1D", rust_ink="#FECACA", amber_ink="#FDE68A",
    hover="#292524", pressed="#44403C", scroll="#57534E", scroll_hover="#78716C",
    glass="rgba(28, 25, 23, 160)", glass_hi="rgba(255, 255, 255, 30)", glass_lo="rgba(0, 0, 0, 80)",
    shadow="rgba(0, 0, 0, 120)", glow="rgba(245, 158, 11, 16)",
    series1="#60A5FA", series2="#F472B6", target="#F59E0B", ref="#A8A29E",
)

_state: Dict = {"tokens": None, "mode": "system", "ui": None, "num": None, "num_weight": 600, "base_pt": None,
                "cache": None}


def qcolor(spec: str) -> QColor:
    s = spec.strip()
    if s.startswith("rgba"):
        r, g, b, a = (int(float(x)) for x in s[s.index("(") + 1:s.index(")")].split(","))
        return QColor(r, g, b, a)
    return QColor(s)


def tokens() -> Tokens:
    return _state["tokens"] or LIGHT


def window_palette(widget=None) -> QPalette:
    app = QApplication.instance()
    try:
        if widget is not None:
            top = widget.window()
            pal = top.palette() if top is not None else widget.palette()
            if pal.color(QPalette.Window).alpha() == 255:
                return pal
    except Exception:
        pass
    return app.palette() if app is not None else QPalette()


def tokens_for(widget) -> Tokens:
    return DARK if window_palette(widget).color(QPalette.Window).lightness() < 128 else LIGHT


def tint_color(t: Tokens, kind: Optional[str]) -> Optional[str]:
    return {"gold": t.accent, "green": t.good, "steel": t.steel, "rust": t.rust}.get(kind or "")


def mode() -> str:
    return _state["mode"]


def system_dark() -> bool:
    app = QGuiApplication.instance()
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:
        return app.palette().color(QPalette.Window).lightness() < 128 if app else False


def _pick(families, wanted):
    have = {f.lower(): f for f in families}
    for w in wanted:
        if w.lower() in have:
            return have[w.lower()]
    return None


def fonts() -> Dict:
    if _state["ui"] is None:
        fams = QFontDatabase.families()
        _state["ui"] = _pick(fams, ["Segoe UI", "Inter", "Noto Sans", "DejaVu Sans"]) or QApplication.font().family()
        semi = _pick(fams, ["Bahnschrift SemiBold"])
        if semi:
            _state["num"], _state["num_weight"] = semi, 400
        else:
            _state["num"] = _pick(fams, ["Bahnschrift", "Inter Display", "Segoe UI Semibold", "Segoe UI", "Inter",
                                         "DejaVu Sans"]) or _state["ui"]
            _state["num_weight"] = 400 if _state["num"].lower().endswith("semibold") else 600
    return {"ui": _state["ui"], "num": _state["num"], "num_weight": _state["num_weight"]}


def num_font(pt: float, bold: bool = True) -> QFont:
    f = fonts()
    font = QFont(f["num"])
    font.setPointSizeF(pt)
    if bold and f["num_weight"] >= 600:
        font.setWeight(QFont.DemiBold)
    return font


def _cache_dir() -> str:
    if _state["cache"] is None:
        d = os.path.join(tempfile.gettempdir(), "DryerCalc_ui")
        os.makedirs(d, exist_ok=True)
        _state["cache"] = d
    return _state["cache"]


def _draw_png(name: str, color: str, painter_fn, size: int = 24) -> str:
    path = os.path.join(_cache_dir(), f"{name}_{color.strip('#').replace(' ', '').replace(',', '_')}.png")
    if not os.path.exists(path):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        pen = QPen(qcolor(color), size / 9.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        painter_fn(p, size)
        p.end()
        pm.save(path, "PNG")
    return path.replace("\\", "/")


def _chev_down(p: QPainter, s: int) -> None:
    path = QPainterPath(QPointF(s * 0.25, s * 0.38))
    path.lineTo(s * 0.5, s * 0.63)
    path.lineTo(s * 0.75, s * 0.38)
    p.drawPath(path)


def _chev_up(p: QPainter, s: int) -> None:
    path = QPainterPath(QPointF(s * 0.25, s * 0.62))
    path.lineTo(s * 0.5, s * 0.37)
    path.lineTo(s * 0.75, s * 0.62)
    p.drawPath(path)


def _check(p: QPainter, s: int) -> None:
    pen = p.pen()
    pen.setWidthF(s / 7.0)
    p.setPen(pen)
    path = QPainterPath(QPointF(s * 0.24, s * 0.52))
    path.lineTo(s * 0.43, s * 0.70)
    path.lineTo(s * 0.77, s * 0.32)
    p.drawPath(path)


def _dot(p: QPainter, s: int) -> None:
    p.setBrush(p.pen().color())
    p.drawEllipse(QRectF(s * 0.32, s * 0.32, s * 0.36, s * 0.36))


def palette(t: Tokens) -> QPalette:
    pal = QPalette()
    roles = {
        QPalette.Window: t.paper, QPalette.WindowText: t.ink, QPalette.Base: t.field, QPalette.AlternateBase: t.surface2,
        QPalette.Text: t.ink, QPalette.Button: t.surface, QPalette.ButtonText: t.ink, QPalette.Highlight: t.accent_tint,
        QPalette.HighlightedText: t.ink, QPalette.ToolTipBase: t.ink, QPalette.ToolTipText: t.paper,
        QPalette.PlaceholderText: t.muted, QPalette.Link: t.steel, QPalette.BrightText: t.rust,
        QPalette.Light: t.surface, QPalette.Midlight: t.line_soft, QPalette.Mid: t.line, QPalette.Dark: t.line_strong,
        QPalette.Shadow: t.line_strong,
    }
    for group in (QPalette.Active, QPalette.Inactive):
        for role, c in roles.items():
            pal.setColor(group, role, QColor(c))
    for role, c in roles.items():
        pal.setColor(QPalette.Disabled, role, QColor(c))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(t.muted))
    pal.setColor(QPalette.Disabled, QPalette.Base, QColor(t.surface2))
    pal.setColor(QPalette.Disabled, QPalette.Button, QColor(t.surface2))
    return pal


def stylesheet(t: Tokens, base_pt: float) -> str:
    f = fonts()
    up = _draw_png("chev_up", t.ink2, _chev_up)
    down = _draw_png("chev_down", t.ink2, _chev_down)
    up_dis = _draw_png("chev_up", t.line_strong, _chev_up)
    down_dis = _draw_png("chev_down", t.line_strong, _chev_down)
    check = _draw_png("check", t.accent_ink, _check)
    radio = _draw_png("dot", t.accent_ink, _dot)
    num = f'font-family: "{f["num"]}"; font-weight: {f["num_weight"]};'
    return f"""
QWidget {{ color: {t.ink}; }}
QMainWindow, QDialog, QMessageBox {{ background: {t.paper}; }}
QLabel {{ background: transparent; }}
QToolTip {{ color: {t.paper}; background: {t.ink}; border: none; padding: 8px 10px; border-radius: 8px; }}
QStatusBar {{ background: transparent; color: {t.muted}; }}
QStatusBar::item {{ border: none; }}
QStackedWidget, QSplitter, QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget, QScrollArea > QWidget > QWidget {{ background: transparent; }}
QSplitter::handle {{ background: transparent; }}
QSplitter::handle:hover {{ background: {t.line}; }}

/* Карточки — мягкие, с лёгкой границей */
QGroupBox {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 16px;
            margin-top: 1.6em; padding: 14px 14px 12px 14px; }}
QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 8px; top: 0px;
                   padding: 0 4px; color: {t.ink2}; font-weight: 600; }}

/* Кнопки */
QPushButton {{ background: {t.surface}; color: {t.ink}; border: 1px solid {t.line}; border-radius: 10px;
              padding: 7px 16px; min-height: 20px; }}
QPushButton:hover {{ background: {t.hover}; border-color: {t.line_strong}; }}
QPushButton:pressed {{ background: {t.pressed}; }}
QPushButton:focus {{ border-color: {t.steel}; }}
QPushButton:disabled {{ color: {t.muted}; background: {t.surface2}; border-color: {t.line_soft}; }}
QPushButton[role="primary"] {{ background: {t.accent}; color: {t.accent_ink}; border: 1px solid {t.accent_edge};
                              font-weight: 600; }}
QPushButton[role="primary"]:hover {{ background: {t.accent_hover}; }}
QPushButton[role="primary"]:pressed {{ background: {t.accent_edge}; }}
QPushButton[role="primary"]:focus {{ border: 1px solid {t.steel}; }}
QPushButton[role="ghost"] {{ background: transparent; border: 1px solid transparent; color: {t.ink2}; }}
QPushButton[role="ghost"]:hover {{ background: {t.hover}; color: {t.ink}; }}
QPushButton[role="danger"] {{ color: {t.rust}; }}
QPushButton[menu="true"] {{ padding-right: 28px; }}
QPushButton::menu-indicator {{ image: url("{down}"); width: 10px; height: 10px; subcontrol-origin: padding;
    subcontrol-position: center right; right: 10px; }}
QAbstractScrollArea::corner {{ background: transparent; border: none; }}
QToolButton {{ background: transparent; border: none; color: {t.ink2}; font-weight: 600; padding: 4px 6px;
              border-radius: 8px; }}
QToolButton:hover {{ color: {t.ink}; background: {t.hover}; }}

/* Поля ввода */
QLineEdit, QAbstractSpinBox, QComboBox {{ background: {t.field}; color: {t.ink}; border: 1px solid {t.line};
    border-radius: 10px; padding: 5px 10px; min-height: 22px; selection-background-color: {t.accent_tint};
    selection-color: {t.ink}; }}
QPlainTextEdit, QTextEdit, QTextBrowser {{ background: {t.field}; color: {t.ink}; border: 1px solid {t.line};
    border-radius: 12px; padding: 8px; selection-background-color: {t.accent_tint}; selection-color: {t.ink}; }}
QLineEdit:hover, QAbstractSpinBox:hover, QComboBox:hover {{ border-color: {t.line_strong}; }}
QLineEdit:focus, QAbstractSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus, QTextEdit:focus {{
    border: 1px solid {t.steel}; }}
QLineEdit:disabled, QAbstractSpinBox:disabled, QComboBox:disabled {{ background: {t.surface2}; color: {t.muted};
    border-color: {t.line_soft}; }}
QAbstractSpinBox {{ padding-right: 22px; }}
QAbstractSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 20px;
    border: none; background: transparent; margin: 2px 3px 0 0; border-radius: 4px; }}
QAbstractSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 20px;
    border: none; background: transparent; margin: 0 3px 2px 0; border-radius: 4px; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: {t.hover}; }}
QAbstractSpinBox::up-arrow {{ image: url("{up}"); width: 9px; height: 9px; }}
QAbstractSpinBox::down-arrow {{ image: url("{down}"); width: 9px; height: 9px; }}
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::up-arrow:off {{ image: url("{up_dis}"); }}
QAbstractSpinBox::down-arrow:disabled, QAbstractSpinBox::down-arrow:off {{ image: url("{down_dis}"); }}
QComboBox {{ padding-right: 26px; }}
QComboBox::drop-down, QDateTimeEdit::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right;
    width: 24px; border: none; background: transparent; }}
QComboBox::down-arrow, QDateTimeEdit::down-arrow {{ image: url("{down}"); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: {t.field}; border: 1px solid {t.line}; padding: 6px; outline: 0;
    selection-background-color: {t.accent_tint}; selection-color: {t.ink}; border-radius: 10px; }}

/* Чекбоксы и радио */
QCheckBox, QRadioButton {{ spacing: 8px; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 18px; height: 18px; }}
QCheckBox::indicator {{ border: 1px solid {t.line_strong}; border-radius: 5px; background: {t.field}; }}
QCheckBox::indicator:hover {{ border-color: {t.steel}; }}
QCheckBox::indicator:checked {{ background: {t.accent}; border-color: {t.accent_edge}; image: url("{check}"); }}
QRadioButton::indicator {{ border: 1px solid {t.line_strong}; border-radius: 9px; background: {t.field}; }}
QRadioButton::indicator:hover {{ border-color: {t.steel}; }}
QRadioButton::indicator:checked {{ background: {t.accent}; border-color: {t.accent_edge}; image: url("{radio}"); }}

/* Таблицы */
QTableWidget, QTableView {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 12px;
    gridline-color: {t.line_soft}; selection-background-color: {t.accent_tint}; selection-color: {t.ink}; }}
QHeaderView::section {{ background: {t.surface2}; color: {t.ink2}; border: none; border-bottom: 1px solid {t.line};
    padding: 8px 10px; font-weight: 600; }}
QTableWidget::item {{ padding: 6px 8px; }}

/* Прогресс и слайдеры — минимально */
QProgressBar {{ background: {t.surface2}; border: none; border-radius: 6px; text-align: center; }}
QProgressBar::chunk {{ background: {t.accent}; border-radius: 6px; }}

/* Плитки и специальные */
QFrame#tile {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 16px; }}
QLabel[role="tileTitle"] {{ color: {t.muted}; font-size: {base_pt * 0.9}pt; }}
QLabel[role="tileValue"] {{ {num} font-size: {base_pt * 2.2}pt; color: {t.ink}; }}
QLabel[role="tileSub"] {{ color: {t.ink2}; }}
QLabel[role="muted"] {{ color: {t.muted}; }}
QLabel[role="error"] {{ color: {t.rust}; }}
QLabel[role="summary"] {{ background: {t.steel_tint}; color: {t.ink}; border-radius: 10px; padding: 8px 12px; }}

/* Навигация */
QListWidget#navList {{ background: transparent; border: none; outline: 0; }}
QFrame#navClockBox {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 14px; }}
QLabel#navClock {{ {num} font-size: {base_pt * 2.4}pt; color: {t.ink}; }}
QLabel#navClockDate {{ color: {t.muted}; }}

/* Справка и графики */
QTextBrowser#doc {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 14px; padding: 12px 16px; }}
SimplePlot {{ background: {t.surface}; border: 1px solid {t.line_soft}; border-radius: 14px; padding: 8px; }}
"""


def style_name() -> str:
    return "fusion" if _state.get("fusion") else (QApplication.style().name() if QApplication.instance() else "")


def base_pt() -> Optional[float]:
    return _state["base_pt"]


def _request_scheme(app: QApplication, mode_: str) -> None:
    try:
        want = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}.get(mode_, Qt.ColorScheme.Unknown)
        hints = app.styleHints()
        if _state.get("requested") != want:
            hints.setColorScheme(want)
            _state["requested"] = want
    except (AttributeError, TypeError):
        pass


def apply(app: QApplication, mode_: str = "system", base_pt: Optional[float] = None) -> Tokens:
    mode_ = mode_ if mode_ in MODES else "system"
    _request_scheme(app, mode_)
    dark = system_dark() if mode_ == "system" else mode_ == "dark"
    t = DARK if dark else LIGHT
    if base_pt is None:
        base_pt = _state["base_pt"] or app.font().pointSizeF()
    if not _state.get("fusion"):
        app.setStyle("Fusion")
        _state["fusion"] = True
    f = fonts()
    font = QFont(f["ui"])
    font.setPointSizeF(base_pt)
    app.setFont(font)
    app.setPalette(palette(t))
    app.setStyleSheet(stylesheet(t, base_pt))
    _state.update(tokens=t, mode=mode_, base_pt=base_pt)
    return t


def token_names():
    return [f.name for f in fields(Tokens)]
