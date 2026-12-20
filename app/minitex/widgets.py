"""Reusable visual components: dialogs shell, toggles, toast, splash and welcome canvas."""
from __future__ import annotations

import math
import os
import time
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QToolButton,
    QApplication,
    QDialog,
    QFrame,
    QGridLayout,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizeGrip,
    QSizePolicy,
    QSplitter,
    QSplitterHandle,
    QVBoxLayout,
    QWidget,
)

from . import i18n, theme
from .branding import APP_BUILD, APP_BUILD_NUMBER, APP_CHANNEL, APP_CODENAME, APP_NAME, APP_VERSION, COPYRIGHT
from .icons import icon, pixmap
from .paths import assets_dir

clickable_label_style = f"color: {theme.TEXT2};"


def icon_button(name: str, tip: str, size: int = 32, icon_size: int = 18, color: str | None = None, checkable: bool = False, variant: str = "icon", active: str | None = None) -> QPushButton:
    b = QPushButton()
    color = color or theme.TEXT2
    b.setIcon(icon(name, color, icon_size, active=active))
    b.setIconSize(QSize(icon_size, icon_size))
    b.setFixedSize(size, size)
    b.setProperty("variant", variant)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setToolTip(tip)
    if checkable:
        b.setCheckable(True)
    return b


class VersionBadge(QWidget):
    """Compact release badge: ``v1.4.2 · Volta · STABLE`` with Volta highlighted.

    Reused in the title bar, welcome header and other chrome so every release
    surface carries the same hierarchy: version number, codename (accented),
    then the stable-channel capsule.
    """

    def __init__(self, parent=None, height: int = 28):
        super().__init__(parent)
        self._h = int(height)
        self._f_ver = theme.mono_font(10, 600)
        self._f_code = theme.display_font(14 if self._h >= 30 else 13, 700, 0.45)
        self._f_ch = theme.mono_font(8, 700)
        self._f_ch.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        self._txt_ver = f"v{APP_VERSION}"
        self._txt_code = APP_CODENAME
        self._txt_ch = APP_CHANNEL.upper()
        self._w_ver = QFontMetrics(self._f_ver).horizontalAdvance(self._txt_ver)
        self._w_code = QFontMetrics(self._f_code).horizontalAdvance(self._txt_code)
        self._w_ch = QFontMetrics(self._f_ch).horizontalAdvance(self._txt_ch)
        self._chip_w = self._w_ch + 14
        self._pad_l, self._pad_r = 12, 9
        self._total_w = self._pad_l + self._w_ver + 7 + 3 + 7 + self._w_code + 9 + self._chip_w + self._pad_r
        self.setFixedSize(self._total_w, self._h)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setToolTip(
            f"{APP_NAME} {APP_VERSION} · {APP_CODENAME} · {APP_CHANNEL}\n"
            f"Build {APP_BUILD} ({APP_BUILD_NUMBER})  ·  {COPYRIGHT}"
        )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = r.height() / 2.0
        bg = QLinearGradient(r.topLeft(), r.topRight())
        bg.setColorAt(0.0, theme.overlay_qcolor(0.085))
        bg.setColorAt(1.0, theme.overlay_qcolor(0.028))
        p.setBrush(QBrush(bg))
        edge = QColor(theme.GOLD)
        edge.setAlphaF(0.30)
        p.setPen(QPen(edge, 1))
        p.drawRoundedRect(r, rad, rad)

        x = float(self._pad_l)
        cy = self._h / 2.0
        # version number
        p.setFont(self._f_ver)
        p.setPen(QColor(theme.TEXT2))
        p.drawText(QRectF(x, 0, self._w_ver + 2, self._h), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self._txt_ver)
        x += self._w_ver + 7
        # accent dot
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.GOLD))
        p.drawEllipse(QPointF(x + 1.7, cy), 1.7, 1.7)
        x += 3 + 7
        # codename (Volta) — larger, bold, warm gradient
        grad = QLinearGradient(x, 0, x + self._w_code, 0)
        grad.setColorAt(0.0, QColor(theme.GOLD_SOFT))
        grad.setColorAt(1.0, QColor(theme.HERO_GRAD_2))
        p.setFont(self._f_code)
        p.setPen(QPen(QBrush(grad), 1))
        p.drawText(QRectF(x, 0, self._w_code + 3, self._h), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self._txt_code)
        x += self._w_code + 9
        # stable-channel capsule
        chip_h = 18.0
        chip = QRectF(x, cy - chip_h / 2.0, self._chip_w, chip_h)
        g = QColor(theme.GREEN)
        fill = QColor(g); fill.setAlphaF(0.12)
        line = QColor(g); line.setAlphaF(0.50)
        p.setBrush(fill)
        p.setPen(QPen(line, 1))
        p.drawRoundedRect(chip, chip_h / 2.0, chip_h / 2.0)
        p.setFont(self._f_ch)
        p.setPen(QColor(theme.GREEN))
        p.drawText(chip, int(Qt.AlignmentFlag.AlignCenter), self._txt_ch)
        p.end()


# ---------------------------------------------------------------------------
# Splitter
# ---------------------------------------------------------------------------
class _AcademicHandle(QSplitterHandle):
    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._hover = False
        self.setCursor(Qt.CursorShape.SplitHCursor if orientation == Qt.Orientation.Horizontal else Qt.CursorShape.SplitVCursor)

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.BG0))
        if self.orientation() == Qt.Orientation.Horizontal:
            x = self.width() / 2.0
            p.setPen(QPen(QColor(theme.ACCENT if self._hover else theme.BORDER_SOFT), 1))
            p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            if self._hover:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(theme.ACCENT))
                cy = self.height() / 2.0
                for dy in (-8, 0, 8):
                    p.drawEllipse(QPointF(x, cy + dy), 1.5, 1.5)
        else:
            y = self.height() / 2.0
            p.setPen(QPen(QColor(theme.ACCENT if self._hover else theme.BORDER_SOFT), 1))
            p.drawLine(QPointF(0, y), QPointF(self.width(), y))
            # A quiet grip makes vertical splitters (e.g. PROJECT / OUTLINE)
            # discoverable without adding visual noise.
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.ACCENT if self._hover else theme.BORDER_STRONG))
            cx = self.width() / 2.0
            for dx in (-7, 0, 7):
                p.drawEllipse(QPointF(cx + dx, y), 1.4, 1.4)
        p.end()


class AcademicSplitter(QSplitter):
    def __init__(self, orientation=Qt.Orientation.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self.setHandleWidth(5)
        self.setChildrenCollapsible(False)

    def createHandle(self):
        return _AcademicHandle(self.orientation(), self)


# ---------------------------------------------------------------------------
# Toggle switch
# ---------------------------------------------------------------------------
class ToggleSwitch(QAbstractButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(38, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._on_toggled)

    def _on_toggled(self, checked: bool):
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def _on_anim(self, value):
        try:
            self._pos = float(value)
        except Exception:
            self._pos = 0.0
        self.update()

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        self._pos = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        off = QColor(theme.SECONDARY_BORDER)
        on1, on2 = QColor(theme.PRIMARY_GRAD_1), QColor(theme.PRIMARY_GRAD_2)
        r = int(255 * (off.red() * (1 - self._pos) + (on1.red() * 0.5 + on2.red() * 0.5) * self._pos))
        g = int(off.green() * (1 - self._pos) + (on1.green() * 0.5 + on2.green() * 0.5) * self._pos)
        b = int(off.blue() * (1 - self._pos) + (on1.blue() * 0.5 + on2.blue() * 0.5) * self._pos)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(r, g, b))
        p.drawRoundedRect(rect, 10, 10)
        cx = 11 + self._pos * 16
        color = QColor(255, 255, 255)
        color.setAlpha(255 if self.isEnabled() else 120)
        p.setBrush(color)
        p.drawEllipse(QPointF(cx, 11), 7.2, 7.2)
        p.end()


# ---------------------------------------------------------------------------
# Base dialog
# ---------------------------------------------------------------------------
class BaseDialog(QDialog):
    def __init__(self, parent=None, width: int = 560, title: str = "", subtitle: str = "", icon_name: str | None = None, accent: str | None = None):
        super().__init__(parent)
        self._drag_offset: QPoint | None = None
        self._width = width
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setWindowTitle(title)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 22, 26, 30)
        self.card = QFrame()
        self.card.setObjectName("DialogCard")
        avail = QGuiApplication.primaryScreen().availableGeometry() if QGuiApplication.primaryScreen() else QRect(0, 0, 1440, 900)
        fit_width = max(360, min(int(width), max(360, avail.width() - 80)))
        self._card_width = fit_width
        self.card.setFixedWidth(fit_width)
        self.setMinimumWidth(fit_width + 52)
        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(46)
        shadow.setOffset(0, 14)
        shadow.setColor(QColor(0, 0, 0, 170))
        self.card.setGraphicsEffect(shadow)
        outer.addWidget(self.card)

        card_lay = QVBoxLayout(self.card)
        card_lay.setContentsMargins(26, 22, 26, 24)
        card_lay.setSpacing(15)

        header = QHBoxLayout()
        header.setSpacing(12)
        if icon_name:
            tile = QFrame()
            tile.setFixedSize(40, 40)
            ac = accent or theme.ACCENT
            c = QColor(ac)
            tile.setStyleSheet(f"QFrame {{ background: rgba({c.red()},{c.green()},{c.blue()},0.14); border: 1px solid rgba({c.red()},{c.green()},{c.blue()},0.28); border-radius: 11px; }}")
            tl = QVBoxLayout(tile); tl.setContentsMargins(0, 0, 0, 0); tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            il = QLabel(); il.setPixmap(pixmap(icon_name, ac, 20)); il.setStyleSheet("border: none; background: transparent;")
            tl.addWidget(il, 0, Qt.AlignmentFlag.AlignCenter)
            header.addWidget(tile, 0, Qt.AlignmentFlag.AlignTop)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("DialogTitle")
        titles.addWidget(self.title_label)
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("DialogSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        titles.addWidget(self.subtitle_label)
        header.addLayout(titles, 1)
        self.close_btn = icon_button("close", "关闭 (Esc)", size=30, icon_size=16)
        self.close_btn.clicked.connect(self.reject)
        header.addWidget(self.close_btn, 0, Qt.AlignmentFlag.AlignTop)
        card_lay.addLayout(header)

        rule = QFrame(); rule.setObjectName("HeaderRule"); card_lay.addWidget(rule)

        self.body = QVBoxLayout()
        self.body.setSpacing(13)
        self.body.setContentsMargins(0, 0, 0, 0)
        card_lay.addLayout(self.body)

        self.footer_container = QWidget()
        self.footer = QHBoxLayout(self.footer_container)
        self.footer.setContentsMargins(0, 4, 0, 0)
        self.footer.setSpacing(9)
        self.footer.addStretch(1)
        card_lay.addWidget(self.footer_container)

    def add_footer_button(self, text: str, variant: str = "secondary", width: int | None = None) -> QPushButton:
        # Treat ``width`` as a *minimum* width: long English labels (for example
        # "Third-party Licences") must be allowed to grow instead of being clipped.
        b = QPushButton(text)
        b.setProperty("variant", variant)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedHeight(36)
        b.setMinimumWidth(max(72, int(width or 0)))
        b.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.footer.addWidget(b)
        return b

    def showEvent(self, event):
        super().showEvent(event)
        self.adjustSize()
        self._fit_and_center()
        # Word-wrapped labels only know their final height after the first layout pass.
        # Re-fit once on the next event-loop turn so no dialog can clip its content.
        QTimer.singleShot(0, self._fit_and_center)

    def _fit_and_center(self):
        try:
            if not self.isVisible():
                return
            screen = QGuiApplication.primaryScreen().availableGeometry() if QGuiApplication.primaryScreen() else QRect(0, 0, 1440, 900)
            max_h = max(320, screen.height() - 48)
            self.setMaximumHeight(16777215)
            lay = self.layout()
            if lay is not None:
                lay.activate()
            hint_h = self.sizeHint().height()
            target_h = min(max(hint_h, self.minimumSizeHint().height()), max_h)
            if self.height() != target_h or self.width() < self._card_width + 52:
                self.resize(self._card_width + 52, target_h)
            self.setMaximumHeight(max_h)
            parent = self.parentWidget()
            if parent is not None:
                pw = parent.window()
                center = pw.frameGeometry().center()
            else:
                center = screen.center()
            x = center.x() - self.width() // 2
            y = center.y() - self.height() // 2
            x = max(screen.left() + 12, min(x, screen.right() - self.width() - 12))
            y = max(screen.top() + 12, min(y, screen.bottom() - self.height() - 12))
            self.move(x, y)
        except Exception:
            pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 120:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class MessageDialog(BaseDialog):
    def __init__(self, parent, title: str, message: str, kind: str = "info", ok_text: str = "好的", cancel_text: str | None = None, danger: bool = False):
        icon_name, accent = {"info": ("info", theme.ACCENT), "success": ("check-circle", theme.GREEN), "warning": ("alert-triangle", theme.AMBER), "error": ("x-circle", theme.RED), "question": ("info", theme.ACCENT)}.get(kind, ("info", theme.ACCENT))
        super().__init__(parent, width=460, title=title, icon_name=icon_name, accent=accent)
        lbl = QLabel(message)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        lbl.setMinimumHeight(44)
        self.body.addWidget(lbl)
        if cancel_text:
            c = self.add_footer_button(cancel_text, "ghost", 92)
            c.clicked.connect(self.reject)
        ok = self.add_footer_button(ok_text, "danger" if danger else "primary", 100)
        ok.clicked.connect(self.accept)
        ok.setDefault(True)

    @staticmethod
    def ask(parent, title: str, message: str, kind: str = "info", ok_text: str = "确定", cancel_text: str | None = "取消", danger: bool = False) -> bool:
        dlg = MessageDialog(parent, title, message, kind, ok_text, cancel_text, danger)
        return dlg.exec() == QDialog.DialogCode.Accepted

    @classmethod
    def notify(cls, parent, title: str, message: str, kind: str = "info", ok_text: str = "好的",
               cancel_text: str | None = None) -> bool:
        """Show a modal acknowledgement dialog and wait for it (never silently dropped)."""
        dlg = cls(parent, title, message, kind, ok_text, cancel_text)
        dlg.exec()
        return True


# ---------------------------------------------------------------------------
# Toast
# ---------------------------------------------------------------------------
class Toast(QFrame):
    def __init__(self, window: QWidget):
        super().__init__(window)
        self.setObjectName("Toast")
        self._win = window
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 16, 8)
        lay.setSpacing(8)
        self.icon_label = QLabel()
        lay.addWidget(self.icon_label)
        self.text_label = QLabel()
        lay.addWidget(self.text_label)
        self.adjustSize()
        self._opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity)
        self._opacity.setOpacity(0.0)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)

    def show_message(self, text: str, kind: str = "success", duration: int = 2600):
        mapping = {"success": ("check-circle", theme.GREEN), "info": ("info", theme.ACCENT), "error": ("x-circle", theme.RED), "warning": ("alert-triangle", theme.AMBER)}
        name, color = mapping.get(kind, mapping["info"])
        self.icon_label.setPixmap(pixmap(name, color, 17))
        self.text_label.setText(text)
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        anim = QPropertyAnimation(self._opacity, b"opacity", self)
        anim.setDuration(180)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
        self._hide_timer.start(max(400, int(duration)))

    def reposition(self):
        x = (self._win.width() - self.width()) // 2
        offset = 48
        drawer = getattr(self._win, "log_drawer", None)
        try:
            if drawer is not None and drawer.isVisible():
                top = drawer.mapTo(self._win, QPoint(0, 0)).y()
                offset = max(offset, self._win.height() - top + 14)
        except Exception:
            pass
        y = self._win.height() - self.height() - offset
        self.move(max(12, x), max(12, y))

    def _fade_out(self):
        anim = QPropertyAnimation(self._opacity, b"opacity", self)
        anim.setDuration(180)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.finished.connect(self.hide)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


def show_toast(window: QWidget, text: str, kind: str = "success", duration: int = 2600):
    toast = getattr(window, "_toast", None)
    if toast is None:
        toast = Toast(window)
        window._toast = toast
    toast.show_message(text, kind, duration)


# ---------------------------------------------------------------------------
# Splash screen
# ---------------------------------------------------------------------------
class SplashScreen(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        # A plain frameless Window (rather than Qt.SplashScreen) keeps a taskbar
        # button with the application icon visible throughout startup.
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(assets_dir() / "logo.ico")))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(668, 396)
        self._target = 0.06
        self._disp = 0.03
        self._status = "正在启动排版引擎…"
        self._logo = QPixmap(str(assets_dir() / "logo_512.png"))
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(screen.center().x() - self.width() // 2, screen.center().y() - self.height() // 2)

    def showEvent(self, event):
        super().showEvent(event)
        if os.name == "nt":
            try:
                import ctypes
                hwnd = int(self.winId())
                user32 = ctypes.windll.user32
                user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
                user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
                user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
                user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
                ex = user32.GetWindowLongPtrW(hwnd, -20)
                if not (ex & 0x40000) or (ex & 0x80):
                    user32.SetWindowLongPtrW(hwnd, -20, (ex | 0x40000) & ~0x80)
                    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x37)
            except Exception:
                pass

    def set_progress(self, value: float, status: str | None = None):
        self._target = max(0.0, min(1.0, value))
        if status:
            self._status = status
        self.update()

    def _tick(self):
        if self._disp < self._target:
            self._disp += (self._target - self._disp) * 0.12
            if self._target - self._disp < 0.002:
                self._disp = self._target
            self.update()

    def finish(self, window=None):
        """Complete the progress animation and close the splash before showing the main window."""
        self._target = 1.0
        self._disp = 1.0
        self._timer.stop()
        self.repaint()
        self.close()
        if window is not None:
            window.show()
            window.raise_()

    def closeEvent(self, event):
        self._timer.stop()
        super().closeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        card = QRectF(20, 14, 628, 354)

        # outer soft shadow
        for spread, alpha, dy in ((18, 10, 12), (11, 22, 9), (5, 40, 5)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(card.adjusted(-spread / 2, -spread / 2 + dy, spread / 2, spread / 2 + dy), 30 + spread / 2, 30 + spread / 2)

        path = QPainterPath()
        path.addRoundedRect(card, 28, 28)
        p.setClipPath(path)
        bg = QLinearGradient(card.topLeft(), card.bottomRight())
        bg.setColorAt(0.0, QColor(theme.SPLASH_GRAD_1))
        bg.setColorAt(0.42, QColor(theme.SPLASH_GRAD_2))
        bg.setColorAt(1.0, QColor(theme.SPLASH_GRAD_3))
        p.fillRect(card, bg)

        c1 = QColor(theme.ACCENT)
        c2 = QColor(theme.VIOLET)
        glow = QRadialGradient(QPointF(92, 46), 320)
        glow.setColorAt(0.0, QColor(c1.red(), c1.green(), c1.blue(), 68))
        glow.setColorAt(0.55, QColor(c2.red(), c2.green(), c2.blue(), 22))
        glow.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
        p.fillRect(card, glow)
        g = QColor(theme.GOLD)
        warm = QRadialGradient(QPointF(590, 24), 250)
        warm.setColorAt(0.0, QColor(g.red(), g.green(), g.blue(), 36))
        warm.setColorAt(1.0, QColor(g.red(), g.green(), g.blue(), 0))
        p.fillRect(card, warm)

        # orbital decoration
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(c1.red(), c1.green(), c1.blue(), 34), 1.2))
        p.drawEllipse(QPointF(588, 122), 152, 152)
        p.setPen(QPen(QColor(c1.red(), c1.green(), c1.blue(), 22), 1.0))
        p.drawEllipse(QPointF(588, 122), 196, 196)
        p.setPen(QPen(QColor(g.red(), g.green(), g.blue(), 75), 1.6))
        p.drawArc(QRectF(500, -170, 420, 420), 195 * 16, 70 * 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(g.red(), g.green(), g.blue(), 190))
        p.drawEllipse(QPointF(548, 30), 3.2, 3.2)
        p.setClipRect(self.rect())

        # brand mark + wordmark
        p.drawPixmap(QRectF(48, 42, 86, 86), self._logo, QRectF(0, 0, self._logo.width(), self._logo.height()))
        p.setPen(QColor(theme.TEXT))
        p.setFont(theme.display_font(29, 600, 0.2))
        p.drawText(QPointF(148, 80), "ChthollyTeX")
        p.setPen(QColor(theme.TEXT2))
        p.setFont(theme.ui_font(12))
        p.drawText(QPointF(150, 103), i18n.tr("学术排版工作台"))

        # release block: small version pill, hero codename (Volta), stable capsule
        pill = QRectF(524, 38, 80, 24)
        p.setPen(QPen(theme.overlay_qcolor(0.20), 1))
        p.setBrush(theme.overlay_qcolor(0.07))
        p.drawRoundedRect(pill, 12, 12)
        p.setPen(QColor(theme.TEXT2))
        p.setFont(theme.mono_font(10, 600))
        p.drawText(pill, Qt.AlignmentFlag.AlignCenter, f"v{APP_VERSION}")
        code_rect = QRectF(408, 61, 196, 35)
        grad_code = QLinearGradient(code_rect.left(), 0, code_rect.right(), 0)
        grad_code.setColorAt(0.0, QColor(theme.GOLD_SOFT))
        grad_code.setColorAt(1.0, QColor(theme.HERO_GRAD_2))
        p.setFont(theme.display_font(27, 700, 0.9))
        p.setPen(QPen(QBrush(grad_code), 1))
        p.drawText(code_rect, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), APP_CODENAME)
        chip = QRectF(536, 98, 68, 18)
        gc = QColor(theme.GREEN)
        cfill = QColor(gc); cfill.setAlphaF(0.12)
        cline = QColor(gc); cline.setAlphaF(0.52)
        p.setPen(QPen(cline, 1)); p.setBrush(cfill)
        p.drawRoundedRect(chip, 9, 9)
        f_chip = theme.mono_font(8, 700); f_chip.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
        p.setFont(f_chip); p.setPen(gc)
        p.drawText(chip, Qt.AlignmentFlag.AlignCenter, APP_CHANNEL.upper())

        # headline (localised: Chinese uses a UI face, English the display serif)
        if i18n.is_en():
            f_head = theme.display_font(23, 500, 0.1)
        else:
            f_head = theme.ui_font(27, 700)
            f_head.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        p.setPen(QColor(theme.TEXT))
        p.setFont(f_head)
        p.drawText(QPointF(50, 190), i18n.tr("下笔有据，"))
        grad = QLinearGradient(50, 0, 330, 0)
        grad.setColorAt(0.0, QColor(theme.HERO_GRAD_1))
        grad.setColorAt(0.55, QColor(theme.HERO_GRAD_2))
        grad.setColorAt(1.0, QColor(theme.HERO_GRAD_3))
        p.setPen(QPen(QBrush(grad), 1))
        p.drawText(QPointF(50, 221), i18n.tr("成稿有度。"))
        p.setPen(QColor(theme.TEXT2))
        p.setFont(theme.ui_font(12))
        p.drawText(QPointF(51, 247), i18n.tr("完整 TinyTeX 引擎   ·   高清实时预览   ·   文件夹工程管理"))

        # progress rail
        rail = QRectF(50, 286, 568, 4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(theme.overlay_qcolor(0.10))
        p.drawRoundedRect(rail, 2, 2)
        fill_w = max(8.0, rail.width() * self._disp)
        fg = QLinearGradient(rail.left(), 0, rail.left() + rail.width(), 0)
        fg.setColorAt(0.0, QColor(theme.PROGRESS_GRAD_1))
        fg.setColorAt(0.55, QColor(theme.PROGRESS_GRAD_2))
        fg.setColorAt(1.0, QColor(theme.PROGRESS_GRAD_3))
        p.setBrush(QBrush(fg))
        p.drawRoundedRect(QRectF(rail.left(), rail.top(), fill_w, rail.height()), 2, 2)
        p.setBrush(theme.overlay_qcolor(0.62))
        p.drawEllipse(QPointF(rail.left() + fill_w, rail.top() + 2), 2.4, 2.4)

        p.setPen(QColor(theme.TEXT2))
        p.setFont(theme.ui_font(11))
        p.drawText(QPointF(50, 311), i18n.tr(self._status))
        p.setPen(QColor(theme.MUTED))
        p.setFont(theme.ui_font(10))
        p.drawText(QRectF(50, 322, 568, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, COPYRIGHT)

        p.setClipping(False)
        p.setPen(QPen(theme.overlay_qcolor(0.14), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(card, 28, 28)
        p.end()


# ---------------------------------------------------------------------------
# Welcome hero illustration
# ---------------------------------------------------------------------------
class PaperPreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(500, 410)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(430)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = max(222.0, min(w / 2 - 18.0, w - 282.0)), h / 2 + 4

        # atmospheric halo
        ac = QColor(theme.ACCENT)
        for r, alpha in ((188, 7), (148, 10), (104, 12)):
            g = QRadialGradient(QPointF(cx, cy - 6), r)
            g.setColorAt(0.0, QColor(ac.red(), ac.green(), ac.blue(), alpha + 12))
            g.setColorAt(1.0, QColor(ac.red(), ac.green(), ac.blue(), 0))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(cx, cy - 6), r, r)

        # back sheet
        p.save()
        p.translate(cx + 20, cy + 4)
        p.rotate(5.2)
        shadow = QColor(0, 0, 0, 80)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(shadow)
        p.drawRoundedRect(QRectF(-165, -184, 330, 380), 14, 14)
        p.setPen(QPen(QColor(theme.BORDER_STRONG), 1)); p.setBrush(QColor(theme.BG3))
        p.drawRoundedRect(QRectF(-168, -190, 330, 380), 13, 13)
        p.setPen(QPen(QColor(255, 255, 255, 20), 1))
        p.drawLine(QPointF(-132, -152), QPointF(126, -152))
        p.restore()

        # front paper
        p.save()
        p.translate(cx - 10, cy)
        p.rotate(-3.4)
        page = QRectF(-170, -190, 340, 380)
        # shadow
        for spread, alpha, dy in ((18, 26, 12), (10, 40, 7), (3, 70, 3)):
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(page.adjusted(-spread / 2 + 4, -spread / 2 + dy + 5, spread / 2 + 4, spread / 2 + dy + 5), 10 + spread * 0.3, 10 + spread * 0.3)
        p.setPen(QPen(QColor(255, 255, 255, 90), 1)); p.setBrush(QColor("#F9FAFE"))
        p.drawRoundedRect(page, 9, 9)

        left, top, right = -138, -164, 138
        # running head
        p.setPen(QColor("#506089")); p.setFont(theme.display_font(8, 600, 1.0))
        p.drawText(QPointF(left, top + 2), "CHTHOLLY NOTES IN EARTH SCIENCE")
        p.setPen(QColor("#8A97B4")); p.setFont(theme.mono_font(8, 500))
        p.drawText(QRectF(left, top - 4, right - left, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "VOL. 01  ·  2026")
        p.setPen(QPen(QColor("#C9D0E0"), 1)); p.drawLine(QPointF(left, top + 13), QPointF(right, top + 13))

        # title
        p.setPen(QColor("#11203F")); p.setFont(theme.display_font(25, 600, -0.2))
        p.drawText(QPointF(left, top + 51), "On Surface Energy")
        p.drawText(QPointF(left, top + 79), "Partitioning")
        p.setPen(QColor("#6C7894")); p.setFont(theme.ui_font(9))
        p.drawText(QPointF(left, top + 102), "E. Chtholly   ·   Working Notes in Earth Science")

        # abstract bars
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#E8ECF5"))
        for i, ww in enumerate((268, 258, 272, 214)):
            p.drawRoundedRect(QRectF(left, top + 118 + i * 10, ww, 4), 2, 2)

        # equation card
        eq = QRectF(left, top + 166, 276, 42)
        p.setBrush(QColor("#EEF2FA")); p.setPen(QPen(QColor("#DCE3F0"), 1))
        p.drawRoundedRect(eq, 6, 6)
        p.setPen(QColor("#1E3159")); p.setFont(theme.mono_font(12, 500))
        p.drawText(eq, Qt.AlignmentFlag.AlignCenter, "Rₙ = H + λE + G")
        p.setPen(QColor("#8B96AD")); p.setFont(theme.mono_font(8))
        p.drawText(QRectF(eq.right() - 34, eq.top() + 2, 30, 12), Qt.AlignmentFlag.AlignRight, "(1)")

        # figure card
        fig = QRectF(left, top + 220, 276, 96)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#F0F3FA"))
        p.drawRoundedRect(fig, 6, 6)
        # grid
        p.setPen(QPen(QColor("#D9E0EC"), 1))
        for gy in range(1, 4):
            y = fig.top() + 10 + gy * 18
            p.drawLine(QPointF(fig.left() + 12, y), QPointF(fig.right() - 12, y))
        # gradient area
        pts = [QPointF(fig.left() + 14 + i * 27, fig.bottom() - 14 - (math.sin(i * 0.55) * 0.5 + 0.5 + i * 0.075) * 58) for i in range(10)]
        poly = QPolygonF(pts + [QPointF(pts[-1].x(), fig.bottom() - 10), QPointF(pts[0].x(), fig.bottom() - 10)])
        area = QLinearGradient(fig.left(), fig.top(), fig.right(), fig.bottom())
        a1, a2, a3 = QColor(theme.ACCENT), QColor(theme.VIOLET), QColor(theme.GOLD)
        area.setColorAt(0.0, QColor(a1.red(), a1.green(), a1.blue(), 185))
        area.setColorAt(0.55, QColor(a2.red(), a2.green(), a2.blue(), 135))
        area.setColorAt(1.0, QColor(a3.red(), a3.green(), a3.blue(), 120))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(area)); p.drawPolygon(poly)
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(theme.ACCENT_PRESS), 2)); p.drawPolyline(QPolygonF(pts))
        p.setBrush(QColor(theme.GOLD)); p.setPen(Qt.PenStyle.NoPen); p.drawEllipse(pts[6], 3.2, 3.2)
        p.setPen(QColor("#7B87A0")); p.setFont(theme.ui_font(8))
        p.drawText(QRectF(fig.left(), fig.bottom() + 1, fig.width(), 14), Qt.AlignmentFlag.AlignCenter, "Fig. 1.  Diurnal latent heat flux, temperate grassland.")

        # footer
        p.setPen(QColor("#9CA7BA")); p.setFont(theme.mono_font(8))
        p.drawText(QPointF(left, top + 170 + 48 + 130), "preprint · typeset with ChthollyTeX")
        p.drawText(QRectF(right - 30, page.bottom() - 26, 30, 14), Qt.AlignmentFlag.AlignRight, "01")

        # floating margin annotations, placed over the blank right margin only
        badge = QRectF(146, -118, 142, 30)
        gcol = QColor(theme.GOLD)
        p.setPen(QPen(QColor(gcol.red(), gcol.green(), gcol.blue(), 90), 1)); p.setBrush(QColor(theme.BG2))
        p.drawRoundedRect(badge, 15, 15)
        p.setPen(QColor(theme.GOLD_SOFT)); p.setFont(theme.mono_font(9, 600))
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, "300 DPI  ·  VECTOR PDF")

        chip = QRectF(146, 102, 122, 28)
        p.setPen(QPen(QColor(ac.red(), ac.green(), ac.blue(), 96), 1)); p.setBrush(QColor(theme.BG2))
        p.drawRoundedRect(chip, 14, 14)
        p.setPen(QColor(theme.ACCENT_HOVER)); p.setFont(theme.mono_font(9, 600))
        p.drawText(chip, Qt.AlignmentFlag.AlignCenter, "TinyTeX 2026")
        p.restore()
        p.end()


class _FeatureCell(QWidget):
    def __init__(self, icon_name: str, title: str, desc: str, accent: str = theme.ACCENT, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 4, 0)
        lay.setSpacing(8)
        tile = QFrame()
        tile.setFixedSize(34, 34)
        tile.setStyleSheet(f"QFrame {{ background: {theme.rgba(0.05)}; border: 1px solid {theme.BORDER}; border-radius: 9px; }}")
        tl = QVBoxLayout(tile); tl.setContentsMargins(0, 0, 0, 0); tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        il = QLabel(); il.setPixmap(pixmap(icon_name, accent, 17)); il.setStyleSheet("border:none;background:transparent;")
        tl.addWidget(il, 0, Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(tile, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout(); col.setSpacing(2)
        t = QLabel(title); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
        d = QLabel(desc); d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        col.addWidget(t); col.addWidget(d)
        lay.addLayout(col, 1)


class _ElidedLabel(QLabel):
    """A single-line label that elides its text gracefully instead of clipping it."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._full_text = str(text or "")
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._refresh_elide()

    def set_full_text(self, text: str):
        self._full_text = str(text or "")
        self._refresh_elide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_elide()

    def _refresh_elide(self):
        w = max(10, self.width())
        metrics = QFontMetrics(self.font())
        self.setText(metrics.elidedText(self._full_text, Qt.TextElideMode.ElideMiddle if len(self._full_text) > 26 else Qt.TextElideMode.ElideRight, w))


class RecentCard(QFrame):
    clicked = Signal(str)

    def __init__(self, path: str, name: str, meta: str, parent=None):
        super().__init__(parent)
        self.path = path
        self._selected = False
        self._dense = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(54)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._apply_style()
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(8, 6, 8, 6)
        self._lay.setSpacing(7)
        ac = QColor(theme.ACCENT)
        self._tile = QFrame(); self._tile.setFixedSize(26, 26)
        self._tile.setStyleSheet(f"QFrame {{ background: rgba({ac.red()},{ac.green()},{ac.blue()},0.14); border: 1px solid rgba({ac.red()},{ac.green()},{ac.blue()},0.22); border-radius: 7px; }}")
        tl = QVBoxLayout(self._tile); tl.setContentsMargins(0, 0, 0, 0); tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        il = QLabel(); il.setPixmap(pixmap("folder-open", theme.ACCENT_HOVER, 14)); il.setStyleSheet("border:none;background:transparent;")
        tl.addWidget(il, 0, Qt.AlignmentFlag.AlignCenter)
        self._lay.addWidget(self._tile)
        self._col = QVBoxLayout(); self._col.setSpacing(1); self._col.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        name_lbl = _ElidedLabel(name); name_lbl.setToolTip(name); name_lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 11px; font-weight: 600; background: transparent; border: none;")
        path_lbl = _ElidedLabel(meta); path_lbl.setToolTip(meta); path_lbl.setStyleSheet(f"color: {theme.MUTED}; font-size: 9.5px; background: transparent; border: none;")
        path_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self._name_lbl = name_lbl; self._path_lbl = path_lbl
        self._col.addWidget(name_lbl); self._col.addWidget(path_lbl)
        self._lay.addLayout(self._col, 1)
        self._arrow = QLabel(); self._arrow.setPixmap(pixmap("arrow-right", theme.MUTED, 12)); self._arrow.setStyleSheet("border:none;background:transparent;")
        self._lay.addWidget(self._arrow)

    def set_dense(self, dense: bool):
        """List mode uses a denser one/two-line card that still fits three rows."""
        dense = bool(dense)
        if dense == self._dense:
            return
        self._dense = dense
        if dense:
            self.setFixedHeight(32)
            self._lay.setContentsMargins(6, 1, 6, 1)
            self._lay.setSpacing(5)
            self._tile.setFixedSize(18, 18)
            self._col.setSpacing(0)
            self._name_lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 10.5px; font-weight: 600; background: transparent; border: none;")
            self._path_lbl.setStyleSheet(f"color: {theme.MUTED}; font-size: 8.5px; background: transparent; border: none;")
        else:
            self.setFixedHeight(54)
            self._lay.setContentsMargins(8, 6, 8, 6)
            self._lay.setSpacing(7)
            self._tile.setFixedSize(26, 26)
            self._col.setSpacing(1)
            self._name_lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 11px; font-weight: 600; background: transparent; border: none;")
            self._path_lbl.setStyleSheet(f"color: {theme.MUTED}; font-size: 9.5px; background: transparent; border: none;")

    def _apply_style(self):
        ac = QColor(theme.ACCENT)
        if self._selected:
            self.setStyleSheet(
                f"RecentCard {{ background: rgba({ac.red()},{ac.green()},{ac.blue()},0.13); border: 1px solid {theme.ACCENT}; border-radius: 12px; }}"
            )
        else:
            self.setStyleSheet(
                f"RecentCard {{ background: {theme.rgba(0.028)}; border: 1px solid {theme.BORDER}; border-radius: 12px; }}"
                f"RecentCard:hover {{ background: rgba({ac.red()},{ac.green()},{ac.blue()},0.09); border: 1px solid rgba({ac.red()},{ac.green()},{ac.blue()},0.48); }}"
            )

    def set_selected(self, selected: bool):
        if self._selected != selected:
            self._selected = selected
            self._apply_style()

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.path)
        super().mouseReleaseEvent(event)


class RecentList(QListWidget):
    """Reorderable recent-project list with list / grid views and context actions."""

    openRequested = Signal(str)
    removeRequested = Signal(str)
    revealRequested = Signal(str)
    copyPathRequested = Signal(str)
    orderChanged = Signal(list)
    selectionCountChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view_mode = "grid"
        self._last_recents: list[dict] = []
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSpacing(0)
        self.setStyleSheet("QListWidget { background: transparent; border: none; outline: none; } QListWidget::item { background: transparent; border: none; padding: 0px; } QListWidget::item:selected { background: transparent; }")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setSpacing(0)
        self.setIconSize(QSize(0, 0))
        self._configure_mode("grid")
        self.itemDoubleClicked.connect(lambda it: self.openRequested.emit(str(it.data(Qt.ItemDataRole.UserRole) or "")))
        self.itemClicked.connect(self._on_item_clicked)
        self.customContextMenuRequested.connect(self._show_menu)
        self.itemSelectionChanged.connect(self._sync_selection)
        self.model().rowsMoved.connect(self._on_rows_moved)

    def _configure_mode(self, mode: str):
        self._view_mode = "list" if str(mode).lower() == "list" else "grid"
        if self._view_mode == "list":
            self.setViewMode(QListWidget.ViewMode.ListMode)
            self.setFlow(QListWidget.Flow.TopToBottom)
            self.setWrapping(False)
            self.setGridSize(QSize(-1, -1))
            self.setSpacing(0)
            self.setMovement(QListWidget.Movement.Snap)
        else:
            self.setViewMode(QListWidget.ViewMode.IconMode)
            self.setFlow(QListWidget.Flow.LeftToRight)
            self.setWrapping(True)
            self.setResizeMode(QListWidget.ResizeMode.Adjust)
            self.setMovement(QListWidget.Movement.Snap)
            self.setGridSize(QSize(300, 96))
            self.setSpacing(4)

    def _on_item_clicked(self, item: QListWidgetItem):
        # Single click selects (enables the "Remove selected" button and Delete key);
        # double click / Enter / context-menu "Open" opens the project.
        self.setCurrentItem(item)
        self._sync_selection()

    def _paths(self) -> list[str]:
        return [str(self.item(i).data(Qt.ItemDataRole.UserRole) or "") for i in range(self.count())]

    def reorder_row(self, src: int, dst: int) -> bool:
        """Move a recent entry (drag-and-drop target) and persist ordering via orderChanged."""
        paths = self._paths()
        if src < 0 or src >= len(paths) or len(paths) < 2:
            return False
        dst = max(0, min(int(dst), len(paths) - 1))
        if dst == src:
            return False
        paths.insert(dst, paths.pop(src))
        mapping = {str(Path(r.get("path", ""))): dict(r) for r in self._last_recents if r.get("path")}
        new_items = []
        for p in paths:
            old = mapping.get(str(Path(p))) or {"path": p, "name": Path(p).name, "meta": p}
            new_items.append(dict(old))
        self._last_recents = new_items
        self.set_items(new_items, self._view_mode)
        # reselect the moved project
        for i in range(self.count()):
            it = self.item(i)
            if str(it.data(Qt.ItemDataRole.UserRole) or "") == str(Path(paths[dst])):
                self.setCurrentRow(i)
                break
        self.orderChanged.emit([r["path"] for r in new_items])
        return True

    def dropEvent(self, event):
        try:
            if event.source() is self:
                pos = event.position().toPoint()
                src = self.currentRow()
                target = self.itemAt(pos)
                dst = self.row(target) if target is not None else max(0, self.count() - 1)
                if self.reorder_row(src, dst):
                    event.acceptProposedAction()
                    return
            event.ignore()
        except Exception:
            try:
                event.ignore()
            except Exception:
                pass

    def _on_rows_moved(self, *_args):
        # keep metadata cache in sync with visual order after a drag
        mapping = {r.get("path"): r for r in self._last_recents}
        new_items = []
        for p in self._paths():
            if not p:
                continue
            old = mapping.get(p) or {"path": p, "name": Path(p).name, "meta": p}
            new_items.append(dict(old))
        self._last_recents = new_items
        self.orderChanged.emit([r["path"] for r in new_items])

    def _sync_selection(self):
        try:
            self.selectionCountChanged.emit(len(self.selectedItems()))
        except Exception:
            pass
        for i in range(self.count()):
            it = self.item(i)
            w = self.itemWidget(it)
            if isinstance(w, RecentCard):
                w.set_selected(it.isSelected())

    def set_items(self, recents: list[dict], view_mode: str | None = None):
        if view_mode in ("grid", "list"):
            self._configure_mode(view_mode)
        self._last_recents = [dict(r) for r in recents if r.get("path")]
        self.blockSignals(True)
        try:
            self.clear()
            for r in self._last_recents:
                path = str(r.get("path") or "")
                it = QListWidgetItem()
                it.setData(Qt.ItemDataRole.UserRole, path)
                it.setToolTip(path)
                card = RecentCard(path, r.get("name") or Path(path).name, r.get("meta") or path)
                self.addItem(it)
                self.setItemWidget(it, card)
                # Let the list handle clicks/drag; the card only paints the content.
                card.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        finally:
            self.blockSignals(False)
        self._apply_mode_geometry()
        self._sync_selection()

    def set_view_mode(self, mode: str):
        # remember current visual order and metadata; no recursive rebuild
        self._configure_mode(mode)
        self.set_items(self._last_recents, None)

    def _apply_mode_geometry(self):
        count = self.count()
        if self._view_mode == "grid":
            w = max(300, self.viewport().width() or 400)
            col_w = max(118, (w - 8) // 3)
            self.setGridSize(QSize(col_w, 60))
            for i in range(count):
                it = self.item(i)
                it.setSizeHint(QSize(col_w - 8, 54))
                wd = self.itemWidget(it)
                if wd is not None:
                    if isinstance(wd, RecentCard):
                        wd.set_dense(False)
                    wd.setFixedHeight(54)
            rows = max(1, (count + 2) // 3)
            self.setFixedHeight(max(56, rows * 60))
        else:
            self.setGridSize(QSize(-1, -1))
            vw = max(260, self.viewport().width() - 4)
            for i in range(count):
                it = self.item(i)
                it.setSizeHint(QSize(vw, 34))
                wd = self.itemWidget(it)
                if wd is not None:
                    if isinstance(wd, RecentCard):
                        wd.set_dense(True)
                    wd.setFixedHeight(32)
            self.setFixedHeight(max(34, count * 34 + 2))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._apply_mode_geometry)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            it = self.currentItem()
            if it is not None:
                self.removeRequested.emit(str(it.data(Qt.ItemDataRole.UserRole) or ""))
                event.accept()
                return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            it = self.currentItem()
            if it is not None:
                self.openRequested.emit(str(it.data(Qt.ItemDataRole.UserRole) or ""))
                event.accept()
                return
        super().keyPressEvent(event)

    def _show_menu(self, pos: QPoint):
        it = self.itemAt(pos)
        if it is None:
            return
        path = str(it.data(Qt.ItemDataRole.UserRole) or "")
        menu = QMenu(self)
        act_open = QAction(i18n.tr("打开工程"), menu); act_open.triggered.connect(lambda: self.openRequested.emit(path)); menu.addAction(act_open)
        act_reveal = QAction(i18n.tr("打开所在位置"), menu); act_reveal.triggered.connect(lambda: self.revealRequested.emit(path)); menu.addAction(act_reveal)
        act_copy = QAction(i18n.tr("复制路径"), menu); act_copy.triggered.connect(lambda: self.copyPathRequested.emit(path)); menu.addAction(act_copy)
        menu.addSeparator()
        act_del = QAction(i18n.tr("从最近工程中移除"), menu); act_del.triggered.connect(lambda: self.removeRequested.emit(path)); menu.addAction(act_del)
        menu.exec(self.viewport().mapToGlobal(pos))


class _WelcomeCanvas(QWidget):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(theme.WELCOME_GRAD_1))
        bg.setColorAt(0.46, QColor(theme.WELCOME_GRAD_2))
        bg.setColorAt(1.0, QColor(theme.WELCOME_GRAD_3))
        p.fillRect(self.rect(), bg)
        a1, a2, g3 = QColor(theme.ACCENT), QColor(theme.VIOLET), QColor(theme.GOLD)
        g1 = QRadialGradient(QPointF(w * 0.16, -30), 640)
        g1.setColorAt(0.0, QColor(a1.red(), a1.green(), a1.blue(), 58))
        g1.setColorAt(0.55, QColor(a2.red(), a2.green(), a2.blue(), 20))
        g1.setColorAt(1.0, QColor(a2.red(), a2.green(), a2.blue(), 0))
        p.fillRect(self.rect(), g1)
        g2 = QRadialGradient(QPointF(w * 0.85, h * 0.12), 520)
        g2.setColorAt(0.0, QColor(g3.red(), g3.green(), g3.blue(), 26))
        g2.setColorAt(1.0, QColor(g3.red(), g3.green(), g3.blue(), 0))
        p.fillRect(self.rect(), g2)
        p.end()


class WelcomePage(QWidget):
    newProjectRequested = Signal(str)
    openProjectRequested = Signal()
    openFileRequested = Signal()
    openRecentRequested = Signal(str)
    recentRemoveRequested = Signal(str)
    recentRevealRequested = Signal(str)
    recentCopyPathRequested = Signal(str)
    recentOrderChanged = Signal(list)
    recentViewChanged = Signal(str)

    # Compact, complete labels for the single-page welcome dashboard.  Every
    # template registered in project.TEMPLATES is shown; the full title and
    # description remain available in the tooltip.
    _SHORT_ZH = {
        "article_en": "英文学术论文", "article_zh": "中文学术论文", "thesis_zh": "中文学位论文",
        "report": "研究报告 / 学位论文", "math_notes": "数理推导与定理", "slides": "学术演示文稿",
        "reading_zh": "读书笔记", "cover_letter": "学术信函 / 投稿信", "blank": "极简空白文档",
        "lab_notebook_zh": "电子实验记录本", "chem_report_zh": "化学 / 生物实验报告", "algo_notes_en": "计算机算法笔记",
        "data_report_zh": "数据分析与复现报告", "lit_review_zh": "文献综述", "exam_zh": "试卷 / 习题集",
        "poster_a1": "学术海报（A1）", "cv_en": "学术简历（英文）", "apa_report_en": "APA 英文课程论文",
        "proposal_zh": "研究计划 / 开题报告", "achemso_en": "ACS 化学期刊论文", "revtex_en": "APS 物理论文",
        "mnras_en": "MNRAS 天文论文", "amsart_en": "AMS 数学论文", "twocol_conference_en": "双栏工科会议论文",
        "mcm_zh": "数学建模竞赛论文", "ee_report_zh": "电气电子实验报告", "med_report_zh": "医学研究报告",
        "law_paper_zh": "法学案例论文", "econ_report_zh": "经济金融分析报告", "se_doc_zh": "软件设计说明书",
        "eng_design_zh": "工程设计计算书",
        "ieee_journal": "IEEE 期刊 · IEEEtran", "ieee_conference": "IEEE 会议 · IEEEtran",
        "elsevier_elsarticle": "Elsevier · elsarticle", "elsevier_cas_dc": "Elsevier CAS 双栏 · cas-dc",
        "elsevier_cas_sc": "Elsevier CAS 单栏 · cas-sc", "nature_sn": "Nature / Springer · sn-jnl",
        "mdpi": "MDPI 期刊模板", "frontiers": "Frontiers 期刊模板", "science": "Science 投稿模板",
    }
    _SHORT_EN = {
        "article_en": "English Academic Paper", "article_zh": "Chinese Academic Paper", "thesis_zh": "Chinese Thesis",
        "report": "Research Report / Thesis", "math_notes": "Math / Theorem Notes", "slides": "Academic Slides",
        "reading_zh": "Reading Notes", "cover_letter": "Cover Letter", "blank": "Minimal Blank",
        "lab_notebook_zh": "Lab Notebook", "chem_report_zh": "Chem / Bio Lab Report", "algo_notes_en": "Algorithm Notes",
        "data_report_zh": "Data Analysis Report", "lit_review_zh": "Literature Review", "exam_zh": "Exam / Problem Set",
        "poster_a1": "Academic Poster (A1)", "cv_en": "Academic CV", "apa_report_en": "APA Course Paper",
        "proposal_zh": "Research Proposal", "achemso_en": "ACS Chemistry Paper", "revtex_en": "APS Physics Paper",
        "mnras_en": "MNRAS Astronomy Paper", "amsart_en": "AMS Mathematics Paper", "twocol_conference_en": "Two-Column Conf. Paper",
        "mcm_zh": "MCM Modeling Paper", "ee_report_zh": "EE Lab Report", "med_report_zh": "Medical Research Report",
        "law_paper_zh": "Law Case Paper", "econ_report_zh": "Economics / Finance", "se_doc_zh": "Software Design Spec",
        "eng_design_zh": "Engineering Design",
        "ieee_journal": "IEEE Journal · IEEEtran", "ieee_conference": "IEEE Conference · IEEEtran",
        "elsevier_elsarticle": "Elsevier · elsarticle", "elsevier_cas_dc": "Elsevier CAS DC · cas-dc",
        "elsevier_cas_sc": "Elsevier CAS SC · cas-sc", "nature_sn": "Nature / Springer · sn-jnl",
        "mdpi": "MDPI Journal Template", "frontiers": "Frontiers Journal Template", "science": "Science Template",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        from . import poetry
        from .project import TEMPLATES
        self._recents: list[dict] = []
        self._recent_view = "grid"
        self._recent_limit = 6
        self.template_buttons: dict[str, QPushButton] = {}
        self.template_category = "all"

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        # Deliberately no outer QScrollArea: the launcher is a fixed, single-page
        # dashboard at every supported window size (minimum 1100 x 700).
        self.canvas = _WelcomeCanvas(self)
        root.addWidget(self.canvas)
        outer = QVBoxLayout(self.canvas)
        outer.setContentsMargins(30, 18, 30, 12)
        outer.setSpacing(0)

        # ---- top bar ----
        top = QHBoxLayout(); top.setSpacing(10)
        logo = QLabel(); lp = QPixmap(str(assets_dir() / "logo_256.png"))
        logo.setPixmap(lp.scaled(28, 28, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)); logo.setFixedSize(28, 28)
        top.addWidget(logo)
        brand = QLabel(APP_NAME); brand.setFont(theme.display_font(16, 600, 0.2)); brand.setStyleSheet(f"color: {theme.TEXT}; font-size: 16px;")
        top.addWidget(brand)
        sep = QLabel("·"); sep.setStyleSheet(f"color: {theme.FAINT}; font-size: 14px;")
        top.addWidget(sep)
        sub = QLabel(i18n.tr("学术排版工作台")); sub.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        top.addWidget(sub)
        top.addStretch(1)
        pill = QLabel("●  " + i18n.tr("轻量一体 · 本地运行 · 离线可用"))
        pill.setFont(theme.ui_font(9, 600)); pill.setStyleSheet(f"color: {theme.GREEN}; font-size: 9.5px; background: rgba(111,211,176,0.07); border: 1px solid rgba(111,211,176,0.24); border-radius: 10px; padding: 3px 9px;")
        top.addWidget(pill)
        top.addSpacing(2)
        top.addWidget(VersionBadge())
        outer.addLayout(top)
        outer.addSpacing(12)

        # ---- body: hero / recents / quote on the left, all templates on the right ----
        body = QHBoxLayout(); body.setSpacing(24)
        left_host = QWidget(); left_host.setMinimumWidth(360); left_host.setMaximumWidth(560)
        left = QVBoxLayout(left_host); left.setContentsMargins(0, 0, 0, 0); left.setSpacing(0)
        body.addWidget(left_host, 37)

        eyebrow = QLabel(i18n.tr("VOLTA  ·  学术排版工作台"))
        if i18n.is_en():
            eyebrow.setFont(theme.display_font(10, 600, 1.5))
        else:
            ef = theme.ui_font(10, 600); ef.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2); eyebrow.setFont(ef)
        eyebrow.setStyleSheet(f"color: {theme.GOLD}; font-size: 10px;")
        left.addWidget(eyebrow)
        left.addSpacing(6)
        if i18n.is_en():
            f_hero = theme.display_font(31, 600, -0.4)
            hero_1, hero_2 = "Write with rigor.", "Typeset with clarity."
        else:
            f_hero = theme.ui_font(32, 700); f_hero.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
            hero_1, hero_2 = "下笔有据，", "成稿有度。"
        l1 = QLabel(hero_1); l1.setFont(f_hero); l1.setStyleSheet(f"color: {theme.TEXT}; font-size: 31px;")
        left.addWidget(l1)
        l2 = QLabel(hero_2); l2.setFont(f_hero); l2.setStyleSheet(f"color: {theme.HERO_GRAD_2}; font-size: 31px;")
        left.addWidget(l2)
        left.addSpacing(8)
        desc = QLabel(i18n.tr("轻量化的本地 LaTeX 工作台：约 1 GB 一体集成精简 TinyTeX 引擎，内置补全提示、规则化编辑与可标注 PDF 阅读器，免配置、免安装，相较数 GB 级完整 TeX Live 更轻便。"))
        desc.setWordWrap(True); desc.setMaximumWidth(430); desc.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12px;")
        left.addWidget(desc)
        left.addSpacing(14)

        actions = QHBoxLayout(); actions.setSpacing(8)
        b_new = QPushButton("  " + i18n.tr("新建工程")); b_new.setIcon(icon("plus", theme.PRIMARY_TEXT, 15)); b_new.setIconSize(QSize(15, 15)); b_new.setProperty("variant", "primary"); b_new.setFixedHeight(38); b_new.setCursor(Qt.CursorShape.PointingHandCursor); b_new.setFont(theme.ui_font(11.5, 700)); b_new.setStyleSheet("padding: 0 11px;")
        b_open = QPushButton("  " + i18n.tr("打开工程")); b_open.setIcon(icon("folder-open", theme.TEXT, 15)); b_open.setIconSize(QSize(15, 15)); b_open.setProperty("variant", "secondary"); b_open.setFixedHeight(38); b_open.setCursor(Qt.CursorShape.PointingHandCursor); b_open.setFont(theme.ui_font(11.5, 600)); b_open.setStyleSheet("padding: 0 11px;")
        b_file = QPushButton("Open .tex" if i18n.is_en() else i18n.tr("打开 .tex 文件")); b_file.setProperty("variant", "ghost"); b_file.setFixedHeight(38); b_file.setCursor(Qt.CursorShape.PointingHandCursor)
        b_file.setStyleSheet(f"color: {theme.TEXT2}; padding: 0 6px; font-size: 11px;")
        b_new.clicked.connect(lambda: self.newProjectRequested.emit(""))
        b_open.clicked.connect(self.openProjectRequested.emit)
        b_file.clicked.connect(self.openFileRequested.emit)
        actions.addWidget(b_new); actions.addWidget(b_open); actions.addWidget(b_file); actions.addStretch(1)
        left.addLayout(actions)
        left.addSpacing(8)
        hint_text = ("Ctrl+N  New   ·   Ctrl+O  Open   ·   Ctrl+P  Quick Open") if i18n.is_en() else ("Ctrl+N  新建   ·   Ctrl+O  打开   ·   Ctrl+P  快速打开")
        hint = QLabel(hint_text); hint.setFont(theme.mono_font(9)); hint.setStyleSheet(f"color: {theme.FAINT}; font-size: 9px;")
        left.addWidget(hint)
        left.addSpacing(14)

        feats = QHBoxLayout(); feats.setSpacing(8)
        feats.addWidget(self._feature_pill("rocket", "轻量集成", "Lightweight", "约 1 GB 带引擎 · 免配环境" if not i18n.is_en() else "~1 GB with engine, zero setup"))
        feats.addWidget(self._feature_pill("sparkles", "编辑增强", "Editing", "补全提示 · 高亮 · 规则化" if not i18n.is_en() else "Completion, highlighting, rule-based editing"))
        feats.addWidget(self._feature_pill("pen", "PDF 标注", "PDF Notes", "阅读 · 搜索 · 圈画批注" if not i18n.is_en() else "Read, search and annotate PDFs"))
        feats.addStretch(1)
        left.addLayout(feats)
        left.addSpacing(18)

        # ---- recent projects (drag reorder + grid/list + delete; no scrollbar on home) ----
        recent_head = QHBoxLayout(); recent_head.setSpacing(6)
        rt = QLabel(i18n.tr("最近工程")); rt.setStyleSheet(f"color: {theme.TEXT}; font-size: 14px; font-weight: 700;")
        accent = QFrame(); accent.setFixedSize(20, 1); accent.setStyleSheet(f"background: {theme.GOLD}; border: none;")
        self.recent_count = QLabel("0"); self.recent_count.setFont(theme.mono_font(9.5, 500)); self.recent_count.setStyleSheet(f"color: {theme.MUTED};")
        recent_head.addWidget(rt); recent_head.addWidget(accent, 0, Qt.AlignmentFlag.AlignVCenter); recent_head.addWidget(self.recent_count); recent_head.addStretch(1)
        self.recent_more_btn = QPushButton(i18n.tr("全部")); self.recent_more_btn.setProperty("variant", "ghost"); self.recent_more_btn.setFixedHeight(28); self.recent_more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recent_more_btn.setStyleSheet(f"QPushButton {{ color: {theme.ACCENT_HOVER}; background: transparent; border: 1px solid {theme.BORDER}; border-radius: 7px; padding: 0 9px; font-size: 10.5px; }} QPushButton::menu-indicator {{ width: 0px; }}")
        self.recent_more_btn.hide()
        recent_head.addWidget(self.recent_more_btn)
        self.recent_remove_btn = QPushButton("Remove" if i18n.is_en() else i18n.tr("移除选中")); self.recent_remove_btn.setProperty("variant", "ghost"); self.recent_remove_btn.setFixedHeight(28); self.recent_remove_btn.setEnabled(False); self.recent_remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recent_remove_btn.setStyleSheet(f"QPushButton {{ color: {theme.TEXT2}; background: transparent; border: 1px solid {theme.BORDER}; border-radius: 7px; padding: 0 9px; font-size: 10.5px; }} QPushButton:disabled {{ color: {theme.FAINT}; border-color: {theme.BORDER_SOFT}; }}")
        self.recent_remove_btn.clicked.connect(self._remove_selected_recent)
        recent_head.addWidget(self.recent_remove_btn)
        self.recent_grid_btn = QPushButton(i18n.tr("框格")); self.recent_grid_btn.setCheckable(True); self.recent_grid_btn.setChecked(True); self.recent_grid_btn.setProperty("variant", "ghost"); self.recent_grid_btn.setFixedHeight(28); self.recent_grid_btn.setMinimumWidth(42); self.recent_grid_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recent_list_btn = QPushButton(i18n.tr("列表")); self.recent_list_btn.setCheckable(True); self.recent_list_btn.setProperty("variant", "ghost"); self.recent_list_btn.setFixedHeight(28); self.recent_list_btn.setMinimumWidth(42); self.recent_list_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        for b in (self.recent_grid_btn, self.recent_list_btn):
            b.setStyleSheet(f"QPushButton {{ color: {theme.TEXT2}; background: transparent; border: 1px solid {theme.BORDER}; border-radius: 7px; padding: 0 9px; font-size: 10.5px; }} QPushButton:checked {{ color: {theme.ACCENT_HOVER}; border-color: {theme.ACCENT}; background: {theme.rgba(0.07)}; }}")
            recent_head.addWidget(b)
        self.recent_grid_btn.clicked.connect(lambda: self._set_recent_view("grid", True))
        self.recent_list_btn.clicked.connect(lambda: self._set_recent_view("list", True))
        rt.setToolTip(i18n.tr("双击打开 · 拖动排序 · 选中后按删除或右键移除"))
        left.addLayout(recent_head)
        left.addSpacing(8)
        self.recent_list = RecentList()
        self.recent_list.setMinimumWidth(0)
        self.recent_list.openRequested.connect(self.openRecentRequested.emit)
        self.recent_list.removeRequested.connect(self.recentRemoveRequested.emit)
        self.recent_list.revealRequested.connect(self.recentRevealRequested.emit)
        self.recent_list.copyPathRequested.connect(self.recentCopyPathRequested.emit)
        self.recent_list.orderChanged.connect(self._on_visible_recent_order)
        self.recent_list.selectionCountChanged.connect(lambda n: self.recent_remove_btn.setEnabled(n > 0))
        self.recent_empty = QFrame(); self.recent_empty.setObjectName("Card"); self.recent_empty.setFixedHeight(56)
        el = QHBoxLayout(self.recent_empty); el.setContentsMargins(14, 8, 14, 8)
        emsg = QLabel("No recent projects yet. Start from a template or open a LaTeX folder." if i18n.is_en() else "还没有最近工程。从模板新建，或打开已有 LaTeX 文件夹。"); emsg.setWordWrap(True)
        emsg.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        el.addWidget(emsg); el.addStretch(1)
        left.addWidget(self.recent_empty)
        left.addWidget(self.recent_list)
        self.recent_empty.show(); self.recent_list.hide()

        left.addStretch(1)
        # ---- sonnet quote (one random line per app launch) ----
        try:
            quote = poetry.pick_quote()
            q_en = i18n.is_en()
            quote_box = QFrame(); quote_box.setObjectName("Card")
            ql = QHBoxLayout(quote_box); ql.setContentsMargins(14, 9, 14, 9); ql.setSpacing(10)
            bar = QFrame(); bar.setFixedSize(2, 30); bar.setStyleSheet(f"background: {theme.GOLD}; border: none; border-radius: 1px;")
            ql.addWidget(bar)
            qcol = QVBoxLayout(); qcol.setSpacing(3)
            qt = QLabel(quote["en"] if q_en else quote["zh"]); qt.setWordWrap(True)
            qt.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; font-style: italic; background: transparent; border: none;")
            qs = QLabel(quote["src_en"] if q_en else quote["src_zh"])
            qs.setStyleSheet(f"color: {theme.FAINT}; font-size: 9px; background: transparent; border: none;")
            qcol.addWidget(qt); qcol.addWidget(qs)
            self.quote_text = qt
            ql.addLayout(qcol, 1)
            quote_box.setToolTip(i18n.tr("每次打开软件随机展示一首十四行诗名句"))
            left.addWidget(quote_box)
        except Exception:
            pass

        # ---- right column: all templates, complete on one page, no scroll area ----
        right_host = QWidget(); right_host.setMinimumWidth(500)
        right = QVBoxLayout(right_host); right.setContentsMargins(0, 0, 0, 0); right.setSpacing(0)
        body.addWidget(right_host, 63)

        tpl_head = QHBoxLayout(); tpl_head.setSpacing(10)
        tlbl = QLabel(i18n.tr("从模板开始")); tlbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 14px; font-weight: 700;")
        from .project import TEMPLATES as _T
        self._tpl_total = len(_T)
        tcount = QLabel(i18n.tr(f"共 {self._tpl_total} 套模板，全部可用")); tcount.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        tpl_head.addWidget(tlbl); tpl_head.addWidget(tcount); tpl_head.addStretch(1)
        self.template_filter = QPushButton(i18n.tr("分类：全部模板")); self.template_filter.setProperty("variant", "ghost"); self.template_filter.setFixedHeight(30); self.template_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        self.template_filter.setStyleSheet(f"QPushButton {{ color: {theme.TEXT2}; background: {theme.rgba(0.028)}; border: 1px solid {theme.BORDER}; border-radius: 8px; padding: 0 12px; font-size: 11px; }}")
        self._tpl_categories = [
            ("all", "全部模板", "All Templates"), ("journal", "期刊 / 出版社模板", "Journal / Publisher"),
            ("zh", "中文写作", "Chinese Writing"), ("en", "英文学术", "English Academic"),
            ("slides", "演示与海报", "Slides & Poster"), ("other", "其他", "Other"),
        ]
        self._tpl_filter_menu = QMenu(self.template_filter)
        for cid, zh_label, en_label in self._tpl_categories:
            act = QAction(en_label if i18n.is_en() else i18n.tr(zh_label), self._tpl_filter_menu)
            act.triggered.connect(lambda _=False, c=cid, z=zh_label, e=en_label: self._set_template_category(c, e if i18n.is_en() else z))
            self._tpl_filter_menu.addAction(act)
        self.template_filter.setMenu(self._tpl_filter_menu)
        tpl_head.addWidget(self.template_filter)
        right.addLayout(tpl_head)
        right.addSpacing(10)

        self.template_host = QWidget()
        self.template_host.setMinimumWidth(0)
        self.template_host.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.template_grid = QGridLayout(self.template_host)
        self.template_grid.setContentsMargins(0, 0, 0, 0)
        self.template_grid.setHorizontalSpacing(8); self.template_grid.setVerticalSpacing(7)
        for c in range(4):
            self.template_grid.setColumnStretch(c, 1)
        right.addWidget(self.template_host)
        right.addStretch(1)
        outer.addLayout(body, 1)
        self._build_template_grid("all")

        outer.addSpacing(8)
        foot = QHBoxLayout(); foot.setSpacing(10)
        cp = QLabel(COPYRIGHT); cp.setStyleSheet(f"color: {theme.FAINT}; font-size: 9.5px;")
        vf = QLabel(f"v{APP_VERSION} · {APP_CODENAME} · {APP_CHANNEL}"); vf.setFont(theme.mono_font(8.5, 600)); vf.setStyleSheet(f"color: {theme.MUTED}; font-size: 8.5px;")
        cr = QLabel("TeX Live 2026 / TinyTeX   ·   PyMuPDF   ·   Qt 6"); cr.setFont(theme.mono_font(9)); cr.setStyleSheet(f"color: {theme.FAINT}; font-size: 9px;")
        foot.addWidget(cp); foot.addWidget(vf); foot.addStretch(1); foot.addWidget(cr)
        outer.addLayout(foot)

    def _feature_pill(self, icon_name: str, zh: str, en: str, tip: str) -> QFrame:
        pill = QFrame(); pill.setFixedHeight(30)
        pill.setStyleSheet(f"QFrame {{ background: {theme.rgba(0.038)}; border: 1px solid {theme.BORDER}; border-radius: 9px; }}")
        pl = QHBoxLayout(pill); pl.setContentsMargins(8, 0, 10, 0); pl.setSpacing(6)
        il = QLabel(); il.setPixmap(pixmap(icon_name, theme.GOLD, 13)); il.setStyleSheet("border:none;background:transparent;")
        pl.addWidget(il)
        tl = QLabel(en if i18n.is_en() else zh); tl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 10.5px; font-weight: 600; background: transparent; border: none;")
        pl.addWidget(tl)
        pill.setToolTip(tip)
        return pill

    # ---- template grid helpers ----
    @staticmethod
    def _template_category(key: str, tpl: dict) -> str:
        if tpl.get("journal_id"):
            return "journal"
        if key == "blank":
            return "other"
        title = str(tpl.get("title") or "")
        blob = f"{key} {title} {tpl.get('badge','')}".lower()
        if any(w in blob for w in ("slides", "beamer", "poster", "海报", "幻灯片")):
            return "slides"
        # English-layout templates whose display titles are localised in Chinese
        # must not fall through to the Chinese-writing bucket.
        if key.endswith("_en") or key in {
            "article_en", "report", "math_notes", "cover_letter", "cv_en",
            "apa_report_en", "algo_notes_en", "achemso_en", "revtex_en",
            "mnras_en", "amsart_en", "twocol_conference_en",
        }:
            return "en"
        if any("\u4e00" <= ch <= "\u9fff" for ch in title):
            return "zh"
        if tpl.get("engine") == "xelatex":
            return "zh"
        return "en"

    def _set_template_category(self, cid: str, label: str):
        self.template_category = cid or "all"
        en = i18n.is_en()
        disp = i18n.tr(str(label)) if en else str(label)
        self.template_filter.setText((f"Category: {disp}" if en else f"分类：{label}"))
        self._build_template_grid(self.template_category)

    def _template_label(self, key: str, tpl: dict) -> str:
        en = i18n.is_en()
        if en and key in self._SHORT_EN:
            return self._SHORT_EN[key]
        if not en and key in self._SHORT_ZH:
            return self._SHORT_ZH[key]
        return str(tpl.get("title_en") if en and tpl.get("title_en") else i18n.tr(tpl.get("title") or key))

    def _build_template_grid(self, category: str):
        from .project import TEMPLATES
        while self.template_grid.count():
            item = self.template_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.template_buttons = {}
        en = i18n.is_en()
        keys = []
        for key, tpl in TEMPLATES.items():
            if category == "all" or self._template_category(key, tpl) == category:
                keys.append(key)
        for i, key in enumerate(keys):
            tpl = TEMPLATES[key]
            title = tpl.get("title_en") if en and tpl.get("title_en") else i18n.tr(tpl.get("title") or key)
            desc = tpl.get("desc_en") if en and tpl.get("desc_en") else i18n.tr(tpl.get("desc") or "")
            label = self._template_label(key, tpl)
            btn = QPushButton(label)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumWidth(0)
            btn.setFixedHeight(34)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setToolTip(f"{title}\n{desc}")
            btn.setStyleSheet(
                f"QPushButton {{ text-align: center; padding: 0 8px; color: {theme.TEXT}; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER}; border-radius: 9px; font-size: 11px; }}"
                f"QPushButton:hover {{ color: {theme.TEXT}; border-color: {theme.ACCENT}; background: {theme.rgba(0.09)}; }}"
            )
            btn.clicked.connect(lambda _=False, k=key: self.newProjectRequested.emit(k))
            self.template_grid.addWidget(btn, i // 4, i % 4)
            self.template_buttons[key] = btn

    # ---- recent project helpers ----
    def set_recent_view_mode(self, mode: str):
        self._set_recent_view(mode, False)

    def _set_recent_view(self, mode: str, notify: bool):
        mode = "list" if str(mode).lower() == "list" else "grid"
        self._recent_view = mode
        self.recent_grid_btn.setChecked(mode == "grid")
        self.recent_list_btn.setChecked(mode == "list")
        self.set_recent(self._recents)
        if notify:
            self.recentViewChanged.emit(mode)

    def _remove_selected_recent(self):
        it = self.recent_list.currentItem()
        if it is not None:
            self.recentRemoveRequested.emit(str(it.data(Qt.ItemDataRole.UserRole) or ""))

    def _on_visible_recent_order(self, paths: list):
        shown = [str(p) for p in (paths or []) if p]
        known = [str(r.get("path") or "") for r in self._recents]
        merged = shown + [p for p in known if p and p not in shown]
        if merged:
            self.recentOrderChanged.emit(merged)

    def _rebuild_recent_more_menu(self):
        menu = QMenu(self.recent_more_btn)
        for r in self._recents:
            path = str(r.get("path") or "")
            name = r.get("name") or Path(path).name
            act = QAction(str(name), menu)
            act.setToolTip(path)
            act.triggered.connect(lambda _=False, p=path: self.openRecentRequested.emit(p))
            menu.addAction(act)
        self.recent_more_btn.setMenu(menu)

    def set_recent(self, recents: list[dict]):
        self._recents = [dict(r) for r in (recents or []) if r.get("path")]
        total = len(self._recents)
        self.recent_count.setText(str(total))
        self.recent_empty.setVisible(total == 0)
        self.recent_list.setVisible(total > 0)
        limit = 3 if self._recent_view == "list" else 6
        shown = self._recents[:limit]
        if shown:
            self.recent_list.set_items(shown, self._recent_view)
        else:
            self.recent_list.set_items([], self._recent_view)
        if total > limit:
            self.recent_more_btn.setText((f"All {total} ▾" if i18n.is_en() else f"全部 {total} ▾"))
            self._rebuild_recent_more_menu()
            self.recent_more_btn.show()
        else:
            self.recent_more_btn.hide()
        self.recent_remove_btn.setEnabled(False)

# ---------------------------------------------------------------------------
# Small input dialog
# ---------------------------------------------------------------------------
class InputDialog(BaseDialog):
    def __init__(self, parent, title: str, subtitle: str, label: str, text: str = "", placeholder: str = "", ok_text: str = "确定", icon_name: str = "edit"):
        super().__init__(parent, width=450, title=title, subtitle=subtitle, icon_name=icon_name)
        lbl = QLabel(label); lbl.setObjectName("FieldLabel")
        self.body.addWidget(lbl)
        self.edit = QLineEdit(text); self.edit.setPlaceholderText(placeholder); self.edit.setFixedHeight(38)
        self.body.addWidget(self.edit)
        self.error = QLabel(""); self.error.setStyleSheet(f"color: {theme.RED}; font-size: 11px;")
        self.error.hide(); self.body.addWidget(self.error)
        cancel = self.add_footer_button("取消", "ghost", 88); cancel.clicked.connect(self.reject)
        ok = self.add_footer_button(ok_text, "primary", 100); ok.clicked.connect(self._accept)
        self.ok_btn = ok
        self.edit.returnPressed.connect(self._accept)
        QTimer.singleShot(60, self._focus_edit)

    def _focus_edit(self):
        self.edit.setFocus()
        self.edit.selectAll()

    def set_error(self, message: str):
        self.error.setText(message)
        self.error.show()
        self.adjustSize()

    def _accept(self):
        self.accept()

    @staticmethod
    def ask(parent, title: str, subtitle: str, label: str, text: str = "", placeholder: str = "", ok_text: str = "确定", icon_name: str = "edit", validator=None) -> str | None:
        dlg = InputDialog(parent, title, subtitle, label, text, placeholder, ok_text, icon_name)
        if validator is not None:
            def _validate():
                value = dlg.edit.text().strip()
                msg = validator(value)
                if msg:
                    dlg.set_error(msg)
                    return
                dlg.accept()
            dlg.ok_btn.clicked.disconnect()
            dlg.ok_btn.clicked.connect(_validate)
            dlg.edit.returnPressed.disconnect()
            dlg.edit.returnPressed.connect(_validate)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            return dlg.edit.text().strip()
        return None