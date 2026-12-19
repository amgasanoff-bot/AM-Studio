from presets import PRESETS, get_preset_titles
from i18n import tr, get_lang, set_lang
from model_manager import ModelManagerDialog
from help_guide import build_help_tab
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AM-Studio  v1.1.12
=======================
Нативное десктопное приложение (PyQt6) — минималистичный генератор изображений
в стиле AMD Amuse (EZ Mode), работающее поверх консольного движка
stable-diffusion.cpp (sd-cli, Vulkan).

Требования:
    - Python 3.9+
    - PyQt6
    - исполняемый файл sd-cli (stable-diffusion.cpp)

Запуск:
    python3 am_studio.py
"""

import os
import hashlib
import sys
import re
import datetime
import shutil
import subprocess

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtGui import QDesktopServices, QPixmap
from PyQt6.QtCore import QUrl


# ----------------------------------------------------------------------------
# Путь / константы
# ----------------------------------------------------------------------------
APP_NAME = "AM-Studio"
APP_VERSION = "1.1.12"

import json
import urllib.request
import ssl
try:
    import certifi
    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl.create_default_context()

import threading

HOME = os.path.expanduser("~")
AM_DIR = os.path.join(HOME, "AM-Studio")
CONFIG_PATH = os.path.join(AM_DIR, "config.json")
DEFAULT_MODELS_DIR = os.path.join(AM_DIR, "models")

def _read_config() -> dict:
    try:
        if os.path.isfile(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.loads(f.read())
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}

def _write_config(updates: dict) -> None:
    os.makedirs(AM_DIR, exist_ok=True)
    data = _read_config()
    data.update(updates)
    tmp_path = CONFIG_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2))
    os.replace(tmp_path, CONFIG_PATH)

def _load_theme() -> str:
    t = str(_read_config().get("theme", "dark")).strip().lower()
    return t if t in ("dark", "gray", "light") else "dark"

CURRENT_THEME = _load_theme()

def _save_theme(theme: str) -> None:
    global CURRENT_THEME
    CURRENT_THEME = theme
    try:
        _write_config({"theme": theme})
    except Exception:
        pass

def _load_device() -> str:
    d = str(_read_config().get("device", "auto")).strip().lower()
    return d if d in ("auto", "cpu") else "auto"

def _save_device(dev: str) -> None:
    try:
        _write_config({"device": dev if dev in ("auto", "cpu") else "auto"})
    except Exception:
        pass

def _load_comfyui_dir() -> str:
    return str(_read_config().get("comfyui_dir", "")).strip()

def _comfyui_subdirs(kind: str) -> list[str]:
    base = _load_comfyui_dir()
    if not base or not os.path.isdir(base):
        return []
    m_root = os.path.join(base, "models") if os.path.isdir(os.path.join(base, "models")) else base
    mapping = {
        "models": ("unet", "diffusion_models", "checkpoints"),
        "vae": ("vae",),
        "llm": ("text_encoders", "clip"),
        "upscale": ("upscale_models",),
        "loras": ("loras",),
    }
    return [os.path.join(m_root, sub) for sub in mapping.get(kind, ()) if os.path.isdir(os.path.join(m_root, sub))]

def _load_models_dir() -> str:
    custom = str(_read_config().get("models_dir", "")).strip()
    return custom if custom else DEFAULT_MODELS_DIR

MODELS_DIR = _load_models_dir()
COMPONENTS_DIR = os.path.join(MODELS_DIR, "components")
LORAS_DIR = os.path.join(MODELS_DIR, "loras")
OUTPUTS_DIR = os.path.join(AM_DIR, "outputs")

MODEL_EXTS = (".gguf", ".safetensors")
COMPONENT_EXTS = (".gguf", ".safetensors", ".bin")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")

RESOLUTIONS = [
    ("res_1024", 1024, 1024),
    ("res_1216", 1216, 832),
    ("res_832", 832, 1216),
    ("res_768_fast", 768, 768),
    ("res_512_low", 512, 512),
    ("res_1536_banner", 1536, 512),
]


def ensure_dirs() -> None:
    """Автоматически создаёт рабочую структуру папок пользователя."""
    for d in (AM_DIR, MODELS_DIR, os.path.join(MODELS_DIR, "unet"), os.path.join(MODELS_DIR, "vae"), os.path.join(MODELS_DIR, "text_encoders"), os.path.join(MODELS_DIR, "upscale_models"), LORAS_DIR, OUTPUTS_DIR):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError as exc:  # pragma: no cover
            print(f"[AM-Studio] Не удалось создать папку {d}: {exc}", file=sys.stderr)


def find_sd_cli() -> str | None:
    """Кроссплатформенный поиск sd-cli (Linux / Windows / PyInstaller / PATH)."""
    exe_name = "sd-cli.exe" if sys.platform == "win32" else "sd-cli"
    here = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else here
    meipass = getattr(sys, "_MEIPASS", here)
    candidates = [
        os.path.join(app_dir, exe_name),
        os.path.join(meipass, exe_name),
        os.path.join(here, exe_name),
        "/usr/lib/am-studio/sd-cli",
        os.path.join(HOME, "AM-Studio-git", "stable-diffusion.cpp", "build", "bin", exe_name),
        shutil.which(exe_name),
    ]
    for cand in candidates:
        if cand and os.path.isfile(cand):
            if sys.platform == "win32" or os.access(cand, os.X_OK):
                return cand
    return None


def list_files(directory: str, exts: tuple) -> list[str]:
    """Список файлов с заданными расширениями, отсортированный по имени."""
    if not os.path.isdir(directory):
        return []
    out = []
    for name in os.listdir(directory):
        full = os.path.join(directory, name)
        if os.path.isfile(full) and name.lower().endswith(exts):
            out.append(full)
    out.sort(key=lambda p: os.path.basename(p).lower())
    return out


def ts_filename(prefix: str = "am") -> str:
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    return os.path.join(OUTPUTS_DIR, f"{prefix}_{stamp}.png")


# ----------------------------------------------------------------------------
# Сворачиваемый блок (для "Компоненты" и "Логи")
# ----------------------------------------------------------------------------

def ask_yes_no(parent, title: str, text: str) -> bool:
    dlg = QtWidgets.QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(360)
    lay = QtWidgets.QVBoxLayout(dlg)
    lay.setSpacing(14)
    lbl = QtWidgets.QLabel(text)
    lbl.setWordWrap(True)
    lay.addWidget(lbl)
    row = QtWidgets.QHBoxLayout()
    row.addStretch(1)
    btn_no = QtWidgets.QPushButton("Нет" if get_lang() == "ru" else "No")
    btn_yes = QtWidgets.QPushButton("Да" if get_lang() == "ru" else "Yes")
    btn_yes.setObjectName("primaryBtn")
    for b in (btn_no, btn_yes):
        b.setMinimumSize(88, 32)
    btn_no.clicked.connect(dlg.reject)
    btn_yes.clicked.connect(dlg.accept)
    row.addWidget(btn_no)
    row.addWidget(btn_yes)
    lay.addLayout(row)
    return dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted

class Collapsible(QtWidgets.QWidget):
    def __init__(self, title: str, parent=None, expanded: bool = False):
        super().__init__(parent)
        self.title = title
        self.setObjectName("collapsible")

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.header = QtWidgets.QToolButton()
        self.header.setObjectName("collapsibleHeader")
        self.header.setCheckable(True)
        self.header.setChecked(expanded)
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.header.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,
                                  QtWidgets.QSizePolicy.Policy.Fixed)
        self.header.setCursor(Qt.CursorShape.PointingHandCursor)

        self.container = QtWidgets.QWidget()
        self.content_layout = QtWidgets.QVBoxLayout(self.container)
        self.content_layout.setContentsMargins(4, 8, 4, 8)
        self.content_layout.setSpacing(8)

        outer.addWidget(self.header)
        outer.addWidget(self.container)

        self.header.toggled.connect(self._on_toggled)
        self._apply_text(expanded)
        self.container.setVisible(expanded)

    def _apply_text(self, on: bool) -> None:
        arrow = "▾" if on else "▸"
        self.header.setText(f" {arrow}  {self.title}")

    def _on_toggled(self, on: bool) -> None:
        self._apply_text(on)
        self.container.setVisible(on)

    def add_widget(self, w: QtWidgets.QWidget) -> None:
        self.content_layout.addWidget(w)


# ----------------------------------------------------------------------------
# Главное окно
# ----------------------------------------------------------------------------
def _build_diff_overlay_pixmap(before_pm: QtGui.QPixmap, after_pm: QtGui.QPixmap) -> QtGui.QPixmap:
    if before_pm is None or before_pm.isNull() or after_pm is None or after_pm.isNull():
        return QtGui.QPixmap()
    from PIL import Image, ImageChops, ImageFilter
    def _qpm_to_pil(pm: QtGui.QPixmap) -> Image.Image:
        qimg = pm.toImage().convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
        w, h = qimg.width(), qimg.height()
        ptr = qimg.bits()
        ptr.setsize(h * qimg.bytesPerLine())
        return Image.frombuffer("RGBA", (w, h), bytes(ptr), "raw", "RGBA", qimg.bytesPerLine(), 1).convert("RGB")
    im_b = _qpm_to_pil(before_pm)
    im_a = _qpm_to_pil(after_pm)
    if im_b.size != im_a.size:
        im_b = im_b.resize(im_a.size, Image.Resampling.BILINEAR)
    diff = ImageChops.difference(im_b, im_a).convert("L")
    diff = diff.filter(ImageFilter.GaussianBlur(radius=1.2))
    mask = diff.point(lambda p: 0 if p < 14 else min(215, int((p - 14) * 3.2)))
    tint = Image.new("RGBA", im_a.size, (255, 68, 92, 0))
    tint.putalpha(mask)
    comp = Image.alpha_composite(im_a.convert("RGBA"), tint)
    raw = comp.tobytes("raw", "RGBA")
    out_qimg = QtGui.QImage(raw, comp.width, comp.height, comp.width * 4, QtGui.QImage.Format.Format_RGBA8888).copy()
    return QtGui.QPixmap.fromImage(out_qimg)

class CompareImageView(QtWidgets.QLabel):
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.before_pixmap = None
        self.after_pixmap = None
        self.split_enabled = False
        self.split_ratio = 0.5
        self._dragging = False
        self._panning = False
        self._pan_start = QtCore.QPointF()
        self._zoom = 1.0
        self._pan = QtCore.QPointF(0.0, 0.0)
        self.brush_mode = False
        self.brush_size = 36
        self.brush_softness = 0.65
        self._brushing = False
        self._last_brush_pt = None
        self._cursor_pos = None
        self._brush_mask = None
        self._brush_undo = []
        self._brush_composited = None
        self.on_brush_changed = None
        self.setMouseTracking(True)

    def set_brush_mode(self, enabled: bool) -> None:
        self.brush_mode = bool(enabled)
        if self.brush_mode:
            self._ensure_brush_mask()
        self.update()

    def clear_brush(self) -> None:
        self._brush_mask = None
        self._brush_undo.clear()
        self._brush_composited = None
        self._cmp_cache_key = None
        self.update()

    def undo_brush(self) -> bool:
        if not self._brush_undo:
            return False
        self._brush_mask = self._brush_undo.pop()
        self._rebuild_brush_composite()
        self.update()
        return True

    def _ensure_brush_mask(self) -> None:
        pm = self.after_pixmap
        if pm is None or pm.isNull():
            return
        if self._brush_mask is None or self._brush_mask.size() != pm.size():
            self._brush_mask = QtGui.QImage(pm.size(), QtGui.QImage.Format.Format_Alpha8)
            self._brush_mask.fill(0)
            self._brush_undo.clear()
            self._brush_composited = None

    def reset_zoom(self) -> None:
        self._zoom = 1.0
        self._pan = QtCore.QPointF(0.0, 0.0)
        self.update()

    def set_compare(self, before, after, enabled: bool) -> None:
        self.before_pixmap = before
        self.after_pixmap = after
        self.split_enabled = bool(enabled and before and not before.isNull() and after and not after.isNull())
        self.update()

    def _rebuild_brush_composite(self) -> None:
        if self._brush_mask is None or self.before_pixmap is None or self.after_pixmap is None:
            self._brush_composited = None
            return
        w, h = self.after_pixmap.width(), self.after_pixmap.height()
        b_scaled = self.before_pixmap.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        masked_src = QtGui.QImage(w, h, QtGui.QImage.Format.Format_ARGB32_Premultiplied)
        masked_src.fill(Qt.GlobalColor.transparent)
        p1 = QtGui.QPainter(masked_src)
        p1.drawPixmap(0, 0, b_scaled)
        p1.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_DestinationIn)
        p1.drawImage(0, 0, self._brush_mask)
        p1.end()
        res = self.after_pixmap.toImage().convertToFormat(QtGui.QImage.Format.Format_ARGB32_Premultiplied)
        p2 = QtGui.QPainter(res)
        p2.drawImage(0, 0, masked_src)
        p2.end()
        self._brush_composited = QtGui.QPixmap.fromImage(res)
        self._cmp_cache_key = None

    def _widget_to_img_pt(self, pos: QtCore.QPointF):
        r = self._image_rect()
        if r.width() <= 0 or r.height() <= 0 or self.after_pixmap is None:
            return None
        ix = (pos.x() - r.left()) * self.after_pixmap.width() / r.width()
        iy = (pos.y() - r.top()) * self.after_pixmap.height() / r.height()
        return QtCore.QPointF(ix, iy)

    def _paint_brush_stroke(self, p0: QtCore.QPointF, p1: QtCore.QPointF) -> None:
        self._ensure_brush_mask()
        if self._brush_mask is None:
            return
        r = self._image_rect()
        scale = self.after_pixmap.width() / max(1.0, float(r.width()))
        rad = max(2.0, (self.brush_size * 0.5) * scale)
        pt = QtGui.QPainter(self._brush_mask)
        pt.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        pt.setPen(Qt.PenStyle.NoPen)
        dx, dy = p1.x() - p0.x(), p1.y() - p0.y()
        dist = (dx * dx + dy * dy) ** 0.5
        steps = max(1, int(dist / max(1.0, rad * 0.25)))
        inner = max(0.0, 1.0 - self.brush_softness)
        for i in range(steps + 1):
            t = i / steps
            cx, cy = p0.x() + dx * t, p0.y() + dy * t
            grad = QtGui.QRadialGradient(cx, cy, rad)
            grad.setColorAt(0.0, QtGui.QColor(255, 255, 255, 255))
            grad.setColorAt(inner, QtGui.QColor(255, 255, 255, 255))
            grad.setColorAt(1.0, QtGui.QColor(255, 255, 255, 0))
            pt.setBrush(QtGui.QBrush(grad))
            pt.drawEllipse(QtCore.QPointF(cx, cy), rad, rad)
        pt.end()
        self._rebuild_brush_composite()

    def _active_pm(self):
        if self._brush_composited is not None and not self._brush_composited.isNull():
            return self._brush_composited
        return self.after_pixmap if (self.after_pixmap and not self.after_pixmap.isNull()) else self.pixmap()

    def _image_rect(self) -> QtCore.QRect:
        pm = self._active_pm()
        if pm is None or pm.isNull():
            return self.rect()
        base = pm.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        w = max(1, int(round(base.width() * self._zoom)))
        h = max(1, int(round(base.height() * self._zoom)))
        cx = (self.width() - w) // 2 + int(round(self._pan.x()))
        cy = (self.height() - h) // 2 + int(round(self._pan.y()))
        return QtCore.QRect(cx, cy, w, h)

    def _clamp_pan(self) -> None:
        if self._zoom <= 1.0:
            self._pan = QtCore.QPointF(0.0, 0.0)
            return
        pm = self._active_pm()
        if pm is None or pm.isNull():
            return
        base = pm.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        mx = max(0.0, (base.width() * self._zoom - self.width()) * 0.5 + 40.0)
        my = max(0.0, (base.height() * self._zoom - self.height()) * 0.5 + 40.0)
        self._pan.setX(max(-mx, min(mx, self._pan.x())))
        self._pan.setY(max(-my, min(my, self._pan.y())))

    def _update_ratio(self, x: float) -> None:
        r = self._image_rect()
        if r.width() > 0:
            self.split_ratio = max(0.02, min(0.98, (x - r.left()) / r.width()))
            self.update()

    def wheelEvent(self, e) -> None:
        pm = self._active_pm()
        if pm is None or pm.isNull() or e.angleDelta().y() == 0:
            return super().wheelEvent(e)
        old_z = self._zoom
        new_z = max(1.0, min(8.0, old_z * (1.2 if e.angleDelta().y() > 0 else 1.0 / 1.2)))
        if new_z < 1.03:
            return self.reset_zoom()
        pos = e.position()
        c = QtCore.QPointF(self.width() * 0.5, self.height() * 0.5)
        self._zoom = new_z
        self._pan = pos - c - (pos - c - self._pan) * (new_z / old_z)
        self._clamp_pan()
        self.update()

    def mouseDoubleClickEvent(self, e) -> None:
        if self._zoom > 1.0:
            return self.reset_zoom()
        super().mouseDoubleClickEvent(e)
    def mousePressEvent(self, e) -> None:
        if self.brush_mode and e.button() == Qt.MouseButton.LeftButton and self.before_pixmap and self.after_pixmap:
            pt = self._widget_to_img_pt(e.position())
            if pt is not None:
                self._ensure_brush_mask()
                if self._brush_mask is not None:
                    if len(self._brush_undo) >= 15:
                        self._brush_undo.pop(0)
                    self._brush_undo.append(self._brush_mask.copy())
                self._brushing = True
                self._last_brush_pt = pt
                self._paint_brush_stroke(pt, pt)
                if callable(self.on_brush_changed):
                    self.on_brush_changed()
                self.update()
                return
        r = self._image_rect()
        sx = r.left() + int(r.width() * self.split_ratio)
        if self.split_enabled and abs(e.position().x() - sx) <= 16 and e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_ratio(e.position().x())
            self.setCursor(Qt.CursorShape.SplitHCursor)
            return
        if self._zoom > 1.0 and e.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            self._panning = True
            self._pan_start = e.position() - self._pan
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if self.split_enabled and e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_ratio(e.position().x())
            self.setCursor(Qt.CursorShape.SplitHCursor)
            return
        super().mousePressEvent(e)

    def leaveEvent(self, e) -> None:
        self._cursor_pos = None
        if self.brush_mode:
            self.update()
        super().leaveEvent(e)

    def mouseMoveEvent(self, e) -> None:
        self._cursor_pos = e.position()
        if self._brushing and self.brush_mode:
            pt = self._widget_to_img_pt(e.position())
            if pt is not None and self._last_brush_pt is not None:
                self._paint_brush_stroke(self._last_brush_pt, pt)
                self._last_brush_pt = pt
            self.update()
            return
        if self._dragging:
            return self._update_ratio(e.position().x())
        if self._panning:
            self._pan = e.position() - self._pan_start
            self._clamp_pan()
            return self.update()
        r = self._image_rect()
        sx = r.left() + int(r.width() * self.split_ratio)
        if self.split_enabled and abs(e.position().x() - sx) <= 16:
            self.setCursor(Qt.CursorShape.SplitHCursor)
        elif self._zoom > 1.0:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e) -> None:
        if self._brushing:
            self._brushing = False
            self._last_brush_pt = None
            self.update()
            return
        if self._dragging or self._panning:
            self._dragging = self._panning = False
            self.setCursor(Qt.CursorShape.OpenHandCursor if self._zoom > 1.0 else Qt.CursorShape.ArrowCursor)
            return
        super().mouseReleaseEvent(e)

    def paintEvent(self, e) -> None:
        pm = self._active_pm()
        has_comp = bool(self._brush_composited is not None and not self._brush_composited.isNull())
        if pm is None or pm.isNull() or (not self.split_enabled and self._zoom <= 1.0 and not has_comp and not self.brush_mode):
            return super().paintEvent(e)
        pt = QtGui.QPainter(self)
        pt.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
        r = self._image_rect()
        if r.width() <= 0 or r.height() <= 0:
            return pt.end()
        if not self.split_enabled:
            pt.drawPixmap(r, pm)
        else:
            ck = (r.width(), r.height(), self.before_pixmap.cacheKey(), self.after_pixmap.cacheKey())
            if getattr(self, "_cmp_cache_key", None) != ck:
                self._cmp_b_sc = self.before_pixmap.scaled(r.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self._cmp_a_sc = self.after_pixmap.scaled(r.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self._cmp_cache_key = ck
            sw = int(r.width() * self.split_ratio)
            sx = r.left() + sw
            pt.drawPixmap(r.topLeft(), self._cmp_a_sc)
            if sw > 0:
                pt.drawPixmap(QtCore.QRect(r.left(), r.top(), sw, r.height()), self._cmp_b_sc, QtCore.QRect(0, 0, sw, r.height()))
            pt.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 230), 2))
            pt.drawLine(sx, r.top(), sx, r.bottom())
            cy = max(r.top() + 18, min(r.bottom() - 18, self.height() // 2))
            pt.setBrush(QtGui.QColor(24, 26, 31, 220))
            pt.drawEllipse(QtCore.QPoint(sx, cy), 15, 15)
            pt.drawText(QtCore.QRect(sx - 15, cy - 15, 30, 30), Qt.AlignmentFlag.AlignCenter, "◀▶")
        if self.brush_mode and self._cursor_pos is not None:
            rad = self.brush_size * 0.5
            pt.setBrush(Qt.BrushStyle.NoBrush)
            pt.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 170), 3))
            pt.drawEllipse(self._cursor_pos, rad, rad)
            pt.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 235), 1.5))
            pt.drawEllipse(self._cursor_pos, rad, rad)
        if self._zoom > 1.0:
            badge = QtCore.QRect(12, 12, 64, 24)
            pt.setPen(Qt.PenStyle.NoPen)
            pt.setBrush(QtGui.QColor(20, 22, 27, 200))
            pt.drawRoundedRect(badge, 6, 6)
            pt.setPen(QtGui.QColor(255, 255, 255, 235))
            pt.drawText(badge, Qt.AlignmentFlag.AlignCenter, f"{self._zoom:.1f}x")
        pt.end()


class ArrowSpinBox(QtWidgets.QSpinBox):
    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        col = QtGui.QColor("#374151") if CURRENT_THEME == "light" else QtGui.QColor("#cfd2d6")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(col)
        w, h = self.width(), self.height()
        cx = w - 13
        cy_up = h // 2 - 4
        cy_dn = h // 2 + 4
        up_poly = QtGui.QPolygon([
            QtCore.QPoint(cx - 4, cy_up + 2),
            QtCore.QPoint(cx + 4, cy_up + 2),
            QtCore.QPoint(cx, cy_up - 2),
        ])
        dn_poly = QtGui.QPolygon([
            QtCore.QPoint(cx - 4, cy_dn - 2),
            QtCore.QPoint(cx + 4, cy_dn - 2),
            QtCore.QPoint(cx, cy_dn + 2),
        ])
        painter.drawPolygon(up_poly)
        painter.drawPolygon(dn_poly)
        painter.end()


class ArrowComboBox(QtWidgets.QComboBox):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(120)

    def showPopup(self) -> None:
        menu = QtWidgets.QMenu(self)
        menu.setMinimumWidth(max(self.width(), 260))
        if self.count() == 0:
            empty_txt = tr("no_models_menu")
            act = menu.addAction(empty_txt)
            act.setEnabled(False)
            menu.exec(self.mapToGlobal(QtCore.QPoint(0, self.height())))
            menu.deleteLater()
            return
        cur = self.currentIndex()
        for i in range(self.count()):
            txt = self.itemText(i)
            act = menu.addAction(txt)
            act.setCheckable(True)
            act.setChecked(i == cur)
            act.triggered.connect(lambda _checked=False, idx=i: self.setCurrentIndex(idx))
        menu.exec(self.mapToGlobal(QtCore.QPoint(0, self.height())))
        menu.deleteLater()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        bg_c = "#e8eaef" if CURRENT_THEME == "light" else ("#6b6b6b" if CURRENT_THEME == "gray" else "#22252a")
        fg_c = "#374151" if CURRENT_THEME == "light" else ("#f0f0f0" if CURRENT_THEME == "gray" else "#c0c4cc")
        painter.fillRect(self.width() - 26, 2, 24, self.height() - 4, QtGui.QColor(bg_c))
        painter.setPen(QtGui.QColor(fg_c))
        painter.drawText(QtCore.QRect(self.width() - 26, 0, 22, self.height()), Qt.AlignmentFlag.AlignCenter, "▾")
        painter.end()


class MainWindow(QtWidgets.QMainWindow):
    def _auto_select_components(self):
        model_name = self.model_combo.currentText().lower()
        def pick(cb, must_have, exclude=""):
            for i in range(cb.count()):
                t = cb.itemText(i).lower()
                if must_have in t and (not exclude or exclude not in t):
                    cb.setCurrentIndex(i)
                    return
        if "flux1" in model_name or "flux.1" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "ae.safetensors")
            pick(self.clip_combo, "clip_l")
            pick(self.llm_combo, "t5xxl")
        elif "klein-4b" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "flux2")
            pick(self.llm_combo, "qwen3-4b")
        elif "klein-9b" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "flux2")
            pick(self.llm_combo, "qwen3-8b")
        elif "fibo2" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "flux2")
            pick(self.llm_combo, "qwen3vl-4b", "mmproj")
            pick(self.llmvision_combo, "mmproj")
        elif "flux3" in model_name or "flux-3" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "flux2")
            pick(self.llm_combo, "qwen3vl-4b", "mmproj")
        elif ("flux1" in model_name or "flux.1" in model_name) and ("krea" in model_name):
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "ae.safetensors")
            pick(self.llm_combo, "qwen3vl-4b", "mmproj")
        elif "krea2" in model_name or "krea-2" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "qwen_image_vae")
            pick(self.llm_combo, "qwen3vl-4b", "mmproj")
        elif "iris-3b" in model_name or "iris_3b" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.llm_combo, "qwen3vl-4b", "mmproj")
        elif "minimax" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "minimax")
            pick(self.llm_combo, "qwen3vl_32b_minimax_h3", "vae")
        elif "z_image" in model_name or "z-image" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "ae.safetensors")
            pick(self.llm_combo, "qwen3-4b")
        elif "qwen" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "qwen")
            if any(k in model_name for k in ("2509", "2511", "1.0", "1_0")) and ("2.1" not in model_name) and ("2_1" not in model_name):
                pick(self.llm_combo, "qwen2.5", "mmproj")
                pick(self.llmvision_combo, "mmproj-qwen2.5")
            else:
                pick(self.llm_combo, "qwen3vl-8b", "mmproj")
                pick(self.llmvision_combo, "mmproj-qwen3vl-8b")
        elif "ideogram" in model_name:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
            pick(self.vae_combo, "flux2")
            pick(self.llm_combo, "qwen3vl-8b", "mmproj")
            pick(self.llmvision_combo, "mmproj-qwen3vl-8b")
        else:
            for cb in (self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo):
                cb.setCurrentIndex(0)
        is_modern = ("fibo2" in model_name) or ("flux" in model_name) or ("qwen" in model_name) or ("ideogram" in model_name) or ("z_image" in model_name) or ("z-image" in model_name) or ("krea2" in model_name) or ("krea-2" in model_name) or ("iris-3b" in model_name) or ("iris_3b" in model_name) or ("minimax" in model_name)
        if hasattr(self, "neg_block"):
            self.neg_block.setVisible(not is_modern)
        if hasattr(self, "strength_widget"):
            self.strength_widget.setVisible(self.btn_edit.isChecked() and not is_modern)
    def __init__(self):
        super().__init__()
        ensure_dirs()

        self.sd_cli = find_sd_cli()
        self.input_image_path: str | None = None
        self.current_image_path: str | None = None
        self.current_pixmap: QPixmap | None = None
        self._progress_done = False
        self._gen_id = 0
        self._gen_id = getattr(self, "_gen_id", 0) + 1
        self._batch_active = False
        self._batch_files = []
        self._batch_queue = []
        self._batch_folder_path = None
        self._batch_dst_dir = None
        self._batch_total = 0
        self._batch_done = 0
        self._batch_failed = 0
        self._batch_uid = ""
        self._batch_mode = "edit"
        self._batch_auto_up2 = False

        self.setAcceptDrops(True)
        self.setWindowTitle(f"{APP_NAME}  {APP_VERSION}")
        self.resize(1280, 800)

        self._build_ui()
        self.refresh_models()
        self.refresh_components()
        self._auto_select_components()
        self.refresh_gallery()

        if not self.sd_cli:
            self.statusBar().showMessage(
                "⚠ Исполняемый файл sd-cli не найден. Установите stable-diffusion.cpp или положите sd-cli рядом со скриптом." if get_lang() == "ru" else "⚠ sd-cli executable not found. Install stable-diffusion.cpp or place sd-cli next to the app.", 8000)
        else:
            self.statusBar().showMessage(tr("backend_lbl", path=self.sd_cli))

        for cb in (self.model_combo, self.vae_combo, self.clip_combo, self.llm_combo, self.llmvision_combo, self.res_combo):
            cb.setMinimumWidth(140)
        self.model_combo.currentIndexChanged.connect(self._auto_select_components)
        self._apply_placeholder()

    # ------------------------------------------------------------------ UI --
    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QHBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        root.addWidget(self._build_left_panel())
        root.addWidget(self._build_center(), stretch=1)
        root.addWidget(self._build_right_panel())
        self._bind_i18n_texts()

    def _row(self, *widgets) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        lay = QtWidgets.QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        for x in widgets:
            lay.addWidget(x)
        return w

    def _label(self, text: str, obj: str = "", key: str = "") -> QtWidgets.QLabel:
        l = QtWidgets.QLabel(tr(key) if key else text)
        if key:
            l.setProperty("_tr_key", key)
        if obj:
            l.setObjectName(obj)
        return l

    def _build_left_panel(self) -> QtWidgets.QWidget:
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedWidth(420 if sys.platform == 'win32' else 400)

        body = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(body)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(10)

        # --- Заголовок ---
        head = QtWidgets.QLabel(f"  {APP_NAME}  ·  {APP_VERSION}")
        head.setObjectName("appTitle")
        self.lang_btn = self._btn("EN" if get_lang() == "ru" else "RU", lambda: self._switch_language_live("en" if get_lang() == "ru" else "ru"))
        self.lang_btn.setFixedSize(48, 28)
        self.lang_btn.setStyleSheet("padding: 0px; font-weight: bold;")
        self.lang_btn.setToolTip("Switch language / Сменить язык (RU/EN)")
        settings_btn = self._btn("⚙", lambda: self.show_settings(0))
        settings_btn.setFixedSize(30, 28)
        settings_btn.setStyleSheet("padding: 0px; font-size: 14px;")
        settings_btn.setToolTip("Настройки / Settings")
        help_btn = self._btn("?", lambda: self.show_settings(3))
        help_btn.setFixedSize(30, 28)
        help_btn.setStyleSheet("padding: 0px; font-weight: bold;")
        help_btn.setToolTip("Справка / Help")
        v.addWidget(self._row(head, self.lang_btn, settings_btn, help_btn))

        # --- Модель ---
        self.base_model_block = QtWidgets.QWidget()
        bm_v = QtWidgets.QVBoxLayout(self.base_model_block)
        bm_v.setContentsMargins(0, 0, 0, 0)
        bm_v.setSpacing(8)
        bm_v.addWidget(self._label("", "groupTitle", key="main_model"))
        self.model_combo = ArrowComboBox()
        self.model_combo.setMinimumHeight(32)
        btn_ref = self._btn("↻", self.refresh_models)
        btn_ref.setFixedSize(34, 32)
        btn_ref.setStyleSheet("padding:0px; font-size:15px;")
        btn_ref.setToolTip(tr("refresh"))
        btn_dir = self._btn("📁", self.open_models_dir)
        btn_dir.setFixedSize(34, 32)
        btn_dir.setStyleSheet("padding:0px; font-size:14px;")
        btn_dir.setToolTip(tr("open_models"))
        btn_m_info = self._btn("?", self._show_selected_model_info)
        btn_m_info.setFixedSize(30, 32)
        btn_m_info.setStyleSheet("padding:0px; font-weight:bold; font-size:14px;")
        btn_m_info.setToolTip("Справка по выбранной модели" if get_lang() == "ru" else "Selected model guide")
        m_row = QtWidgets.QHBoxLayout()
        m_row.setContentsMargins(0, 0, 0, 0)
        m_row.setSpacing(6)
        m_row.addWidget(self.model_combo, 1)
        m_row.addWidget(btn_m_info)
        m_row.addWidget(btn_ref)
        m_row.addWidget(btn_dir)
        bm_v.addLayout(m_row)
        dl_b = self._btn("", self.open_model_manager, key="dl_models")
        dl_b.setObjectName("primaryBtn")
        bm_v.addWidget(dl_b)
        self.models_hint = QtWidgets.QLabel("")
        self.models_hint.setObjectName("hint")
        self.models_hint.setWordWrap(True)
        self.models_hint.hide()
        v.addWidget(self.base_model_block)

        # --- Режим ---
        v.addWidget(self._label("", "groupTitle", key="mode"))
        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.btn_txt = self._btn("", key="mode_create")
        self.btn_txt.setCheckable(True)
        self.btn_edit = self._btn("", key="mode_edit")
        self.btn_edit.setCheckable(True)
        self.btn_upscale_mode = self._btn("", key="mode_upscale")
        self.btn_upscale_mode.setCheckable(True)
        self.btn_txt.setChecked(True)
        self.btn_txt.clicked.connect(lambda: self.set_mode("txt"))
        self.btn_edit.clicked.connect(lambda: self.set_mode("edit"))
        self.btn_upscale_mode.clicked.connect(lambda: self.set_mode("upscale"))
        self.mode_group.addButton(self.btn_txt)
        self.mode_group.addButton(self.btn_edit)
        self.mode_group.addButton(self.btn_upscale_mode)
        v.addWidget(self._row(self.btn_txt, self.btn_edit, self.btn_upscale_mode))

        # --- Блок tr("img2img") ---
        self.edit_block = QtWidgets.QWidget()
        ev = QtWidgets.QVBoxLayout(self.edit_block)
        ev.setContentsMargins(0, 4, 0, 0)
        ev.setSpacing(8)
        photo_row = QtWidgets.QHBoxLayout()
        photo_row.setContentsMargins(0, 0, 0, 0)
        photo_row.setSpacing(8)
        self.input_thumb = QtWidgets.QLabel("🖼")
        self.input_thumb.setFixedSize(44, 44)
        self.input_thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input_thumb.setStyleSheet("background:#181a1f; border:1px solid #353942; border-radius:6px; color:#7f8590; font-size:16px;")
        self.input_label = QtWidgets.QLabel("Фото не выбрано" if get_lang() == "ru" else "No photo selected")
        self.input_label.setObjectName("hint")
        self.input_label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        self.input_label.setWordWrap(True)
        self.btn_choose_photo = self._btn("", self.choose_input_image, key="choose_short")
        self.btn_choose_photo.setMinimumHeight(32)
        self.btn_clear_photo = self._btn("✕", self.clear_input_image)
        self.btn_clear_photo.setFixedSize(30, 32)
        self.btn_clear_photo.setStyleSheet("padding:0px; font-size:13px;")
        self.btn_clear_photo.setToolTip(tr("tip_clear_in"))
        self.btn_clear_photo.setVisible(False)
        photo_row.addWidget(self.input_thumb)
        photo_row.addWidget(self.input_label, 1)
        self.btn_batch_folder = self._btn("", self.open_batch_dialog, key="batch_btn")
        self.btn_batch_folder.setToolTip(tr("tip_batch"))
        photo_row.addWidget(self.btn_choose_photo)
        photo_row.addWidget(self.btn_batch_folder)
        photo_row.addWidget(self.btn_clear_photo)
        ev.addLayout(photo_row)
        self.extra_refs = [None, None]
        self.refs_bar = QtWidgets.QWidget()
        rr = QtWidgets.QHBoxLayout(self.refs_bar)
        rr.setContentsMargins(0, 0, 0, 0)
        rr.setSpacing(6)
        self._ref_btns = []
        self._ref_clrs = []
        for idx in range(2):
            lbl_txt = f"+ Фото {idx+2}" if get_lang() == "ru" else f"+ Ref {idx+2}"
            b_add = self._btn(lbl_txt, lambda _=False, i=idx: self._choose_extra_ref(i))
            b_add.setMinimumHeight(26)
            b_add.setStyleSheet("padding: 2px 8px; font-size: 12px;")
            b_clr = self._btn("✕", lambda _=False, i=idx: self._clear_extra_ref(i))
            b_clr.setFixedSize(26, 26)
            b_clr.setStyleSheet("padding: 0px; font-size: 12px;")
            b_clr.setVisible(False)
            self._ref_btns.append(b_add)
            self._ref_clrs.append(b_clr)
            rr.addWidget(b_add, 1)
            rr.addWidget(b_clr)
        self.refs_bar.setVisible(False)
        ev.addWidget(self.refs_bar)
        self.strength_slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.strength_slider.setRange(1, 10)
        self.strength_slider.setValue(5)
        self.strength_slider.setTickPosition(QtWidgets.QSlider.TickPosition.TicksBelow)
        self.strength_val = self._label("0.50", "sliderValue")
        self.strength_slider.valueChanged.connect(
            lambda i: self.strength_val.setText(f"{i/10:.2f}"))
        self.strength_widget = QtWidgets.QWidget()
        sl = QtWidgets.QHBoxLayout(self.strength_widget)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(self._label("Strength", ""))
        sl.addWidget(self.strength_slider, 1)
        sl.addWidget(self.strength_val)
        ev.addWidget(self.strength_widget)
        self.hd_tiles_chk = QtWidgets.QCheckBox("🧩 HD по фрагментам" if get_lang() == "ru" else "🧩 HD Tiled Restore")
        self.hd_tiles_chk.setVisible(False)
        self.hd_tiles_chk.setToolTip(tr("tip_hd"))
        self.hd_tiles_chk.toggled.connect(self._on_hd_tiles_toggled)
        ev.addWidget(self.hd_tiles_chk)
        self.edit_block.setVisible(False)
        if hasattr(self, "strength_widget"):
            m = self.model_combo.currentText().lower()
            self.strength_widget.setVisible(self.btn_edit.isChecked() and ("fibo2" not in m) and ("flux" not in m))
        v.addWidget(self.edit_block)
        self.upscale_block = QtWidgets.QWidget()
        uv = QtWidgets.QVBoxLayout(self.upscale_block)
        uv.setContentsMargins(0, 4, 0, 0)
        uv.setSpacing(8)
        uv.addWidget(self._label("", "groupTitle", key="upscaler_model"))
        self.upscaler_combo = ArrowComboBox()
        self.upscaler_combo.setMinimumHeight(32)
        btn_up_dl = self._btn("⬇", self.open_model_manager)
        btn_up_dl.setFixedSize(34, 32)
        btn_up_dl.setStyleSheet("padding:0px; font-size:14px;")
        btn_up_dl.setToolTip(tr("dl_models"))
        uv.addWidget(self._row(self.upscaler_combo, btn_up_dl))
        uv.addWidget(self._label("", "groupTitle", key="upscale_factor"))
        self.up_scale_group = QtWidgets.QButtonGroup(self)
        self.up_scale_group.setExclusive(True)
        self.btn_up_2x_mode = self._btn("", key="up_2x")
        self.btn_up_4x_mode = self._btn("", key="up_4x")
        self.btn_up_2x_mode.setCheckable(True)
        self.btn_up_4x_mode.setCheckable(True)
        self.btn_up_2x_mode.setChecked(True)
        self.up_scale_group.addButton(self.btn_up_2x_mode)
        self.up_scale_group.addButton(self.btn_up_4x_mode)
        self.btn_up_2x_mode.clicked.connect(lambda: self._update_generate_btn_label())
        self.btn_up_4x_mode.clicked.connect(lambda: self._update_generate_btn_label())
        uv.addWidget(self._row(self.btn_up_2x_mode, self.btn_up_4x_mode))
        self.upscale_block.setVisible(False)
        v.addWidget(self.upscale_block)



        # --- Пресеты ---
        self.presets_block = QtWidgets.QWidget()
        prv = QtWidgets.QVBoxLayout(self.presets_block)
        prv.setContentsMargins(0, 0, 0, 0)
        prv.setSpacing(6)
        prv.addWidget(self._label("", "groupTitle", key="presets"))
        pr_row = QtWidgets.QHBoxLayout()
        pr_row.setContentsMargins(0, 0, 0, 0)
        pr_row.setSpacing(6)
        self.preset_combo = ArrowComboBox()
        self.preset_combo.currentIndexChanged.connect(self._apply_preset)
        self.btn_del_preset = self._btn("✕", self._delete_user_preset)
        self.btn_del_preset.setFixedSize(30, 30)
        self.btn_del_preset.setStyleSheet("padding:0px; font-size:13px;")
        self.btn_del_preset.setToolTip(tr("tip_del_preset"))
        self.btn_del_preset.setVisible(False)
        self.btn_edit_presets = self._btn("✎", lambda: self.show_settings(2))
        self.btn_edit_presets.setFixedSize(30, 30)
        self.btn_edit_presets.setStyleSheet("padding:0px; font-size:14px;")
        self.btn_edit_presets.setToolTip(tr("tip_edit_presets"))
        pr_row.addWidget(self.preset_combo, 1)
        pr_row.addWidget(self.btn_edit_presets)
        pr_row.addWidget(self.btn_del_preset)
        prv.addLayout(pr_row)
        self._reload_presets_combo()
        self.presets_block.setVisible(False)
        v.addWidget(self.presets_block)

        # --- Промпт ---
        self.prompt_block = QtWidgets.QWidget()
        pb_lay = QtWidgets.QVBoxLayout(self.prompt_block)
        pb_lay.setContentsMargins(0, 0, 0, 0)
        pb_lay.setSpacing(6)
        p_hdr = QtWidgets.QHBoxLayout()
        p_hdr.setContentsMargins(0, 0, 0, 0)
        p_hdr.addWidget(self._label("", "groupTitle", key="prompt"))
        p_hdr.addStretch(1)
        self.btn_enhance_prompt = self._btn("✨", self._enhance_prompt)
        self.btn_enhance_prompt.setFixedSize(28, 24)
        self.btn_enhance_prompt.setStyleSheet("padding: 0px; font-size: 13px;")
        self.btn_enhance_prompt.setToolTip("Улучшить промпт под выбранную модель" if get_lang() == "ru" else "Enhance prompt for selected model")
        p_hdr.addWidget(self.btn_enhance_prompt)
        self.btn_save_preset = self._btn("", self._save_user_preset, key="save_preset")
        self.btn_save_preset.setMinimumHeight(24)
        self.btn_save_preset.setStyleSheet("padding: 2px 8px; font-size: 12px;")
        p_hdr.addWidget(self.btn_save_preset)
        pb_lay.addLayout(p_hdr)
        class _PromptResizeGrip(QtWidgets.QWidget):
            def __init__(self_, target: QtWidgets.QTextEdit):
                super().__init__()
                self_._target = target
                self_._drag_y = None
                self_._start_h = 84
                self_.setFixedHeight(9)
                self_.setCursor(Qt.CursorShape.SizeVerCursor)
                self_.setToolTip("Потяните вверх или вниз, чтобы изменить высоту поля промпта" if get_lang() == "ru" else "Drag up or down to resize prompt box")
            def paintEvent(self_, ev):
                p = QtGui.QPainter(self_)
                cx = self_.width() // 2 - 11
                for i in range(6):
                    p.fillRect(cx + i * 4, 2, 2, 2, QtGui.QColor("#8a8f99"))
            def mousePressEvent(self_, ev):
                if ev.button() == Qt.MouseButton.LeftButton:
                    self_._drag_y = ev.globalPosition().y()
                    self_._start_h = self_._target.height()
                    ev.accept()
            def mouseMoveEvent(self_, ev):
                if self_._drag_y is not None:
                    nh = max(60, min(380, int(self_._start_h + ev.globalPosition().y() - self_._drag_y)))
                    self_._target.setFixedHeight(nh)
                    ev.accept()
            def mouseReleaseEvent(self_, ev):
                self_._drag_y = None
                ev.accept()

        self.prompt_edit = QtWidgets.QTextEdit()
        self.prompt_edit.setAcceptRichText(False)
        self.prompt_edit.setPlaceholderText(tr("prompt_ph"))
        self.prompt_edit.setFixedHeight(84)
        p_wrap = QtWidgets.QWidget()
        pw_l = QtWidgets.QVBoxLayout(p_wrap)
        pw_l.setContentsMargins(0, 0, 0, 0)
        pw_l.setSpacing(0)
        pw_l.addWidget(self.prompt_edit)
        pw_l.addWidget(_PromptResizeGrip(self.prompt_edit))
        pb_lay.addWidget(p_wrap)
        v.addWidget(self.prompt_block)

        self.neg_block = QtWidgets.QWidget()
        nv = QtWidgets.QVBoxLayout(self.neg_block)
        nv.setContentsMargins(0, 0, 0, 0)
        nv.setSpacing(6)
        nv.addWidget(self._label("", "groupTitle", key="neg_prompt"))
        self.neg_prompt_edit = QtWidgets.QLineEdit()
        self.neg_prompt_edit.setPlaceholderText("blurry, low quality, sepia, artifacts…")
        self.neg_prompt_edit.setMinimumHeight(30)
        nv.addWidget(self.neg_prompt_edit)
        v.addWidget(self.neg_block)

        # --- Компоненты (сворачиваемый) ---
        self.components_box = Collapsible(tr("comp_lora"), expanded=False)
        for label, attr in (
            ("VAE", "vae_combo"),
            ("CLIP-L", "clip_combo"),
            ("T5-XXL / LLM", "llm_combo"),
            ("Vision Projector", "llmvision_combo"),
        ):
            combo = ArrowComboBox()
            combo.setMinimumHeight(28)
            combo.addItem("Не выбрано" if get_lang() == "ru" else "None", None)
            setattr(self, attr, combo)
            self.components_box.add_widget(
                self._row(self._label(label), combo))
        self.lora_combo = ArrowComboBox()
        self.lora_combo.setMinimumHeight(28)
        self.lora_combo.addItem(tr("none_opt"), None)
        self.lora_weight = QtWidgets.QDoubleSpinBox()
        self.lora_weight.setRange(0.05, 1.50)
        self.lora_weight.setSingleStep(0.05)
        self.lora_weight.setValue(0.80)
        self.lora_weight.setFixedSize(62, 28)
        self.lora_weight.setToolTip(tr("tip_lora_w"))
        self.btn_lora_trig = self._btn("🏷", lambda: self._edit_lora_triggers(self.lora_combo))
        self.btn_lora_trig.setFixedSize(28, 28)
        self.btn_lora_trig.setStyleSheet("padding:0px; font-size:13px;")
        self.btn_lora_trig.setToolTip("Триггер-слова выбранной LoRA" if get_lang() == "ru" else "Trigger words for selected LoRA")
        self.lora_combo.currentIndexChanged.connect(lambda: self._on_lora_selected(self.lora_combo))
        self.btn_add_lora = self._btn("+", self._add_extra_lora_slot)
        self.btn_add_lora.setFixedSize(28, 28)
        self.btn_add_lora.setStyleSheet("padding:0px; font-weight:bold; font-size:14px;")
        self.btn_add_lora.setToolTip("Добавить ещё одну LoRA (до 3 одновременно)" if get_lang() == "ru" else "Add another LoRA slot (up to 3)")
        btn_lora_dir = self._btn("📁", lambda: (ensure_dirs(), QDesktopServices.openUrl(QUrl.fromLocalFile(LORAS_DIR))))
        btn_lora_dir.setFixedSize(28, 28)
        btn_lora_dir.setStyleSheet("padding:0px; font-size:13px;")
        btn_lora_dir.setToolTip("Открыть папку LoRA" if get_lang() == "ru" else "Open LoRA folder")
        self.components_box.add_widget(self._row(self._label("LoRA"), self.lora_combo, self.lora_weight, self.btn_lora_trig, self.btn_add_lora, btn_lora_dir))
        self.extra_lora_slots = []
        for l_idx in range(2):
            ec = ArrowComboBox()
            ec.setMinimumHeight(28)
            ec.addItem(tr("none_opt"), None)
            ew = QtWidgets.QDoubleSpinBox()
            ew.setRange(0.05, 1.50)
            ew.setSingleStep(0.05)
            ew.setValue(0.80)
            ew.setFixedSize(62, 28)
            ew.setToolTip(tr("tip_lora_w"))
            et = self._btn("🏷", lambda _=False, cb=ec: self._edit_lora_triggers(cb))
            et.setFixedSize(28, 28)
            et.setStyleSheet("padding:0px; font-size:13px;")
            et.setToolTip("Триггер-слова выбранной LoRA" if get_lang() == "ru" else "Trigger words for selected LoRA")
            ec.currentIndexChanged.connect(lambda _=0, cb=ec: self._on_lora_selected(cb))
            erm = self._btn("✕", lambda _=False, idx=l_idx: self._remove_extra_lora_slot(idx))
            erm.setFixedSize(28, 28)
            erm.setStyleSheet("padding:0px; font-size:12px;")
            erow = self._row(self._label(f"LoRA {l_idx+2}"), ec, ew, et, erm)
            erow.setVisible(False)
            self.components_box.add_widget(erow)
            self.extra_lora_slots.append((erow, ec, ew))
        v.addWidget(self.components_box)

        # --- Разрешение и параметры в 2 колонки ---
        self.gen_params_block = QtWidgets.QWidget()
        gp_v = QtWidgets.QVBoxLayout(self.gen_params_block)
        gp_v.setContentsMargins(0, 0, 0, 0)
        gp_v.setSpacing(8)
        params_row = QtWidgets.QHBoxLayout()
        params_row.setContentsMargins(0, 0, 0, 0)
        params_row.setSpacing(10)

        col_res = QtWidgets.QVBoxLayout()
        col_res.setContentsMargins(0, 0, 0, 0)
        col_res.setSpacing(4)
        col_res.addWidget(self._label("", "groupTitle", key="resolution"))
        self.res_combo = ArrowComboBox()
        self.res_combo.setMinimumHeight(32)
        for key, w, h in RESOLUTIONS:
            self.res_combo.addItem(tr(key), (w, h))
            self.res_combo.setItemData(self.res_combo.count() - 1, key, Qt.ItemDataRole.UserRole + 1)
        self.res_combo.setCurrentIndex(0)
        col_res.addWidget(self.res_combo)
        col_res.addStretch(1)

        col_sliders = QtWidgets.QVBoxLayout()
        col_sliders.setContentsMargins(0, 0, 0, 0)
        col_sliders.setSpacing(4)

        self.steps_slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.steps_slider.setRange(1, 30)
        self.steps_slider.setValue(4)
        self.steps_val = self._label("4", "sliderValue")
        self.steps_slider.valueChanged.connect(lambda i: self.steps_val.setText(str(i)))
        lbl_steps = self._label("Steps", "")
        lbl_steps.setToolTip(tr("tip_steps"))
        col_sliders.addWidget(self._row(lbl_steps, self.steps_slider, self.steps_val))

        self.cfg_slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.cfg_slider.setRange(10, 120)
        self.cfg_slider.setValue(15)
        self.cfg_val = self._label("1.5", "sliderValue")
        self.cfg_slider.valueChanged.connect(lambda i: self.cfg_val.setText(f"{i/10:.1f}"))
        lbl_cfg = self._label("CFG", "")
        lbl_cfg.setToolTip(tr("tip_cfg"))
        col_sliders.addWidget(self._row(lbl_cfg, self.cfg_slider, self.cfg_val))

        self.last_seed: int | None = None
        self.seed_spin = ArrowSpinBox()
        self.seed_spin.setMinimumWidth(104)
        self.seed_spin.setMaximumWidth(112)
        self.seed_spin.setRange(-1, 2147483647)
        self.seed_spin.setValue(-1)
        self.seed_spin.setSpecialValueText("-1 (авто)" if get_lang() == "ru" else "-1 (random)")
        self.seed_spin.setToolTip(tr("tip_seed"))
        self.btn_seed_rnd = self._btn("🎲", lambda: self.seed_spin.setValue(-1))
        self.btn_seed_rnd.setFixedSize(34, 28); self.btn_seed_rnd.setStyleSheet("padding:0px;")
        self.btn_seed_rnd.setToolTip("Сбросить на случайный (-1)" if get_lang() == "ru" else "Reset to random (-1)")
        self.btn_seed_last = self._btn("📌", self._use_last_seed)
        self.btn_seed_last.setFixedSize(34, 28); self.btn_seed_last.setStyleSheet("padding:0px;")
        self.btn_seed_last.setEnabled(False)
        self.btn_seed_last.setToolTip("Зафиксировать последний использованный Seed" if get_lang() == "ru" else "Lock last used Seed")
        col_sliders.addWidget(self._row(self._label("Seed", ""), self.seed_spin, self.btn_seed_rnd, self.btn_seed_last))

        params_row.addLayout(col_res, 1)
        params_row.addLayout(col_sliders, 1)
        gp_v.addLayout(params_row)
        v.addWidget(self.gen_params_block)

        # --- Генерация ---
        self.auto_upscale_chk = QtWidgets.QCheckBox(tr("auto_upscale"))
        self.auto_upscale_chk.setProperty("_tr_key", "auto_upscale")
        self.auto_upscale_chk.setChecked(bool(_read_config().get("auto_upscale_2x", False)))
        self.auto_upscale_chk.toggled.connect(lambda v: _write_config({"auto_upscale_2x": bool(v)}))
        self.generate_btn = self._btn("", self.on_generate, key="generate")
        self.generate_btn.setObjectName("primaryBtn")
        self.generate_btn.setMinimumHeight(38)
        self.generate_btn.setToolTip(tr("tip_gen"))
        self.cancel_btn = self._btn("", self.on_cancel, key="cancel")
        self.cancel_btn.setMinimumHeight(38)
        self.cancel_btn.setEnabled(False)
        g_row = QtWidgets.QHBoxLayout()
        g_row.setContentsMargins(0, 0, 0, 0)
        g_row.setSpacing(8)
        v.addWidget(self.auto_upscale_chk)
        g_row.addWidget(self.generate_btn, 3)
        g_row.addWidget(self.cancel_btn, 1)
        v.addLayout(g_row)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFormat("%p%")
        self.progress.setMinimumHeight(20)
        v.addWidget(self.progress)

        # --- Логи (сворачиваемый) ---
        self.logs_box = Collapsible(tr("logs_sd"), expanded=False)
        self.log_view = QtWidgets.QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(1500)
        self.log_view.setMaximumHeight(160)
        self.log_view.setObjectName("logView")
        self.btn_copy_log = self._btn("", key="copy_log")
        self.btn_copy_log.setFixedHeight(24)
        self.btn_copy_log.clicked.connect(lambda: (QtWidgets.QApplication.clipboard().setText(self.log_view.toPlainText()), self.statusBar().showMessage(tr("log_copied"), 3000)))
        self.logs_box.add_widget(self.log_view)
        self.logs_box.add_widget(self.btn_copy_log)
        v.addWidget(self.logs_box)

        v.addStretch(1)
        scroll.setWidget(body)
        return scroll

    def _pencil_icon(self) -> QtGui.QIcon:
        pm = QPixmap(18, 18)
        pm.fill(Qt.GlobalColor.transparent)
        pt = QtGui.QPainter(pm)
        pt.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        col = QtGui.QColor("#111827") if CURRENT_THEME == "light" else QtGui.QColor("#e5e7eb")
        pen = QtGui.QPen(col, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        pt.setPen(pen)
        pt.drawPolygon(QtGui.QPolygonF([
            QtCore.QPointF(3.0, 15.0),
            QtCore.QPointF(3.8, 11.4),
            QtCore.QPointF(12.2, 3.0),
            QtCore.QPointF(15.0, 5.8),
            QtCore.QPointF(6.6, 14.2),
        ]))
        pt.drawLine(QtCore.QPointF(10.6, 4.6), QtCore.QPointF(13.4, 7.4))
        pt.end()
        return QtGui.QIcon(pm)

    def _build_center(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        top_bar = QtWidgets.QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        self.center_title = QtWidgets.QLabel(tr("preview"))
        self.center_title.setObjectName("centerTitle")
        self.center_title.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        self.btn_split_compare = self._btn("", key="before_after")
        self.btn_split_compare.setCheckable(True)
        self.btn_split_compare.setChecked(True)
        self.btn_split_compare.setVisible(False)
        if hasattr(self, "btn_diff_overlay"):
            self.btn_diff_overlay.setChecked(False)
            self.btn_diff_overlay.setVisible(False)
        self.btn_split_compare.setFixedHeight(28)
        def _on_split_toggled(chk: bool) -> None:
            if chk and hasattr(self, "btn_brush") and self.btn_brush.isChecked():
                self.btn_brush.setChecked(False)
            self._render_image()
        self.btn_split_compare.toggled.connect(_on_split_toggled)
        top_bar.addWidget(self.center_title, 1)
        top_bar.addWidget(self.btn_split_compare)
        self.btn_diff_overlay = self._btn(f"◈ {tr('diff_overlay')}")
        self.btn_diff_overlay.setToolTip(tr("diff_tip"))
        self.btn_diff_overlay.setCheckable(True)
        self.btn_diff_overlay.setChecked(False)
        self.btn_diff_overlay.setVisible(False)
        self.btn_diff_overlay.setFixedHeight(28)
        def _on_diff_toggled(chk: bool) -> None:
            if chk and hasattr(self, "btn_brush") and self.btn_brush.isChecked():
                self.btn_brush.setChecked(False)
            self._render_image()
        self.btn_diff_overlay.toggled.connect(_on_diff_toggled)
        top_bar.addWidget(self.btn_diff_overlay)
        self.btn_brush = self._btn(f"🖌 {tr('brush_btn')}")
        self.btn_brush.setToolTip(tr("brush_tip"))
        self.btn_brush.setCheckable(True)
        self.btn_brush.setChecked(False)
        self.btn_brush.setVisible(False)
        self.btn_brush.setFixedHeight(28)
        self.btn_brush.toggled.connect(self._toggle_brush_mode)
        top_bar.addWidget(self.btn_brush)

        self.brush_panel = QtWidgets.QWidget()
        bp_lay = QtWidgets.QHBoxLayout(self.brush_panel)
        bp_lay.setContentsMargins(6, 0, 0, 0)
        bp_lay.setSpacing(6)
        bp_lay.addWidget(QtWidgets.QLabel(tr("brush_size")))
        self.brush_size_sl = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.brush_size_sl.setRange(8, 120)
        self.brush_size_sl.setValue(36)
        self.brush_size_sl.setFixedWidth(72)
        self.brush_size_sl.valueChanged.connect(lambda v: (setattr(self.image_view, "brush_size", v), self.image_view.update()))
        bp_lay.addWidget(self.brush_size_sl)
        bp_lay.addWidget(QtWidgets.QLabel(tr("brush_soft")))
        self.brush_soft_sl = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        self.brush_soft_sl.setRange(0, 100)
        self.brush_soft_sl.setValue(65)
        self.brush_soft_sl.setFixedWidth(64)
        self.brush_soft_sl.valueChanged.connect(lambda v: setattr(self.image_view, "brush_softness", v / 100.0))
        bp_lay.addWidget(self.brush_soft_sl)
        self.btn_brush_undo = self._btn("↶")
        self.btn_brush_undo.setToolTip(tr("brush_undo"))
        self.btn_brush_undo.setMinimumHeight(26)
        self.btn_brush_undo.clicked.connect(self._undo_brush_stroke)
        bp_lay.addWidget(self.btn_brush_undo)
        self.btn_brush_save = self._btn("💾")
        self.btn_brush_save.setToolTip(tr("brush_apply"))
        self.btn_brush_save.setMinimumHeight(26)
        self.btn_brush_save.clicked.connect(self._apply_brush_edits)
        bp_lay.addWidget(self.btn_brush_save)
        self.brush_panel.setVisible(False)
        top_bar.addWidget(self.brush_panel)
        v.addLayout(top_bar)

        self.center_stack = QtWidgets.QStackedWidget()
        self.image_view = CompareImageView("Изображение появится здесь после генерации" if get_lang() == "ru" else "Generated image will appear here")
        self.image_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_view.setObjectName("imageView")
        self.image_view.setMinimumSize(360, 360)
        self.image_view.setWordWrap(True)
        self.image_view.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding,
                                     QtWidgets.QSizePolicy.Policy.Expanding)
        self.center_stack.addWidget(self.image_view)

        batch_page = QtWidgets.QWidget()
        bv = QtWidgets.QVBoxLayout(batch_page)
        bv.setContentsMargins(0, 0, 0, 0)
        bv.setSpacing(8)
        b_bar = QtWidgets.QHBoxLayout()
        b_bar.setContentsMargins(0, 0, 0, 0)
        b_bar.setSpacing(8)
        self.btn_open_batch_out = self._btn("📂 Открыть результаты" if get_lang() == "ru" else "📂 Open results", self._open_batch_results_dir)
        self.btn_open_batch_out.setVisible(False)
        self.btn_exit_batch = self._btn("✕ Закрыть папку" if get_lang() == "ru" else "✕ Close folder", self._clear_batch_folder)
        b_bar.addStretch(1)
        b_bar.addWidget(self.btn_open_batch_out)
        b_bar.addWidget(self.btn_exit_batch)
        bv.addLayout(b_bar)

        self.batch_grid = QtWidgets.QListWidget()
        self.batch_grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.batch_grid.setIconSize(QtCore.QSize(148, 148))
        self.batch_grid.setGridSize(QtCore.QSize(172, 184))
        self.batch_grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.batch_grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.batch_grid.setWordWrap(True)
        self.batch_grid.setSpacing(8)
        self.batch_grid.setStyleSheet("QListWidget { background: #14161b; border: 1px solid #262a33; border-radius: 8px; padding: 8px; } QListWidget::item { color: #d1d5db; font-size: 11px; }")
        bv.addWidget(self.batch_grid, 1)
        self.center_stack.addWidget(batch_page)
        v.addWidget(self.center_stack, stretch=1)

        is_ru = get_lang() == "ru"
        self.btn_rot_left = self._btn("⟲", lambda: self.rotate_current_view(-90))
        self.btn_rot_left.setToolTip("Повернуть влево на 90°" if is_ru else "Rotate 90° CCW")
        self.btn_rot_left.setEnabled(False)

        self.btn_rot_right = self._btn("⟳", lambda: self.rotate_current_view(90))
        self.btn_rot_right.setToolTip("Повернуть вправо на 90°" if is_ru else "Rotate 90° CW")
        self.btn_rot_right.setEnabled(False)

        self.edit_cur_btn = self._btn("", self.edit_current_image)
        self.edit_cur_btn.setIcon(self._pencil_icon())
        self.edit_cur_btn.setIconSize(QtCore.QSize(17, 17))
        self.edit_cur_btn.setToolTip("Отправить это изображение в поле «Исходное фото» для дальнейшего редактирования" if is_ru else "Send this image to Input Photo for further editing")
        self.edit_cur_btn.setEnabled(False)
        self.btn_rot_left.setEnabled(False)
        self.btn_rot_right.setEnabled(False)

        self.copy_btn = self._btn("📋", self.copy_current_image)
        self.copy_btn.setToolTip("Копировать в буфер обмена (Ctrl+C)" if is_ru else "Copy to clipboard (Ctrl+C)")
        self.copy_btn.setEnabled(False)

        self.save_btn = self._btn("💾", self.save_as)
        self.save_btn.setToolTip(tr("tip_save_as"))
        self.copy_btn.setEnabled(False)
        self.save_btn.setEnabled(False)

        self.del_btn = self._btn("🗑", self.delete_current_image)
        self.del_btn.setToolTip("Удалить изображение" if is_ru else "Delete image")
        self.del_btn.setEnabled(False)

        self._copy_sc = QtGui.QShortcut(QtGui.QKeySequence.StandardKey.Copy, self)
        self._copy_sc.setContext(Qt.ShortcutContext.WindowShortcut)
        self._copy_sc.activated.connect(self._on_copy_shortcut)

        self._paste_sc = QtGui.QShortcut(QtGui.QKeySequence.StandardKey.Paste, self)
        self._paste_sc.setContext(Qt.ShortcutContext.WindowShortcut)
        self._paste_sc.activated.connect(self._on_paste_shortcut)

        for seq in ("Ctrl+Return", "Ctrl+Enter"):
            sc = QtGui.QShortcut(QtGui.QKeySequence(seq), self)
            sc.setContext(Qt.ShortcutContext.WindowShortcut)
            sc.activated.connect(lambda: self.generate_btn.isEnabled() and self.on_generate())

        self._save_sc = QtGui.QShortcut(QtGui.QKeySequence.StandardKey.Save, self)
        self._save_sc.setContext(Qt.ShortcutContext.WindowShortcut)
        self._save_sc.activated.connect(lambda: self.save_btn.isEnabled() and self.save_as())

        for b in (self.btn_rot_left, self.btn_rot_right, self.edit_cur_btn,
                  self.copy_btn, self.save_btn, self.del_btn):
            b.setMinimumHeight(30)
            b.setStyleSheet("padding: 0px 8px; font-size: 13px; font-weight: 600;")

        v.addWidget(self._row(self.btn_rot_left, self.btn_rot_right, self.edit_cur_btn,
                              self.copy_btn, self.save_btn, self.del_btn))
        return w

    def _build_right_panel(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        gh = QtWidgets.QHBoxLayout()
        gh.setContentsMargins(0, 0, 0, 0)
        gh.addWidget(self._label("", "groupTitle", key="outputs"), 1)
        self.btn_clear_all_outputs = self._btn("", self.clear_all_outputs, key="clear_all")
        self.btn_clear_all_outputs.setToolTip("Удалить все изображения из ленты" if get_lang() == "ru" else "Delete all images from gallery")
        self.btn_clear_all_outputs.setFixedHeight(28)
        self.btn_clear_all_outputs.setStyleSheet("padding: 2px 8px; font-size: 11px;")
        gh.addWidget(self.btn_clear_all_outputs)
        v.addLayout(gh)

        self.gallery = QtWidgets.QListWidget()
        self.gallery.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.gallery.setIconSize(QtCore.QSize(96, 96))
        self.gallery.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.gallery.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.gallery.setSpacing(6)
        self.gallery.setUniformItemSizes(True)
        self.gallery.itemClicked.connect(self._on_gallery_clicked)
        self.gallery.itemDoubleClicked.connect(lambda item: (self._on_gallery_clicked(item), self.edit_current_image()))
        self.gallery.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.gallery.customContextMenuRequested.connect(self._on_gallery_menu)
        del_act = QtGui.QAction(tr("delete"), self.gallery)
        del_act.setShortcut(QtGui.QKeySequence.StandardKey.Delete)
        del_act.triggered.connect(self._delete_selected_gallery_item)
        self.gallery.addAction(del_act)
        v.addWidget(self.gallery, stretch=1)

        self.hist_box = QtWidgets.QFrame()
        self.hist_box.setObjectName("collapsible")
        hv = QtWidgets.QVBoxLayout(self.hist_box)
        hv.setContentsMargins(8, 8, 8, 8)
        hv.setSpacing(6)
        self.hist_lbl = QtWidgets.QLabel(tr("select_in_gal"))
        self.hist_lbl.setObjectName("hint")
        self.hist_lbl.setWordWrap(True)
        self.hist_lbl.setMaximumHeight(110)
        hv.addWidget(self.hist_lbl)
        self.btn_restore_hist = self._btn("", self._restore_selected_history, key="restore_hist")
        self.btn_restore_hist.setEnabled(False)
        hv.addWidget(self.btn_restore_hist)
        v.addWidget(self.hist_box)

        return w

    # ---------------------------------------------------------------- helpers
    def _btn(self, text: str, slot=None, key: str = "") -> QtWidgets.QPushButton:
        b = QtWidgets.QPushButton(tr(key) if key else text)
        if key:
            b.setProperty("_tr_key", key)
        b.setMinimumHeight(28)
        if slot is not None:
            b.clicked.connect(slot)
        return b

    # -------------------------------------------------------------- модели ---
    def refresh_models(self) -> None:
        current = self.model_combo.currentData()
        raw_m, seen_m = [], set()
        for d in [os.path.join(MODELS_DIR, "unet"), os.path.join(MODELS_DIR, "diffusion_models"), os.path.join(MODELS_DIR, "checkpoints"), MODELS_DIR] + _comfyui_subdirs("models"):
            for f in list_files(d, MODEL_EXTS):
                bn = os.path.basename(f).lower()
                if bn not in seen_m:
                    seen_m.add(bn)
                    raw_m.append(f)
        files = sorted(raw_m, key=lambda p: os.path.basename(p).lower())
        self.model_combo.clear()
        for f in files:
            self.model_combo.addItem(os.path.basename(f), f)
        if current:
            idx = self.model_combo.findData(current)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
        if files:
            self.models_hint.setText("")
        else:
            self.models_hint.setText(
                f"Модели не найдены. Положите файл .gguf или .safetensors в:\n{MODELS_DIR}" if get_lang() == "ru" else f"No models found. Place a .gguf or .safetensors file in:\n{MODELS_DIR}")

    def _list_upscalers(self) -> list:
        res, seen = [], set()
        for sub in [os.path.join(MODELS_DIR, "upscale_models"), COMPONENTS_DIR] + _comfyui_subdirs("upscale"):
            if os.path.isdir(sub):
                for fn in sorted(os.listdir(sub)):
                    low = fn.lower()
                    if low not in seen and low.endswith((".pth", ".safetensors", ".gguf")) and any(k in low for k in ("esrgan", "ultrasharp", "upscale")):
                        seen.add(low)
                        res.append(os.path.join(sub, fn))
        return res

    def refresh_components(self) -> None:
        raw_comp, seen_c = [], set()
        for sub in [os.path.join(MODELS_DIR, "vae"), os.path.join(MODELS_DIR, "text_encoders"), os.path.join(MODELS_DIR, "clip"), COMPONENTS_DIR] + _comfyui_subdirs("vae") + _comfyui_subdirs("llm"):
            for f in list_files(sub, COMPONENT_EXTS):
                bn = os.path.basename(f).lower()
                if bn not in seen_c and not any(k in bn for k in ("esrgan", "ultrasharp", "upscale")):
                    seen_c.add(bn)
                    raw_comp.append(f)
        files = sorted(raw_comp, key=lambda p: os.path.basename(p).lower())
        for attr in ("vae_combo", "clip_combo", "llm_combo", "llmvision_combo"):
            combo = getattr(self, attr)
            current = combo.currentData()
            combo.clear()
            combo.addItem("Не выбрано" if get_lang() == "ru" else "None", None)
            for f in files:
                combo.addItem(os.path.basename(f), f)
            if current:
                idx = combo.findData(current)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
        if hasattr(self, "upscaler_combo"):
            cur_up = self.upscaler_combo.currentData()
            self.upscaler_combo.clear()
            for uf in self._list_upscalers():
                self.upscaler_combo.addItem(os.path.basename(uf), uf)
            if cur_up:
                ui = self.upscaler_combo.findData(cur_up)
                if ui >= 0:
                    self.upscaler_combo.setCurrentIndex(ui)
        if hasattr(self, "lora_combo"):
            cur_lora = self.lora_combo.currentData()
            self.lora_combo.clear()
            self.lora_combo.addItem(tr("none_opt"), None)
            seen_l, lora_items = set(), []
            for ld in [LORAS_DIR] + _comfyui_subdirs("loras"):
                for lf in list_files(ld, MODEL_EXTS):
                    bn = os.path.basename(lf).lower()
                    if bn not in seen_l:
                        seen_l.add(bn)
                        lora_items.append((os.path.basename(lf), lf))
            for bname, lfull in lora_items:
                self.lora_combo.addItem(bname, lfull)
            if cur_lora:
                li = self.lora_combo.findData(cur_lora)
                if li >= 0:
                    self.lora_combo.setCurrentIndex(li)
            for _row_w, e_cb, _e_sp in getattr(self, "extra_lora_slots", []):
                cur_e = e_cb.currentData()
                e_cb.clear()
                e_cb.addItem(tr("none_opt"), None)
                for bname, lfull in lora_items:
                    e_cb.addItem(bname, lfull)
                if cur_e:
                    ei = e_cb.findData(cur_e)
                    if ei >= 0:
                        e_cb.setCurrentIndex(ei)

    def _lora_triggers_file(self) -> str:
        return os.path.join(AM_DIR, "lora_triggers.json")

    def _load_lora_triggers(self) -> dict:
        fp = self._lora_triggers_file()
        try:
            if os.path.isfile(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    return d
        except Exception:
            pass
        return {}

    def _save_lora_triggers(self, data: dict) -> None:
        os.makedirs(AM_DIR, exist_ok=True)
        tmp = self._lora_triggers_file() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self._lora_triggers_file())

    def _insert_trigger_into_prompt(self, trig: str) -> None:
        trig = trig.strip()
        if not trig:
            return
        cur = self.prompt_edit.toPlainText().strip()
        if trig.lower() not in cur.lower():
            self.prompt_edit.setPlainText(f"{cur}, {trig}" if cur else trig)

    def _add_extra_lora_slot(self) -> None:
        for row_w, _cb, _sp in getattr(self, "extra_lora_slots", []):
            if not row_w.isVisible():
                row_w.setVisible(True)
                break
        if hasattr(self, "btn_add_lora"):
            self.btn_add_lora.setEnabled(any(not r.isVisible() for r, _, _ in getattr(self, "extra_lora_slots", [])))

    def _remove_extra_lora_slot(self, idx: int) -> None:
        slots = getattr(self, "extra_lora_slots", [])
        if 0 <= idx < len(slots):
            row_w, cb, _sp = slots[idx]
            cb.setCurrentIndex(0)
            row_w.setVisible(False)
        if hasattr(self, "btn_add_lora"):
            self.btn_add_lora.setEnabled(True)

    def _on_lora_selected(self, combo=None) -> None:
        cb = combo or getattr(self, "lora_combo", None)
        lp = cb.currentData() if cb is not None else None
        if not lp:
            return
        bn = os.path.basename(lp)
        trig = self._load_lora_triggers().get(bn, "").strip()
        if trig:
            self._insert_trigger_into_prompt(trig)
            self.statusBar().showMessage((f"Добавлены триггеры LoRA: {trig}" if get_lang() == "ru" else f"Inserted LoRA triggers: {trig}"), 4000)

    def _edit_lora_triggers(self, combo=None) -> None:
        is_ru = get_lang() == "ru"
        cb = combo or getattr(self, "lora_combo", None)
        lp = cb.currentData() if cb is not None else None
        if not lp:
            QtWidgets.QMessageBox.information(self, APP_NAME, "Сначала выберите файл LoRA в списке." if is_ru else "Select a LoRA file first.")
            return
        bn = os.path.basename(lp)
        data = self._load_lora_triggers()
        cur_trig = data.get(bn, "")
        idlg = QtWidgets.QInputDialog(self)
        idlg.setWindowTitle(("Триггер-слова LoRA" if is_ru else "LoRA Trigger Words") + f" — {bn}")
        idlg.setLabelText("Введите триггер-слова через запятую (будут подставляться при выборе этой LoRA):" if is_ru else "Enter trigger words separated by commas (auto-inserted when selecting this LoRA):")
        idlg.setTextValue(cur_trig)
        idlg.setMinimumWidth(460)
        if idlg.exec():
            val = idlg.textValue().strip()
            if val:
                data[bn] = val
                self._insert_trigger_into_prompt(val)
            else:
                data.pop(bn, None)
            self._save_lora_triggers(data)
            self.statusBar().showMessage(("Триггер-слова сохранены" if is_ru else "Trigger words saved"), 3500)

    def open_models_dir(self) -> None:
        ensure_dirs()
        QDesktopServices.openUrl(QUrl.fromLocalFile(MODELS_DIR))

    def _show_selected_model_info(self) -> None:
        is_ru = get_lang() == "ru"
        m_file = self.model_combo.currentText().strip()
        low = m_file.lower()
        if not m_file:
            QtWidgets.QMessageBox.information(self, APP_NAME, "Сначала выберите или скачайте модель." if is_ru else "Select or download a model first.")
            return

        guides = [
            (("fibo2",),
             "Fibo 2.0 Edit Turbo",
             "Реставрация старых фото, раскрашивание, ретушь, Uncrop и генерация по тексту." if is_ru else "Old photo restoration, colorization, retouching, Uncrop & text-to-image.",
             "Лучшая точность сохранения черт лиц и мелкого текста на документах; работает за 4–6 шагов." if is_ru else "Best face identity & fine text preservation; runs in 4–6 steps.",
             "На сканах >1600 px рекомендуется включать «🧩 HD по фрагментам»." if is_ru else "Enable «🧩 HD Tiled» on scans >1600 px.",
             "Steps: 4–6 · CFG: 1.0 · VAE: qwen_image_vae · LLM: Qwen3VL-4B + mmproj"),
            (("klein-4b", "klein_4b"),
             "FLUX.2 Klein 4B",
             "Быстрая универсальная генерация с нуля и базовое редактирование фото на 6–8 ГБ VRAM." if is_ru else "Fast all-round text-to-image & basic photo editing on 6–8 GB VRAM.",
             "Очень высокая скорость (4 шага) и скромные требования к памяти." if is_ru else "Very fast (4 steps) with low VRAM requirements.",
             "На сложных групповых портретах уступает Fibo 2.0 и Klein 9B." if is_ru else "Less detailed on complex group portraits than Fibo 2.0 or Klein 9B.",
             "Steps: 4 · CFG: 1.0 · VAE: flux2-vae · LLM: Qwen3-4B"),
            (("klein-9b", "klein_9b"),
             "FLUX.2 Klein 9B",
             "Студийный фотореализм с нуля и аккуратная правка фотографий." if is_ru else "Studio photorealism from text & clean photo editing.",
             "Отличная детализация кожи, света и материалов за 4 шага." if is_ru else "Great skin, lighting & material detail in 4 steps.",
             "Требует 12+ ГБ VRAM (или больше времени с выгрузкой в ОЗУ)." if is_ru else "Requires 12+ GB VRAM (or slower RAM offload).",
             "Steps: 4 · CFG: 1.0 · VAE: flux2-vae · LLM: Qwen3-8B"),
            (("flux3", "flux-3"),
             "FLUX.3 Image Klein 5.6B",
             "Современная генерация по тексту и редактирование по нескольким референсам." if is_ru else "Modern text-to-image & multi-reference photo editing.",
             "Хорошо держит стиль и композицию при объединении 2–3 фото." if is_ru else "Strong style & composition consistency across 2–3 reference images.",
             "Требует 12–16 шагов для максимальной чёткости." if is_ru else "Needs 12–16 steps for peak sharpness.",
             "Steps: 12–16 · CFG: 1.0 · VAE: flux2-vae · LLM: Qwen3VL-4B"),
            (("minimax",),
             "MiniMax-H3-Image",
             "Тяжёлая флагманская модель для сложных сцен и многореференсного редактирования." if is_ru else "Heavy flagship model for complex scenes & multi-reference editing.",
             "Высочайшая детализация и понимание сложных описаний за 6 шагов." if is_ru else "Top-tier detail & prompt comprehension in 6 steps.",
             "Очень крупная (~33 ГБ на диске с энкодером 32B), требует 16–24+ ГБ памяти." if is_ru else "Very large (~33 GB disk with 32B encoder), needs 16–24+ GB memory.",
             "Steps: 6 · CFG: 1.0 · VAE: minimax_h3_image_vae_fp16 · LLM: qwen3vl_32b_minimax_h3"),
            (("krea2", "krea-2"),
             "Krea 2 Turbo",
             "Генерация фотореалистичных сцен и портретов с естественным освещением." if is_ru else "Photorealistic scene & portrait generation with natural lighting.",
             "Живая текстура кожи и киношный свет без «пластикового» эффекта ИИ." if is_ru else "Natural skin texture & cinematic lighting without plastic AI look.",
             "Предназначена в первую очередь для генерации с нуля (Создать)." if is_ru else "Primarily designed for text-to-image (Create mode).",
             "Steps: 4–6 · CFG: 1.0 · VAE: qwen_image_vae · LLM: Qwen3VL-4B"),
            (("iris-3b", "iris_3b"),
             "Iris-3B Turbo",
             "Сверхлёгкая и быстрая генерация по тексту для видеокарт 6–8 ГБ VRAM." if is_ru else "Ultra-lightweight & fast text-to-image for 6–8 GB VRAM GPUs.",
             "Пиксельная архитектура — не требует VAE и запускается почти на любом ПК." if is_ru else "Pixel-space architecture — needs no VAE and runs on almost any PC.",
             "Ниже детализация мелких объектов по сравнению с 9B–12B моделями." if is_ru else "Lower micro-detail compared to 9B–12B models.",
             "Steps: 4–6 · CFG: 1.0 · VAE: не нужен · LLM: Qwen3VL-4B" if is_ru else "Steps: 4–6 · CFG: 1.0 · VAE: not required · LLM: Qwen3VL-4B"),
            (("qwen",),
             "Qwen-Image 2.1 7B",
             "Генерация с нуля и редактирование фото с точным пониманием инструкций." if is_ru else "Text-to-image & instruction-following photo editing.",
             "Хорошо понимает сложные пространственные команды и текст." if is_ru else "Strong spatial reasoning and text rendering.",
             "Требует 20 шагов и энкодер Qwen3VL-8B + qwen_image_2.1_vae." if is_ru else "Needs 20 steps and Qwen3VL-8B + qwen_image_2.1_vae.",
             "Steps: 20 · CFG: 1.0–2.5 · VAE: qwen_image_2.1_vae · LLM: Qwen3VL-8B + mmproj"),
            (("ideogram",),
             "Ideogram 4.6 Dev",
             "Генерация постеров, вывесок, логотипов с текстом и редактирование фото." if is_ru else "Posters, signs, typography generation & photo editing.",
             "Отлично пишет длинные фразы и заголовки без опечаток." if is_ru else "Excels at rendering long phrases and titles accurately.",
             "Требует 12 шагов и 12+ ГБ памяти." if is_ru else "Requires 12 steps and 12+ GB memory.",
             "Steps: 12 · CFG: 1.0 · VAE: flux2-vae · LLM: Qwen3VL-8B + mmproj"),
            (("z_image", "z-image"),
             "Z-Image-Turbo 6B",
             "Быстрая генерация фотореалистичных изображений на слабых видеокартах (4–6 ГБ VRAM)." if is_ru else "Fast photorealistic text-to-image on low-VRAM GPUs (4–6 GB).",
             "Минимальные требования к VRAM (работает даже на 4 ГБ) за 8 шагов." if is_ru else "Minimal VRAM footprint (runs even on 4 GB) in 8 steps.",
             "Только генерация по тексту (не для редактирования фото)." if is_ru else "Text-to-image only (not for photo editing).",
             "Steps: 8 · CFG: 1.0 · VAE: ae.safetensors · LLM: Qwen3-4B"),
        ]

        matched = None
        for keys, title, role, pros, cons, params in guides:
            if any(k in low for k in keys):
                matched = (title, role, pros, cons, params)
                break

        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(("Карточка модели" if is_ru else "Model Guide") + f" — {m_file}")
        dlg.setMinimumWidth(460)
        lay = QtWidgets.QVBoxLayout(dlg)
        lay.setSpacing(10)

        if matched:
            title, role, pros, cons, params = matched
            html = (
                f"<h3 style='margin:0 0 6px 0;'>{title}</h3>"
                f"<p><b>{'🎯 Назначение:' if is_ru else '🎯 Best for:'}</b> {role}</p>"
                f"<p><b>{'✅ Сильные стороны:' if is_ru else '✅ Strengths:'}</b> {pros}</p>"
                f"<p><b>{'⚠️ Особенности:' if is_ru else '⚠️ Limitations:'}</b> {cons}</p>"
                f"<p style='background:rgba(128,128,128,0.18); padding:8px; border-radius:6px;'>"
                f"<b>{'⚙️ Рекомендуемые параметры:' if is_ru else '⚙️ Recommended settings:'}</b><br>{params}</p>"
            )
        else:
            html = (
                f"<h3 style='margin:0 0 6px 0;'>{m_file}</h3>"
                f"<p>{'Пользовательская или внешняя модель GGUF / Safetensors.' if is_ru else 'Custom or external GGUF / Safetensors model.'}</p>"
                f"<p>{'Проверьте, что в блоке «Компоненты и LoRA» выбраны подходящие VAE и LLM-энкодер для её архитектуры.' if is_ru else 'Make sure matching VAE and LLM encoders are selected under «Components & LoRA».'}</p>"
            )

        lbl = QtWidgets.QLabel(html)
        lbl.setWordWrap(True)
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(lbl)

        btn_ok = self._btn("Понятно" if is_ru else "Got it", dlg.accept)
        btn_ok.setObjectName("primaryBtn")
        lay.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignRight)
        dlg.exec()

    # ---------------------------------------------------------------- режим --
    def _choose_extra_ref(self, idx: int) -> None:
        is_ru = get_lang() == "ru"
        start_dir = _read_config().get("last_img_dir", "") or HOME
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, f"Выберите референс-фото {idx+2}" if is_ru else f"Select reference image {idx+2}",
            start_dir, "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)"
        )
        if not path or not os.path.isfile(path):
            return
        _write_config({"last_img_dir": os.path.dirname(path)})
        self.extra_refs[idx] = path
        name = os.path.basename(path)
        short = name if len(name) <= 11 else name[:9] + "…"
        self._ref_btns[idx].setText(f"🖼 {idx+2}: {short}")
        self._ref_btns[idx].setToolTip(path)
        self._ref_clrs[idx].setVisible(True)

    def _clear_extra_ref(self, idx: int) -> None:
        if hasattr(self, "extra_refs"):
            self.extra_refs[idx] = None
            self._ref_btns[idx].setText(f"+ Фото {idx+2}" if get_lang() == "ru" else f"+ Ref {idx+2}")
            self._ref_btns[idx].setToolTip("")
            self._ref_clrs[idx].setVisible(False)

    def clear_input_image(self) -> None:
        old_in = getattr(self, "input_image_path", None)
        self.input_image_path = None
        if old_in and getattr(self, "current_image_path", None) == old_in:
            self._apply_placeholder()
        if hasattr(self, "input_thumb"):
            self.input_thumb.setPixmap(QPixmap())
            self.input_thumb.setText("🖼")
        if hasattr(self, "btn_clear_photo"):
            self.btn_clear_photo.setVisible(False)
        self.input_label.setText("Фото не выбрано" if get_lang() == "ru" else "No photo selected")
        while self.res_combo.count() > 0 and self.res_combo.itemData(0, Qt.ItemDataRole.UserRole + 1) == "auto":
            self.res_combo.removeItem(0)
        if self.res_combo.count() > 0:
            self.res_combo.setCurrentIndex(0)
        if hasattr(self, "hd_tiles_chk"):
            self.hd_tiles_chk.setChecked(False)
            self.hd_tiles_chk.setVisible(False)
        self.res_combo.setEnabled(True)
        if hasattr(self, "refs_bar"):
            self._clear_extra_ref(0)
            self._clear_extra_ref(1)
            self.refs_bar.setVisible(False)

    def _update_generate_btn_label(self) -> None:
        is_ru = get_lang() == "ru"
        if hasattr(self, "btn_upscale_mode") and self.btn_upscale_mode.isChecked():
            m = 4 if (hasattr(self, "btn_up_4x_mode") and self.btn_up_4x_mode.isChecked()) else 2
            self.generate_btn.setText(f"Увеличить {m}x" if is_ru else f"Upscale {m}x")
        else:
            self.generate_btn.setText(tr("generate"))

    def set_mode(self, mode) -> None:
        if isinstance(mode, bool):
            mode = "edit" if mode else "txt"
        is_ru = get_lang() == "ru"
        is_edit = (mode == "edit")
        is_up = (mode == "upscale")
        if hasattr(self, "base_model_block"):
            self.base_model_block.setVisible(not is_up)
        self.edit_block.setVisible(is_edit or is_up)
        if hasattr(self, "upscale_block"):
            self.upscale_block.setVisible(is_up)
        if hasattr(self, "presets_block"):
            self.presets_block.setVisible(is_edit)
        if hasattr(self, "prompt_block"):
            self.prompt_block.setVisible(not is_up)
        if hasattr(self, "neg_block"):
            m_low = self.model_combo.currentText().lower()
            is_modern = any(k in m_low for k in ("fibo2", "flux", "qwen", "ideogram", "z_image", "z-image", "krea2", "krea-2", "iris-3b", "iris_3b", "minimax"))
            self.neg_block.setVisible((not is_up) and (not is_modern))
        if hasattr(self, "components_box"):
            self.components_box.setVisible(not is_up)
        if hasattr(self, "gen_params_block"):
            self.gen_params_block.setVisible(not is_up)
        if hasattr(self, "auto_upscale_chk"):
            self.auto_upscale_chk.setVisible(not is_up)
        if hasattr(self, "strength_widget"):
            m = self.model_combo.currentText().lower()
            self.strength_widget.setVisible(is_edit and ("fibo2" not in m) and ("flux" not in m))
        if hasattr(self, "refs_bar"):
            self.refs_bar.setVisible(is_edit and bool(self.input_image_path) and not getattr(self, "_batch_active", False))
        if hasattr(self, "hd_tiles_chk"):
            if is_up:
                self.hd_tiles_chk.setVisible(False)
            elif is_edit and getattr(self, "_hd_native_wh", None):
                self.hd_tiles_chk.setText(tr("hd_tiles_lbl", n=len(self._compute_tile_grid(*self._hd_native_wh))))
                self.hd_tiles_chk.setVisible(True)
        self._update_generate_btn_label()
        if is_up:
            if not self.input_image_path and not getattr(self, "_batch_files", None):
                self.clear_input_image()
            self.center_title.setText("Режим: Апскейл фото (ESRGAN)" if is_ru else "Mode: Photo Upscale (ESRGAN)")
        elif is_edit:
            if not self.input_image_path and not getattr(self, "_batch_files", None):
                self.clear_input_image()
            self.center_title.setText("Режим: Редактировать фото" if is_ru else "Mode: Edit Photo")
        else:
            self.center_title.setText("Режим: Создать по тексту" if is_ru else "Mode: Text to Image")

    def choose_input_image(self) -> None:
        qs = QtCore.QSettings("AM-Studio", "AM-Studio")
        start_dir = qs.value("last_input_dir", os.path.expanduser("~"), type=str)
        if not start_dir or not os.path.isdir(start_dir):
            start_dir = os.path.expanduser("~")
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("select_in_photo"), start_dir,
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff);;All files (*)"
        )
        if path:
            qs.setValue("last_input_dir", os.path.dirname(path))
            self._set_input_image(path)

    def _make_uncrop_temp(self, src: str, mode: str) -> tuple[str, int, int]:
        import tempfile
        from PIL import Image, ImageOps
        pad = {"sides": (0.25, 0.25, 0.0, 0.0), "vertical": (0.0, 0.0, 0.25, 0.25), "all": (0.20, 0.20, 0.20, 0.20)}.get(mode, (0.25, 0.25, 0.0, 0.0))
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        w, h = im.size
        dl, dr, dt, db = int(round(w * pad[0])), int(round(w * pad[1])), int(round(h * pad[2])), int(round(h * pad[3]))
        nw, nh = w + dl + dr, h + dt + db
        from PIL import ImageFilter
        tile = Image.new("RGB", (w * 3, h * 3))
        for gx in range(3):
            for gy in range(3):
                part = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if gx % 2 == 1 else im
                if gy % 2 == 1:
                    part = part.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                tile.paste(part, (gx * w, gy * h))
        bg = tile.crop((w - dl, h - dt, w + w + dr, h + h + db)).filter(ImageFilter.GaussianBlur(radius=42))
        bg.paste(im, (dl, dt))
        tmp_dir = tempfile.gettempdir() if (not src.isascii() and tempfile.gettempdir().isascii()) else AM_DIR
        os.makedirs(tmp_dir, exist_ok=True)
        fd, tmp_p = tempfile.mkstemp(prefix="am_uncrop_", suffix=".png", dir=tmp_dir)
        os.close(fd)
        bg.save(tmp_p, "PNG")
        self._temp_input_files = getattr(self, "_temp_input_files", []) + [tmp_p]
        scale = 1024.0 / max(nw, nh)
        tw = max(256, int(round((nw * scale) / 64.0)) * 64)
        th = max(256, int(round((nh * scale) / 64.0)) * 64)
        return tmp_p, tw, th

    def rotate_current_view(self, angle: int) -> None:
        cur = getattr(self, "current_image_path", None)
        if cur and self.input_image_path and os.path.abspath(cur) == os.path.abspath(self.input_image_path):
            self.rotate_input_image(angle)
            return
        if not cur or not os.path.isfile(cur):
            return
        img = QtGui.QImage(cur)
        if img.isNull():
            return
        rot = img.transformed(QtGui.QTransform().rotate(angle), Qt.TransformationMode.SmoothTransformation)
        target_path = ts_filename("rot")
        if rot.save(target_path):
            self.display_image(target_path)
            if hasattr(self, "refresh_gallery"):
                self.refresh_gallery()

    def rotate_input_image(self, angle: int) -> None:
        import tempfile
        if not self.input_image_path or not os.path.isfile(self.input_image_path):
            return
        img = QtGui.QImage(self.input_image_path)
        if img.isNull():
            return
        rot = img.transformed(QtGui.QTransform().rotate(angle), Qt.TransformationMode.SmoothTransformation)
        tmp_dir = os.path.join(tempfile.gettempdir(), "am-studio-input")
        os.makedirs(tmp_dir, exist_ok=True)
        base_no_ext = os.path.splitext(os.path.basename(self.input_image_path))[0]
        if base_no_ext.endswith("_rot"):
            base_no_ext = base_no_ext[:-4]
        h_pfx = hashlib.md5(self.input_image_path.encode("utf-8", "ignore")).hexdigest()[:8]
        out_path = os.path.join(tmp_dir, f"{base_no_ext}_{h_pfx}_rot.png")
        if rot.save(out_path, "PNG"):
            self._set_input_image(out_path)

    def _set_input_image(self, path: str) -> None:
        if not getattr(self, "_batch_active", False) and getattr(self, "_batch_files", None):
            self._clear_batch_folder(keep_input=True)
        if not os.path.isfile(path) or not path.lower().endswith(IMAGE_EXTS):
            self.statusBar().showMessage(tr("unsupported_img"), 4000)
            return
        if not self.btn_edit.isChecked() and not (hasattr(self, "btn_upscale_mode") and self.btn_upscale_mode.isChecked()):
            self.btn_edit.setChecked(True)
            self.set_mode("edit")
        import tempfile
        reader = QtGui.QImageReader(path)
        reader.setAutoTransform(True)
        qimg = reader.read()
        if not qimg.isNull() and reader.transformation() != QtGui.QImageIOHandler.Transformation.TransformationNone:
            tmp_dir = os.path.join(tempfile.gettempdir(), "am-studio-input")
            os.makedirs(tmp_dir, exist_ok=True)
            base_no_ext = os.path.splitext(os.path.basename(path))[0]
            h_pfx = hashlib.md5(path.encode("utf-8", "ignore")).hexdigest()[:8]
            exif_fixed = os.path.join(tmp_dir, f"{base_no_ext}_{h_pfx}_oriented.png")
            qimg.save(exif_fixed, "PNG")
            path = exif_fixed

        self.input_image_path = path
        pm = QPixmap.fromImage(qimg) if not qimg.isNull() else QPixmap(path)
        orig_w, orig_h = pm.width(), pm.height()
        if not pm.isNull() and hasattr(self, "input_thumb"):
            self.input_thumb.setText("")
            self.input_thumb.setPixmap(pm.scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if hasattr(self, "btn_clear_photo"):
            self.btn_clear_photo.setVisible(True)
        size_hint = f" · {orig_w}×{orig_h}" if orig_w > 0 and orig_h > 0 else ""
        self.input_label.setText(f"{os.path.basename(path)}{size_hint}")

        if orig_w > 0 and orig_h > 0:
            max_side = 1024
            if orig_w >= orig_h:
                tw = max_side
                th = max(256, int(round((orig_h / orig_w) * max_side / 64.0)) * 64)
            else:
                th = max_side
                tw = max(256, int(round((orig_w / orig_h) * max_side / 64.0)) * 64)
            label = tr("res_auto", w=tw, h=th)
            while self.res_combo.count() > 0 and self.res_combo.itemData(0, Qt.ItemDataRole.UserRole + 1) == "auto":
                self.res_combo.removeItem(0)
            self.res_combo.insertItem(0, label, (tw, th))
            self.res_combo.setItemData(0, "auto", Qt.ItemDataRole.UserRole + 1)
            self.res_combo.setCurrentIndex(0)

        if hasattr(self, "hd_tiles_chk"):
            if max(orig_w, orig_h) > 1600:
                grid = self._compute_tile_grid(orig_w, orig_h)
                n_t = len(grid)
                self._hd_native_wh = (orig_w, orig_h)
                self.hd_tiles_chk.setText(f"🧩 HD по фрагментам ({n_t} частей · ~{n_t}× дольше)" if get_lang() == "ru" else f"🧩 HD Tiled ({n_t} parts · ~{n_t}× slower)")
                self.hd_tiles_chk.setVisible(True)
            else:
                self.hd_tiles_chk.setChecked(False)
                self.hd_tiles_chk.setVisible(False)
        if hasattr(self, "refs_bar"):
            self.refs_bar.setVisible(not getattr(self, "_batch_active", False))
        self.display_image(path)
        self.center_title.setText((tr("input_photo_lbl", name=os.path.basename(path))))
        self.statusBar().showMessage((f"Исходное фото: {os.path.basename(path)}{size_hint}" if get_lang() == "ru" else f"Input photo: {os.path.basename(path)}{size_hint}"))

    # ------------------------------------------------------------ drag&drop --
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path and path.lower().endswith(IMAGE_EXTS):
                self._set_input_image(path)
                break

    # ----------------------------------------------------------- generate ---
    def on_generate(self) -> None:
        if self.sd_cli is None:
            QtWidgets.QMessageBox.critical(
                self, APP_NAME,
                "Исполняемый файл sd-cli не найден.\nУстановите stable-diffusion.cpp." if get_lang() == "ru" else "sd-cli executable not found.\nPlease install stable-diffusion.cpp.")
            return
        if hasattr(self, "btn_upscale_mode") and self.btn_upscale_mode.isChecked():
            mult = 4 if (hasattr(self, "btn_up_4x_mode") and self.btn_up_4x_mode.isChecked()) else 2
            if getattr(self, "_batch_files", None):
                self._start_loaded_batch(f"up{mult}")
                return
            target = self.input_image_path or self.current_image_path
            if not target or not os.path.isfile(target):
                QtWidgets.QMessageBox.warning(self, APP_NAME, tr("select_for_up"))
                return
            self.current_image_path = target
            self.upscale_current_image(mult)
            return
        if getattr(self, "_batch_files", None):
            self._start_loaded_batch()
            return

        model = self.model_combo.currentData()
        if not model:
            QtWidgets.QMessageBox.warning(
                self, APP_NAME, "Выберите основную модель (.gguf / .safetensors)." if get_lang() == "ru" else "Select a base model (.gguf / .safetensors).")
            return

        prompt = self.prompt_edit.toPlainText().strip()
        if not prompt:
            QtWidgets.QMessageBox.warning(self, APP_NAME, "Введите промпт." if get_lang() == "ru" else "Enter a prompt.")
            return

        edit_mode = self.btn_edit.isChecked()
        if edit_mode:
            if not self.input_image_path:
                QtWidgets.QMessageBox.warning(
                    self, APP_NAME, "Для режима «Редактировать фото» укажите исходное изображение." if get_lang() == "ru" else "Select a source image for Edit Photo mode.")
                return
            m_low = os.path.basename(model).lower()
            if any(k in m_low for k in ("krea2", "krea-2", "iris-3b", "iris_3b", "z_image", "z-image", "schnell")):
                is_ru = get_lang() == "ru"
                QtWidgets.QMessageBox.warning(
                    self,
                    APP_NAME,
                    f"Модель «{os.path.basename(model)}» предназначена только для генерации с нуля (режим «Создать») и не поддерживает входные фото.\n\n"
                    "Переключите режим слева на «Создать» или выберите модель для редактирования (Fibo 2.0, FLUX.2 Klein, FLUX.3, Qwen-Image, Ideogram, MiniMax)."
                    if is_ru else
                    f"The model '{os.path.basename(model)}' is text-to-image only (Create mode) and does not support reference images.\n\n"
                    "Please switch to Create mode or select an editing model (Fibo 2.0, FLUX.2 Klein, FLUX.3, Qwen-Image, Ideogram, MiniMax)."
                )
                return

        W, H = self.res_combo.currentData()
        if W <= 0 or H <= 0:
            if edit_mode and self.input_image_path and os.path.isfile(self.input_image_path):
                rdr = QtGui.QImageReader(self.input_image_path)
                rdr.setAutoTransform(True)
                r_sz = rdr.size()
                if r_sz.isValid() and r_sz.width() > 0 and r_sz.height() > 0:
                    iw, ih = r_sz.width(), r_sz.height()
                    if getattr(rdr.transformation(), "value", 0) in (4, 5, 6, 7):
                        iw, ih = ih, iw
                    scale = 1024.0 / max(iw, ih)
                    W = max(512, int(round((iw * scale) / 32.0)) * 32)
                    H = max(512, int(round((ih * scale) / 32.0)) * 32)
                else:
                    W, H = 1024, 1024
            else:
                W, H = 1024, 1024
        steps = self.steps_slider.value()
        cfg = self.cfg_slider.value() / 10.0
        strength = self.strength_slider.value() / 10.0

        p_idx_chk = self.preset_combo.currentIndex() if hasattr(self, "preset_combo") else -1
        all_p_chk = getattr(self, "_all_presets", [])
        has_uncrop = bool(edit_mode and 0 <= p_idx_chk < len(all_p_chk) and all_p_chk[p_idx_chk].get("uncrop"))
        if edit_mode and not has_uncrop and getattr(self, "hd_tiles_chk", None) and self.hd_tiles_chk.isVisible() and self.hd_tiles_chk.isChecked():
            self._start_hd_tiled_restore(self.input_image_path, model, prompt, steps, cfg, strength)
            return

        self.out_path = ts_filename("am")
        self._pending_hist = {
            "mode": "edit" if edit_mode else "txt2img",
            "model": os.path.basename(model),
            "prompt": prompt,
            "neg_prompt": self.neg_prompt_edit.text().strip(),
            "width": W,
            "height": H,
            "steps": steps,
            "cfg": cfg,
            "strength": strength,
            "seed": self.seed_spin.value() if hasattr(self, "seed_spin") else -1,
        }
        src_for_edit = self.input_image_path
        p_idx = self.preset_combo.currentIndex() if hasattr(self, "preset_combo") else -1
        all_p = getattr(self, "_all_presets", [])
        uncrop_mode = all_p[p_idx].get("uncrop") if (edit_mode and 0 <= p_idx < len(all_p)) else None
        if uncrop_mode and src_for_edit:
            src_for_edit, W, H = self._make_uncrop_temp(src_for_edit, uncrop_mode)
            self._pending_hist["width"], self._pending_hist["height"] = W, H
        edit_input = self._prepare_edit_input(src_for_edit, max(W, H, 1536)) if (edit_mode and src_for_edit) else src_for_edit
        args = self._build_args(model, prompt, W, H, steps, cfg, edit_mode, strength, edit_input)
        self.statusBar().showMessage(" ".join([self.sd_cli] + args))

        self.log_view.clear()
        self._append_log("$ " + self.sd_cli + " " + " ".join(args))
        self.progress.setRange(0, 0)
        self.progress.setFormat("Загрузка модели и энкодера…" if get_lang() == "ru" else "Loading model and encoder…")
        self._stage = "load"
        self.generate_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)

        self._start_sd_process(args)

    def _on_hd_tiles_toggled(self, checked: bool) -> None:
        is_ru = get_lang() == "ru"
        wh = getattr(self, "_hd_native_wh", None)
        while self.res_combo.count() > 0 and self.res_combo.itemData(0, Qt.ItemDataRole.UserRole + 1) == "hd":
            self.res_combo.removeItem(0)
        if checked and wh:
            self.res_combo.insertItem(0, tr("res_hd", w=wh[0], h=wh[1]), wh)
            self.res_combo.setItemData(0, "hd", Qt.ItemDataRole.UserRole + 1)
            self.res_combo.setCurrentIndex(0)
            self.res_combo.setEnabled(False)
        else:
            self.res_combo.setEnabled(True)
            if self.res_combo.count() > 0:
                self.res_combo.setCurrentIndex(0)

    def _compute_tile_grid(self, w: int, h: int, tile: int = 1024, overlap: int = 192) -> list[tuple[int, int, int, int]]:
        def _axis(total: int) -> list[int]:
            if total <= tile:
                return [0]
            n = max(2, int(__import__("math").ceil((total - overlap) / max(64, tile - overlap))))
            step = (total - tile) / max(1, n - 1)
            return [int(round(i * step)) for i in range(n)]
        xs, ys = _axis(w), _axis(h)
        return [(x, y, min(tile, w), min(tile, h)) for y in ys for x in xs]

    def _start_hd_tiled_restore(self, src_path: str, model: str, prompt: str, steps: int, cfg: float, strength: float) -> None:
        import tempfile, random
        reader = QtGui.QImageReader(src_path)
        reader.setAutoTransform(True)
        img = reader.read()
        if img.isNull():
            return
        w, h = img.width(), img.height()
        grid = self._compute_tile_grid(w, h)
        tmp_dir = tempfile.mkdtemp(prefix="am_tiles_")
        ctx_f = os.path.join(tmp_dir, "context.png")
        ctx_img = img.scaled(1024, 1024, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        ctx_img.save(ctx_f, "PNG")
        seed = self.seed_spin.value() if (hasattr(self, "seed_spin") and self.seed_spin.value() >= 0) else random.randint(1, 2147483647)
        queue = []
        for idx, (x, y, tw, th) in enumerate(grid):
            crop = img.copy(x, y, tw, th)
            in_f = os.path.join(tmp_dir, f"in_{idx:03d}.png")
            out_f = os.path.join(tmp_dir, f"out_{idx:03d}.png")
            crop.save(in_f, "PNG")
            queue.append({"idx": idx, "x": x, "y": y, "w": tw, "h": th, "in": in_f, "out": out_f})
        self._tile_state = {
            "active": True, "tmp_dir": tmp_dir, "ctx": ctx_f, "src": src_path, "W": w, "H": h,
            "total": len(queue), "done": 0, "queue": queue, "done_tiles": [],
            "model": model, "prompt": prompt, "steps": steps, "cfg": cfg, "strength": strength, "seed": seed,
            "final_out": ts_filename("am_hd"),
        }
        self._run_next_hd_tile()

    def _run_next_hd_tile(self) -> None:
        st = getattr(self, "_tile_state", None)
        is_ru = get_lang() == "ru"
        if not st or not st.get("active") or not st["queue"]:
            self._finish_hd_tiles()
            return
        t = st["queue"].pop(0)
        st["cur"] = t
        st["done"] += 1
        self.out_path = t["out"]
        args = self._build_args(st["model"], st["prompt"], t["w"], t["h"], st["steps"], st["cfg"], True, st["strength"], t["in"])

        if "--seed" in args:
            args[args.index("--seed") + 1] = str(st["seed"])
        self.log_view.clear()
        self._append_log(f"[HD Tile {st['done']}/{st['total']}] ({t['x']},{t['y']}) {t['w']}x{t['h']}")
        self._append_log("$ " + self.sd_cli + " " + " ".join(args))
        self.progress.setRange(0, 0)
        self.progress.setFormat(f"HD фрагмент {st['done']}/{st['total']}…" if is_ru else f"HD part {st['done']}/{st['total']}…")
        self._stage = "load"
        self.generate_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self._start_sd_process(args)

    def _finish_hd_tiles(self) -> None:
        st = getattr(self, "_tile_state", None)
        self._tile_state = None
        self._reset_buttons()
        if not st:
            return
        try:
            tiles = st.get("done_tiles", [])
            if tiles:
                from array import array
                from PIL import Image
                W, H = st["W"], st["H"]
                ov = 192
                acc_r = array("f", [0.0]) * (W * H)
                acc_g = array("f", [0.0]) * (W * H)
                acc_b = array("f", [0.0]) * (W * H)
                acc_w = array("f", [0.0]) * (W * H)
                for t in tiles:
                    if not os.path.isfile(t["out"]):
                        continue
                    im = Image.open(t["out"]).convert("RGB")
                    tw, th = t["w"], t["h"]
                    if im.size != (tw, th):
                        im = im.resize((tw, th), Image.Resampling.LANCZOS)
                    wx = [1.0] * tw
                    wy = [1.0] * th
                    if t["x"] > 0:
                        k = min(ov, tw)
                        for i in range(k):
                            wx[i] = min(wx[i], 0.02 + 0.98 * i / max(1, k - 1))
                    if t["x"] + tw < W:
                        k = min(ov, tw)
                        for i in range(k):
                            wx[tw - 1 - i] = min(wx[tw - 1 - i], 0.02 + 0.98 * i / max(1, k - 1))
                    if t["y"] > 0:
                        k = min(ov, th)
                        for j in range(k):
                            wy[j] = min(wy[j], 0.02 + 0.98 * j / max(1, k - 1))
                    if t["y"] + th < H:
                        k = min(ov, th)
                        for j in range(k):
                            wy[th - 1 - j] = min(wy[th - 1 - j], 0.02 + 0.98 * j / max(1, k - 1))
                    px = list(im.getdata())
                    tx, ty = t["x"], t["y"]
                    idx_t = 0
                    for j in range(th):
                        wy_j = wy[j]
                        row_off = (ty + j) * W + tx
                        for i in range(tw):
                            w_val = wy_j * wx[i]
                            r, g, b = px[idx_t]
                            idx_t += 1
                            dst = row_off + i
                            acc_r[dst] += r * w_val
                            acc_g[dst] += g * w_val
                            acc_b[dst] += b * w_val
                            acc_w[dst] += w_val
                out_px = []
                for idx_p in range(W * H):
                    w_tot = acc_w[idx_p]
                    if w_tot > 1e-5:
                        out_px.append((
                            max(0, min(255, int(round(acc_r[idx_p] / w_tot)))),
                            max(0, min(255, int(round(acc_g[idx_p] / w_tot)))),
                            max(0, min(255, int(round(acc_b[idx_p] / w_tot)))),
                        ))
                    else:
                        out_px.append((0, 0, 0))
                final_out = st["final_out"]
                out_im = Image.new("RGB", (W, H))
                out_im.putdata(out_px)
                out_im.save(final_out, "PNG")
                self._save_history_record(final_out, {
                    "mode": "edit", "model": os.path.basename(st["model"]), "prompt": st["prompt"],
                    "neg_prompt": self.neg_prompt_edit.text().strip(), "width": W, "height": H,
                    "steps": st["steps"], "cfg": st["cfg"], "strength": st["strength"], "seed": st["seed"],
                })
                self.display_image(final_out)
                self.refresh_gallery()
                self._update_history_panel(final_out)
                self.progress.setValue(100)
                self.progress.setFormat("HD по фрагментам готово (100%)" if get_lang() == "ru" else "HD tiled done (100%)")
        finally:
            shutil.rmtree(st.get("tmp_dir", ""), ignore_errors=True)
            self._cleanup_temp_inputs()

    def _use_last_seed(self) -> None:
        if getattr(self, "last_seed", None) is not None and hasattr(self, "seed_spin"):
            self.seed_spin.setValue(self.last_seed)

    def _cleanup_process(self) -> None:
        old = getattr(self, "process", None)
        if old is not None:
            try:
                old.readyRead.disconnect()
                old.finished.disconnect()
                old.errorOccurred.disconnect()
            except Exception:
                pass
            if old.state() != QProcess.ProcessState.NotRunning:
                if sys.platform == "win32" and old.processId() > 0:
                    try:
                        subprocess.run(["taskkill", "/F", "/T", "/PID", str(old.processId())],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                    except Exception:
                        pass
                old.kill()
                old.waitForFinished(2000)
            old.deleteLater()
            self.process = None

    def _cleanup_temp_inputs(self) -> None:
        for tp in getattr(self, "_temp_input_files", []):
            try:
                if tp and os.path.isfile(tp):
                    os.remove(tp)
            except OSError:
                pass
        self._temp_input_files = []

    def _prepare_edit_input(self, path: str, max_side: int = 1536, allow_downscale: bool = True) -> str:
        ext = os.path.splitext(path)[1].lower()
        is_tiff = ext in (".tif", ".tiff")
        reader = QtGui.QImageReader(path)
        reader.setAutoTransform(True)
        sz = reader.size()
        limit = max(1536, int(max_side))
        non_ascii = not path.isascii()
        need_scale = allow_downscale and sz.isValid() and max(sz.width(), sz.height()) > limit
        if need_scale or is_tiff or non_ascii:
            if need_scale:
                scaled_sz = sz.scaled(limit, limit, Qt.AspectRatioMode.KeepAspectRatio)
                reader.setScaledSize(scaled_sz)
            img = reader.read()
            if not img.isNull():
                import tempfile
                tmp_dir = tempfile.gettempdir() if (non_ascii and tempfile.gettempdir().isascii()) else AM_DIR
                os.makedirs(tmp_dir, exist_ok=True)
                fd, tmp_in = tempfile.mkstemp(prefix="am_in_", suffix=".png", dir=tmp_dir)
                os.close(fd)
                if img.save(tmp_in, "PNG"):
                    self._temp_input_files = getattr(self, "_temp_input_files", []) + [tmp_in]
                    if need_scale:
                        self._append_log(f"[Info] Исходное фото сжато до {img.width()}x{img.height()} для защиты VRAM." if get_lang() == "ru" else f"[Info] Source image resized to {img.width()}x{img.height()} to protect VRAM.")
                    elif is_tiff:
                        self._append_log(f"[Info] TIFF конвертирован в lossless PNG ({img.width()}x{img.height()}) для sd-cli." if get_lang() == "ru" else f"[Info] TIFF converted to lossless PNG ({img.width()}x{img.height()}) for sd-cli.")
                    return tmp_in
        return path

    def _build_args(self, model, prompt, W, H, steps, cfg, edit_mode, strength, edit_input_path=None):
        active_loras = []
        if hasattr(self, "lora_combo") and self.lora_combo.currentData() and os.path.isfile(self.lora_combo.currentData()):
            active_loras.append((self.lora_combo.currentData(), round(self.lora_weight.value(), 2) if hasattr(self, "lora_weight") else 0.8))
        for row_w, e_cb, e_sp in getattr(self, "extra_lora_slots", []):
            if row_w.isVisible() and e_cb.currentData() and os.path.isfile(e_cb.currentData()):
                active_loras.append((e_cb.currentData(), round(e_sp.value(), 2)))
        for lp_i, w_val in active_loras:
            stem = os.path.splitext(os.path.basename(lp_i))[0]
            tag = f"<lora:{stem}:{w_val}>"
            if f"<lora:{stem}:" not in prompt:
                prompt = f"{prompt}, {tag}" if prompt.strip() else tag
        vae = self.vae_combo.currentData()
        clip = self.clip_combo.currentData()
        llm = self.llm_combo.currentData()
        llmvision = self.llmvision_combo.currentData()

        args = []
        if llm or llmvision:
            args += ["--diffusion-model", model]
            args += ["--offload-to-cpu"]
        else:
            args += ["-m", model]

        args += ["-p", prompt]
        neg = self.neg_prompt_edit.text().strip()
        if neg:
            args += ["-n", neg]
        args += ["-W", str(W), "-H", str(H)]
        args += ["--steps", str(steps)]
        args += ["--cfg-scale", f"{cfg}"]
        seed_val = self.seed_spin.value() if hasattr(self, "seed_spin") else -1
        args += ["--seed", str(seed_val)]
        args += ["--vae-tiling"]
        args += ["-o", self.out_path]

        eff_in = edit_input_path or self.input_image_path
        if edit_mode and eff_in:
            if llm or llmvision:
                args += ["-r", eff_in]
                if not getattr(self, "_batch_active", False) and not getattr(self, "_tile_state", None):
                    for rp in getattr(self, "extra_refs", []):
                        if rp and os.path.isfile(rp):
                            eff_r = self._prepare_edit_input(rp, max(W, H))
                            if eff_r:
                                args += ["-r", eff_r]
            else:
                args += ["-i", eff_in, "--strength", f"{strength}"]
        if "minimax" in os.path.basename(model).lower():
            args += ["--sampling-method", "euler", "--sigmas", "minimax-h3-image", "--auto-fit", "on"]
        if vae:
            args += ["--vae", vae]
        if clip:
            args += ["--clip_l", clip]
        if llm:
            args += ["--llm", llm]
        if llmvision:
            args += ["--llm_vision", llmvision]
        if active_loras or "<lora:" in prompt:
            ensure_dirs()
            l_dir = os.path.dirname(active_loras[0][0]) if active_loras else LORAS_DIR
            args += ["--lora-model-dir", l_dir]
        return args

    def on_cancel(self) -> None:
        self._batch_active = False
        self._batch_queue = []
        if getattr(self, "_tile_state", None):
            shutil.rmtree(self._tile_state.get("tmp_dir", ""), ignore_errors=True)
            self._tile_state = None
        self._cleanup_temp_inputs()
        proc = getattr(self, "process", None)
        if proc is not None and proc.state() != QProcess.ProcessState.NotRunning:
            if sys.platform == "win32" and proc.processId() > 0:
                try:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.processId())],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                except Exception:
                    pass
            proc.kill()
            self._append_log("— Процесс остановлен пользователем." if get_lang() == "ru" else "— Process cancelled by user.")
        self._reset_buttons()

    # -------------------------------------------------------------- process --
    def _read_output(self) -> None:
        if self.sender() is not None and self.sender().property("gen_id") != getattr(self, "_gen_id", 0):
            return
        try:
            data = bytes(self.process.readAllStandardOutput()).decode("utf-8", "replace")
        except Exception:
            data = ""
        if not data:
            return
        for line in data.splitlines():
            line = line.strip()
            if line:
                self._append_log(line)
                self._parse_progress(line)
        self.logs_box.header.setChecked(True)  # при активном выводе показываем логи

    def _append_log(self, text: str) -> None:
        self.log_view.appendPlainText(text)
        sb = self.log_view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _parse_progress(self, line: str) -> None:
        low = line.lower()
        sm = re.search(r"\bseed\s*[:=]\s*(\d+)", low)
        if sm:
            try:
                self.last_seed = int(sm.group(1))
                if hasattr(self, "btn_seed_last"):
                    self.btn_seed_last.setEnabled(True)
                    self.btn_seed_last.setToolTip(f"Подставить последний Seed: {self.last_seed}" if get_lang() == "ru" else f"Use last Seed: {self.last_seed}")
            except Exception:
                pass
        if "loading tensors completed" in low or "failed to allocate pinned memory" in low:
            if getattr(self, "_stage", "load") == "load":
                self.progress.setFormat(tr("st_warm"))
            return
        if "generating image" in low or "sampling" in low:
            self._stage = "sample"
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.progress.setFormat(tr("st_gen"))
            return
        if "decoding latents" in low or "computing vae" in low:
            self._stage = "vae"
            self.progress.setRange(0, 0)
            self.progress.setFormat(tr("st_vae"))
            return
        if "it/s" in low or "s/it" in low:
            m = re.search(r"(\d+)\s*/\s*(\d+)", line)
            if m:
                cur, tot = int(m.group(1)), int(m.group(2))
                if tot > 0 and tot <= 150:
                    self._stage = "sample"
                    self.progress.setRange(0, 100)
                    val = min(100, int(round(cur * 100 / tot)))
                    self.progress.setValue(val)
                    tst = getattr(self, "_tile_state", None)
                    b_pref = f"[{tst['done']}/{tst['total']}] " if (tst and tst.get("active")) else (f"[{self._batch_done}/{self._batch_total}] " if getattr(self, "_batch_active", False) else "")
                    self.progress.setFormat(tr("st_step", pref=b_pref, cur=cur, tot=tot))
                    if cur >= tot:
                        self._stage = "vae"
                        self.progress.setRange(0, 0)
                        self.progress.setFormat(tr("st_vae"))
                return

    def _on_error(self, err) -> None:
        if self.sender() is not None and self.sender().property("gen_id") != getattr(self, "_gen_id", 0):
            return
        if getattr(self, "_tile_state", None):
            shutil.rmtree(self._tile_state.get("tmp_dir", ""), ignore_errors=True)
            self._tile_state = None
        self._cleanup_temp_inputs()
        if getattr(self, "_batch_active", False):
            QtCore.QTimer.singleShot(150, self._run_next_batch_item)
            return
        self._append_log(f"!! Ошибка процесса: {err}" if get_lang() == "ru" else f"!! Process error: {err}")
        self._reset_buttons()

    def _on_finished(self, code, exit_status) -> None:
        if self.sender() is not None and (self.sender() is not getattr(self, "process", None) or self.sender().property("gen_id") != getattr(self, "_gen_id", 0)):
            return
        self.progress.setRange(0, 100)
        self.progress.setValue(100 if exit_status == QProcess.ExitStatus.NormalExit else 0)
        self.progress.setFormat(tr("st_done") if exit_status == QProcess.ExitStatus.NormalExit else tr("st_stop"))
        self._reset_buttons()
        if exit_status == QProcess.ExitStatus.NormalExit and os.path.isfile(getattr(self, "out_path", "")):
            tst = getattr(self, "_tile_state", None)
            if tst and tst.get("active"):
                if tst.get("cur"):
                    tst["done_tiles"].append(tst["cur"])
                QtCore.QTimer.singleShot(300, self._run_next_hd_tile)
                return
            self._append_log("✓ Готово." if get_lang() == "ru" else "✓ Done.")
            self.statusBar().showMessage(tr("done_file", name=os.path.basename(self.out_path)))
            up_src = getattr(self, "_upscale_src", None)
            up_mult = getattr(self, "_upscale_mult", 4)
            self._upscale_src = None
            self._upscale_mult = 4
            up_mname = getattr(self, "_upscale_model_name", "")
            self._upscale_model_name = ""
            is_native_2x = ("2x" in up_mname or "x2" in up_mname) and ("4x" not in up_mname and "x4" not in up_mname)
            if up_src and up_mult == 2 and not is_native_2x and os.path.isfile(self.out_path):
                img4 = QtGui.QImage(self.out_path)
                if not img4.isNull() and img4.width() >= 4 and img4.height() >= 4:
                    img2 = img4.scaled(img4.width() // 2, img4.height() // 2,
                                       Qt.AspectRatioMode.IgnoreAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                    img2.save(self.out_path, "PNG")
            if not up_src and getattr(self, "_pending_hist", None):
                rec = dict(self._pending_hist)
                if getattr(self, "last_seed", None) is not None:
                    rec["seed"] = self.last_seed
                self._save_history_record(self.out_path, rec)
                self._pending_hist = None
            self.display_image(self.out_path)
            auto_rm = getattr(self, "_auto_up_remove_src", None)
            self._auto_up_remove_src = None
            show_cmp = bool(up_src and os.path.isfile(up_src) and (not auto_rm or self.btn_edit.isChecked()))
            if show_cmp and hasattr(self, "btn_split_compare"):
                self.image_view.set_compare(QPixmap(up_src), self.current_pixmap, True)
                self.btn_split_compare.setVisible(True)
                self.btn_split_compare.setChecked(True)
            elif hasattr(self, "btn_split_compare") and not self.btn_edit.isChecked():
                self.btn_split_compare.setChecked(False)
                self.btn_split_compare.setVisible(False)
                if hasattr(self, "btn_diff_overlay"):
                    self.btn_diff_overlay.setChecked(False)
                    self.btn_diff_overlay.setVisible(False)
                self.image_view.set_compare(None, None, False)
            if auto_rm and os.path.isfile(auto_rm) and os.path.abspath(auto_rm) != os.path.abspath(self.out_path):
                try:
                    os.remove(auto_rm)
                except OSError:
                    pass
            self.refresh_gallery()
            self._update_history_panel(self.out_path)
            self._cleanup_temp_inputs()
            if getattr(self, "_batch_active", False):
                if not up_src and getattr(self, "_batch_auto_up2", False):
                    b_out = self.out_path
                    QtCore.QTimer.singleShot(120, lambda p=b_out: self._upscale_file_internal(p, 2, out_override=p))
                else:
                    QtCore.QTimer.singleShot(120, self._run_next_batch_item)
                return
            if not up_src and getattr(self, "auto_upscale_chk", None) and self.auto_upscale_chk.isChecked():
                self._auto_up_remove_src = self.out_path
                QtCore.QTimer.singleShot(120, lambda: self.upscale_current_image(2))
        else:
            if exit_status == QProcess.ExitStatus.NormalExit:
                self.progress.setValue(0)
                log_low = self.log_view.toPlainText().lower()
                is_ru = get_lang() == "ru"
                if "extends beyond its model file" in log_low or "cannot read model family" in log_low:
                    err_msg = "Файл модели повреждён или недокачан — удалите его и скачайте заново" if is_ru else "Model file corrupted or incomplete — delete and re-download it"
                elif "model metadata validation failed" in log_low:
                    err_msg = "Несовместимый компонент (проверьте VAE / LLM / Vision Projector)" if is_ru else "Incompatible component (check VAE / LLM / Vision Projector)"
                elif "cannot identify model family" in log_low:
                    err_msg = "Неизвестная архитектура GGUF (проверьте имя/компоненты)" if is_ru else "Unknown GGUF family (check name/components)"
                elif "ram weight capacity exceeded" in log_low:
                    err_msg = "Нехватка ОЗУ (RAM) — закройте браузер или увеличьте файл подкачки" if is_ru else "Out of system RAM — close heavy apps or increase pagefile/swap"
                    m_ram = re.search(r"requested\s+(\d+)\s+bytes,\s+(\d+)\s+bytes\s+available", log_low)
                    if m_ram:
                        req_gb = int(m_ram.group(1)) / (1024 ** 3)
                        avail_gb = int(m_ram.group(2)) / (1024 ** 3)
                        detail = (
                            f"Энкодеру модели потребовалось {req_gb:.2f} ГБ свободной оперативной памяти, а доступно было только {avail_gb:.2f} ГБ.\n\n"
                            "Что можно сделать:\n"
                            "• Закройте браузер и другие тяжёлые программы.\n"
                            "• Увеличьте файл подкачки (Pagefile / Swap) до 8–16 ГБ.\n"
                            "• Либо выберите более лёгкую модель (FLUX.2 Klein 4B / Z-Image-Turbo)."
                        ) if is_ru else (
                            f"The model encoder requested {req_gb:.2f} GB of free system RAM, but only {avail_gb:.2f} GB was available.\n\n"
                            "How to fix:\n"
                            "• Close your browser and other heavy applications.\n"
                            "• Increase your system Pagefile / Swap size to 8–16 GB.\n"
                            "• Or switch to a lighter model (FLUX.2 Klein 4B / Z-Image-Turbo)."
                        )
                    else:
                        detail = (
                            "Недостаточно свободной оперативной памяти (RAM) для загрузки энкодера модели.\n"
                            "Закройте лишние программы или увеличьте файл подкачки (8–16 ГБ)."
                        ) if is_ru else (
                            "Not enough free system RAM to load the model encoder.\n"
                            "Close heavy applications or increase your system pagefile/swap (8–16 GB)."
                        )
                    if not getattr(self, "_batch_active", False):
                        QtWidgets.QMessageBox.warning(self, APP_NAME, detail)
                elif "erroroutofdevicememory" in log_low:
                    err_msg = "Лимит VRAM Vulkan — выберите 768×768 / 512×512 или CPU в ⚙" if is_ru else "Vulkan VRAM limit — use 768×768 / 512×512 or CPU in ⚙"
                elif "out of memory" in log_low or "errordevicelost" in log_low or "alloc" in log_low:
                    err_msg = "Нехватка видеопамяти (уменьшите размер или закройте браузер)" if is_ru else "Out of VRAM (lower resolution or close apps)"
                elif "failed to load" in log_low or "cannot open" in log_low or "no such file" in log_low:
                    err_msg = "Не удалось открыть файл/компонент (проверьте энкодеры)" if is_ru else "Failed to open file/component (check encoders)"
                else:
                    err_msg = "Ошибка генерации (см. лог ниже)" if is_ru else "Generation failed (see log below)"
                self.progress.setFormat(err_msg)
                self._append_log("!! Процесс завершился без создания выходного файла." if get_lang() == "ru" else "!! Process finished without creating an output file.")
            self._cleanup_temp_inputs()
            self._append_log(f"· Завершено (код {code})." if get_lang() == "ru" else f"· Finished (exit code {code}).")
            if getattr(self, "_tile_state", None):
                shutil.rmtree(self._tile_state.get("tmp_dir", ""), ignore_errors=True)
                self._tile_state = None
            if getattr(self, "_batch_active", False):
                done = getattr(self, "_batch_done", 0)
                if hasattr(self, "batch_grid") and 0 <= done - 1 < self.batch_grid.count():
                    bad_it = self.batch_grid.item(done - 1)
                    bad_it.setText("✗ " + os.path.basename(bad_it.toolTip()))
                    bad_it.setForeground(QtGui.QColor("#f87171"))
                self._batch_failed = getattr(self, "_batch_failed", 0) + 1
                QtCore.QTimer.singleShot(150, self._run_next_batch_item)
                return
            self.statusBar().showMessage(tr("finished_code", code=code), 6000)

    def _reset_buttons(self) -> None:
        self.generate_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)

    # -------------------------------------------------------------- image ----
    def _on_copy_shortcut(self) -> None:
        fw = QtWidgets.QApplication.focusWidget()
        if isinstance(fw, (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit)):
            return
        self.copy_current_image()

    def _on_paste_shortcut(self) -> None:
        fw = QtWidgets.QApplication.focusWidget()
        if isinstance(fw, (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit)):
            return
        cb = QtWidgets.QApplication.clipboard()
        if cb is None:
            return
        md = cb.mimeData()
        if md and md.hasUrls():
            for u in md.urls():
                lp = u.toLocalFile()
                if lp and os.path.isfile(lp) and lp.lower().endswith(IMAGE_EXTS):
                    self._set_input_image(lp)
                    return
        img = cb.image()
        if not img.isNull():
            import tempfile
            tmp_dir = os.path.join(tempfile.gettempdir(), "am-studio-input")
            os.makedirs(tmp_dir, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            tmp_p = os.path.join(tmp_dir, f"clipboard_{stamp}.png")
            if img.save(tmp_p, "PNG"):
                self._set_input_image(tmp_p)

    def copy_current_image(self) -> None:
        path = getattr(self, "current_image_path", None)
        img = QtGui.QImage(path) if (path and os.path.isfile(path)) else (self.current_pixmap.toImage() if getattr(self, "current_pixmap", None) else QtGui.QImage())
        if img.isNull():
            return
        cb = QtWidgets.QApplication.clipboard()
        if cb is not None:
            cb.setImage(img)
            self.statusBar().showMessage(tr("img_copied"), 3500)

    def _bind_i18n_texts(self) -> None:
        from i18n import TEXTS
        tip_rev = {v: k for lm in TEXTS.values() for k, v in lm.items() if k.startswith("tip_")}
        for w in self.findChildren(QtWidgets.QWidget):
            if hasattr(w, "toolTip") and w.toolTip() and not w.property("_tr_tip"):
                tk = tip_rev.get(w.toolTip())
                if tk:
                    w.setProperty("_tr_tip", tk)
        self.components_box.setProperty("_tr_key", "comp_lora")
        self.logs_box.setProperty("_tr_key", "logs_sd")

    def _retranslate_ui(self) -> None:
        self.lang_btn.setText("EN" if get_lang() == "ru" else "RU")
        for w in self.findChildren(QtWidgets.QWidget):
            k = w.property("_tr_key")
            if k and hasattr(w, "setText"):
                w.setText(tr(k))
            tk = w.property("_tr_tip")
            if tk and hasattr(w, "setToolTip"):
                w.setToolTip(tr(tk))
        for box in (self.components_box, self.logs_box):
            k = box.property("_tr_key")
            if k:
                box.title = tr(k)
                box._apply_text(box.header.isChecked())
        self.prompt_edit.setPlaceholderText(tr("prompt_ph"))
        self.seed_spin.setSpecialValueText(tr("seed_auto"))
        for idx_r in range(2):
            if not getattr(self, "extra_refs", [None, None])[idx_r]:
                self._ref_btns[idx_r].setText(tr("ref_add", n=idx_r+2))
        if hasattr(self, "hd_tiles_chk") and getattr(self, "_hd_native_wh", None):
            self.hd_tiles_chk.setText(tr("hd_tiles_lbl", n=len(self._compute_tile_grid(*self._hd_native_wh))))
        cur_p_idx = self.preset_combo.currentIndex() if hasattr(self, "preset_combo") else 0
        self._reload_presets_combo()
        if 0 <= cur_p_idx < self.preset_combo.count():
            self.preset_combo.blockSignals(True)
            self.preset_combo.setCurrentIndex(cur_p_idx)
            self.preset_combo.blockSignals(False)
        for ri in range(self.res_combo.count()):
            tag = self.res_combo.itemData(ri, Qt.ItemDataRole.UserRole + 1)
            wh_i = self.res_combo.itemData(ri)
            if tag == "auto" and isinstance(wh_i, tuple):
                self.res_combo.setItemText(ri, tr("res_auto", w=wh_i[0], h=wh_i[1]))
            elif tag == "hd" and isinstance(wh_i, tuple):
                self.res_combo.setItemText(ri, tr("res_hd", w=wh_i[0], h=wh_i[1]))
            elif tag == "batch":
                self.res_combo.setItemText(ri, tr("res_batch"))
            elif isinstance(tag, str) and tag.startswith("res_"):
                self.res_combo.setItemText(ri, tr(tag))
        if not self.input_image_path and not getattr(self, "_batch_files", None):
            self.input_label.setText(tr("no_photo"))
        cur_m = "upscale" if (hasattr(self, "btn_upscale_mode") and self.btn_upscale_mode.isChecked()) else ("edit" if self.btn_edit.isChecked() else "txt")
        self.set_mode(cur_m)
        if not self.current_image_path:
            self.image_view.setText(tr("img_placeholder"))
        self._update_history_panel(self.current_image_path)

    def _switch_language_live(self, new_lang: str, dlg=None) -> None:
        if new_lang == get_lang():
            return
        set_lang(new_lang)
        self._retranslate_ui()
        if dlg is not None:
            dlg.accept()

    def _apply_placeholder(self) -> None:
        self.current_pixmap = None
        self.current_image_path = None
        self.image_view.set_compare(None, None, False)
        if hasattr(self, "btn_split_compare"):
            self.btn_split_compare.setVisible(False)
            if hasattr(self, "btn_diff_overlay"):
                self.btn_diff_overlay.setChecked(False)
                self.btn_diff_overlay.setVisible(False)
        if hasattr(self, "btn_diff_overlay"):
            self.btn_diff_overlay.setChecked(False)
            self.btn_diff_overlay.setVisible(False)
        self.image_view.setText("Изображение появится здесь после генерации" if get_lang() == "ru" else "Generated image will appear here")
        self.image_view.setPixmap(QPixmap())
        if hasattr(self, "edit_cur_btn"):
            self.edit_cur_btn.setEnabled(False)
        self.btn_rot_left.setEnabled(False)
        self.btn_rot_right.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.del_btn.setEnabled(False)

    def edit_current_image(self) -> None:
        if self.current_image_path and os.path.isfile(self.current_image_path):
            self._set_input_image(self.current_image_path)

    def _open_batch_results_dir(self) -> None:
        d = getattr(self, "_batch_dst_dir", None) or OUTPUTS_DIR
        if os.path.isdir(d):
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def _clear_batch_folder(self, keep_input: bool = False) -> None:
        self._batch_files = []
        self._batch_folder_path = None
        self._batch_dst_dir = None
        if hasattr(self, "btn_open_batch_out"):
            self.btn_open_batch_out.setVisible(False)
        if hasattr(self, "batch_grid"):
            self.batch_grid.clear()
        self.refresh_gallery()
        if hasattr(self, "center_stack"):
            self.center_stack.setCurrentIndex(0)
        self.center_title.setText(tr("preview"))
        if not keep_input and not getattr(self, "input_image_path", None):
            self.input_label.setText(tr("no_photo"))

    def open_batch_dialog(self) -> None:
        if getattr(self, "process", None) is not None and self.process.state() != QProcess.ProcessState.NotRunning:
            return
        is_ru = get_lang() == "ru"
        qs = QtCore.QSettings("AM-Studio", "AM-Studio")
        src_dir = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Выберите папку с фотографиями" if is_ru else "Select folder with images",
            qs.value("last_batch_src", HOME, type=str)
        )
        if not src_dir or not os.path.isdir(src_dir):
            return
        qs.setValue("last_batch_src", src_dir)
        files = sorted([os.path.join(src_dir, f) for f in os.listdir(src_dir) if f.lower().endswith(IMAGE_EXTS)])
        if not files:
            QtWidgets.QMessageBox.information(self, APP_NAME, "В выбранной папке не найдено изображений." if is_ru else "No supported images found in this folder.")
            return

        if not self.btn_edit.isChecked():
            self.btn_edit.setChecked(True)
        self.input_image_path = None
        self.input_thumb.setPixmap(QPixmap())
        self.btn_clear_photo.setVisible(False)
        self._batch_files = files
        self._batch_folder_path = src_dir
        folder_name = os.path.basename(src_dir.rstrip(os.sep)) or src_dir
        self.input_label.setText((f"Папка: {folder_name} ({len(files)} фото)" if is_ru else f"Folder: {folder_name} ({len(files)} files)"))
        self.center_title.setText((f"Пакетная папка: {folder_name} — {len(files)} фото (нажмите «Сгенерировать»)" if is_ru else f"Batch folder: {folder_name} — {len(files)} images (click Generate)"))

        self.batch_grid.clear()
        for fpath in files:
            reader = QtGui.QImageReader(fpath)
            reader.setAutoTransform(True)
            sz = reader.size()
            if sz.isValid():
                reader.setScaledSize(sz.scaled(148, 148, Qt.AspectRatioMode.KeepAspectRatio))
            img = reader.read()
            ico = QtGui.QIcon(QPixmap.fromImage(img)) if not img.isNull() else QtGui.QIcon()
            it = QtWidgets.QListWidgetItem(ico, os.path.basename(fpath))
            it.setToolTip(fpath)
            self.batch_grid.addItem(it)

        self.btn_split_compare.setVisible(False)
        if hasattr(self, "btn_diff_overlay"):
            self.btn_diff_overlay.setChecked(False)
            self.btn_diff_overlay.setVisible(False)
        if self.res_combo.count() == 0 or self.res_combo.itemData(0, Qt.ItemDataRole.UserRole + 1) != "batch":
            self.res_combo.insertItem(0, tr("res_batch"), (0, 0))
            self.res_combo.setItemData(0, "batch", Qt.ItemDataRole.UserRole + 1)
        self.res_combo.setCurrentIndex(0)
        self.center_stack.setCurrentIndex(1)

    def _start_loaded_batch(self, forced_mode: str = "edit") -> None:
        is_ru = get_lang() == "ru"
        files = list(getattr(self, "_batch_files", []))
        if not files:
            return
        b_mode = forced_mode
        if b_mode == "edit":
            if not self.model_combo.currentData():
                QtWidgets.QMessageBox.warning(self, APP_NAME, "Выберите модель генерации в левой панели." if is_ru else "Select a model in the left panel.")
                return
            if not self.prompt_edit.toPlainText().strip():
                QtWidgets.QMessageBox.warning(self, APP_NAME, "Выберите пресет или введите промпт в левой панели." if is_ru else "Select a preset or enter a prompt in the left panel.")
                return
        else:
            if not self._list_upscalers():
                QtWidgets.QMessageBox.warning(self, APP_NAME, "Сначала скачайте модель апскейла в Менеджере моделей." if is_ru else "Download an upscaler model in Model Manager first.")
                return

        dst_dir = OUTPUTS_DIR
        os.makedirs(dst_dir, exist_ok=True)
        if hasattr(self, "btn_open_batch_out"):
            self.btn_open_batch_out.setVisible(True)
        self._batch_active = True
        self._batch_queue = files
        self._batch_total = len(files)
        self._batch_done = 0
        self._batch_dst_dir = dst_dir
        self._batch_uid = datetime.datetime.now().strftime("%H%M%S")
        self._batch_mode = b_mode
        self._batch_auto_up2 = bool(getattr(self, "auto_upscale_chk", None) and self.auto_upscale_chk.isChecked())
        self._run_next_batch_item()

    def _run_next_batch_item(self) -> None:
        is_ru = get_lang() == "ru"
        if not getattr(self, "_batch_active", False) or not getattr(self, "_batch_queue", []):
            done, tot = getattr(self, "_batch_done", 0), getattr(self, "_batch_total", 0)
            if hasattr(self, "batch_grid") and done > 0 and done - 1 < self.batch_grid.count():
                last_it = self.batch_grid.item(done - 1)
                last_it.setText("✓ " + os.path.basename(last_it.toolTip()))
                last_it.setForeground(QtGui.QColor("#34d399"))
            dst = getattr(self, "_batch_dst_dir", OUTPUTS_DIR)
            self._batch_active, self._batch_queue = False, []
            self._reset_buttons()
            self.progress.setRange(0, 100); self.progress.setValue(100 if done > 0 else 0)
            self.progress.setFormat(f"Пакет завершён: {done}/{tot}" if is_ru else f"Batch done: {done}/{tot}")
            self.statusBar().showMessage((f"Пакет завершён: {done}/{tot}" if is_ru else f"Batch finished: {done}/{tot}"), 8000)
            return

        src_file = self._batch_queue.pop(0)
        self._batch_done += 1
        idx, tot = self._batch_done, self._batch_total
        if hasattr(self, "batch_grid"):
            if idx - 2 >= 0 and idx - 2 < self.batch_grid.count():
                prev_it = self.batch_grid.item(idx - 2)
                prev_it.setText("✓ " + os.path.basename(prev_it.toolTip()))
                prev_it.setForeground(QtGui.QColor("#34d399"))
            if idx - 1 < self.batch_grid.count():
                cur_it = self.batch_grid.item(idx - 1)
                cur_it.setText("⏳ " + os.path.basename(cur_it.toolTip()))
                cur_it.setForeground(QtGui.QColor("#fbbf24"))
                self.batch_grid.setCurrentItem(cur_it)
        base = os.path.splitext(os.path.basename(src_file))[0]
        self.statusBar().showMessage((f"Пакет {idx}/{tot}: {os.path.basename(src_file)}" if is_ru else f"Batch {idx}/{tot}: {os.path.basename(src_file)}"))

        if self._batch_mode in ("up2", "up4"):
            mult = 2 if self._batch_mode == "up2" else 4
            self._upscale_file_internal(src_file, mult, out_override=os.path.join(self._batch_dst_dir, f"{base}_{getattr(self, '_batch_uid', 'b')}_up{mult}x.png"))
            return

        model, prompt = self.model_combo.currentData(), self.prompt_edit.toPlainText().strip()
        W, H = self.res_combo.currentData()
        if W <= 0 or H <= 0:
            rdr = QtGui.QImageReader(src_file)
            rdr.setAutoTransform(True)
            r_sz = rdr.size()
            if r_sz.isValid() and r_sz.width() > 0 and r_sz.height() > 0:
                iw, ih = r_sz.width(), r_sz.height()
                if getattr(rdr.transformation(), "value", 0) in (4, 5, 6, 7):
                    iw, ih = ih, iw
                scale = 1024.0 / max(iw, ih)
                W = max(512, int(round((iw * scale) / 32.0)) * 32)
                H = max(512, int(round((ih * scale) / 32.0)) * 32)
            else:
                W, H = 1024, 1024
        steps, cfg, strength = self.steps_slider.value(), self.cfg_slider.value() / 10.0, self.strength_slider.value() / 10.0
        self.out_path = os.path.join(self._batch_dst_dir, f"{base}_{getattr(self, '_batch_uid', 'b')}_am.png")
        self._pending_hist = {
            "out_path": self.out_path, "mode": "edit", "model": os.path.basename(model),
            "prompt": prompt, "width": W, "height": H, "steps": steps, "cfg": cfg,
            "seed": -1, "strength": strength, "input_path": src_file,
        }
        edit_input = self._prepare_edit_input(src_file, max(W, H, 1536))
        args = self._build_args(model, prompt, W, H, steps, cfg, True, strength, edit_input)
        self.log_view.clear()
        self._append_log(f"[Batch {idx}/{tot}] {os.path.basename(src_file)}")
        self._append_log("$ " + self.sd_cli + " " + " ".join(args))
        self.progress.setRange(0, 0)
        self.progress.setFormat(f"Пакет {idx}/{tot}: генерация…" if is_ru else f"Batch {idx}/{tot}: generating…")
        self._stage = "load"
        self.generate_btn.setEnabled(False); self.cancel_btn.setEnabled(True)
        self._start_sd_process(args)

    def _upscale_file_internal(self, src_file: str, mult: int = 2, out_override: str = None) -> None:
        upscalers = self._list_upscalers()
        if not upscalers:
            return
        chosen = self.upscaler_combo.currentData() if hasattr(self, "upscaler_combo") else None
        up_model = chosen if (chosen and os.path.isfile(chosen)) else upscalers[0]
        src_path = self._prepare_edit_input(src_file, allow_downscale=False)
        self._upscale_src, self._upscale_mult = src_file, mult
        self._upscale_model_name = os.path.basename(up_model).lower()
        self.out_path = out_override or ts_filename(f"am_up{mult}x")
        args = ["-M", "upscale", "--upscale-model", up_model, "--upscale-tile-size", "128", "-i", src_path, "-o", self.out_path]
        self.log_view.clear(); self._append_log("$ " + self.sd_cli + " " + " ".join(args))
        self.progress.setRange(0, 0)
        self.progress.setFormat(tr("st_up", m=mult))
        self._stage = "upscale"
        self.generate_btn.setEnabled(False); self.cancel_btn.setEnabled(True)
        self._start_sd_process(args)

    def _start_sd_process(self, args: list) -> None:
        if not getattr(self, "sd_cli", None) or not os.path.isfile(self.sd_cli):
            self._batch_active = False
            self._batch_queue = []
            self._reset_buttons()
            self._append_log("[Error] sd-cli не найден." if get_lang() == "ru" else "[Error] sd-cli not found.")
            return
        self._cleanup_process()
        self._gen_id = getattr(self, "_gen_id", 0) + 1
        self.process = QProcess(self)
        self.process.setProperty("gen_id", self._gen_id)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyRead.connect(self._read_output)
        self.process.finished.connect(self._on_finished)
        self.process.errorOccurred.connect(self._on_error)
        if _load_device() == "cpu":
            args = [a for a in args if a != "--offload-to-cpu"] + ["--backend", "cpu", "--params-backend", "cpu"]
            self._append_log("[Info] Режим вычислений: Процессор (CPU, --backend cpu)." if get_lang() == "ru" else "[Info] Compute backend: CPU (--backend cpu).")
        self.process.setWorkingDirectory(os.path.dirname(self.sd_cli) or HOME)
        self.process.start(self.sd_cli, args)
        if not self.process.waitForStarted(5000):
            self._append_log("!! Не удалось запустить процесс." if get_lang() == "ru" else "!! Failed to start process.")
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.progress.setFormat(tr("start_failed"))
            self._reset_buttons()

    def upscale_current_image(self, mult: int = 2) -> None:
        if getattr(self, "_batch_files", None):
            self._start_loaded_batch(f"up{mult}")
            return
        if not self.current_image_path or not os.path.isfile(self.current_image_path):
            return
        if getattr(self, "process", None) is not None and self.process.state() != QProcess.ProcessState.NotRunning:
            return
        is_ru = get_lang() == "ru"
        upscalers = self._list_upscalers()
        if not upscalers:
            msg = ("Модель апскейла ещё не скачана. Открыть Менеджер моделей и скачать Sber Real-ESRGAN / Real-ESRGAN x4+ (~64 МБ)?"
                   if is_ru else "No upscaler model installed yet. Open Model Manager to download Sber Real-ESRGAN / Real-ESRGAN x4+ (~64 MB)?")
            if ask_yes_no(self, APP_NAME, msg):
                self.open_model_manager()
            return
        chosen_up = self.upscaler_combo.currentData() if (hasattr(self, "btn_upscale_mode") and self.btn_upscale_mode.isChecked() and hasattr(self, "upscaler_combo")) else None
        if chosen_up and os.path.isfile(chosen_up):
            up_model, up_mult = chosen_up, mult
        elif len(upscalers) == 1:
            up_model, up_mult = upscalers[0], mult
        else:
            menu = QtWidgets.QMenu(self)
            for p in upscalers:
                act = menu.addAction(f"{mult}x — {os.path.basename(p)}")
                act.setData((p, mult))
            chosen = menu.exec(QtGui.QCursor.pos())
            if not chosen:
                return
            up_model, up_mult = chosen.data()

        src_path = self._prepare_edit_input(self.current_image_path, allow_downscale=False)
        self._upscale_src = self.current_image_path
        self._upscale_mult = up_mult
        self._upscale_model_name = os.path.basename(up_model).lower()
        self.out_path = ts_filename(f"am_up{up_mult}x")
        args = ["-M", "upscale", "--upscale-model", up_model, "--upscale-tile-size", "128", "-i", src_path, "-o", self.out_path]
        self.statusBar().showMessage(" ".join([self.sd_cli] + args))
        self.log_view.clear()
        self._append_log("$ " + self.sd_cli + " " + " ".join(args))
        self.progress.setRange(0, 0)
        self.progress.setFormat(tr("st_up", m=up_mult))
        self._stage = "upscale"
        self.generate_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self._start_sd_process(args)

    def _load_bounded_pixmap(self, path: str, max_dim: int = 2048) -> QPixmap:
        reader = QtGui.QImageReader(path)
        reader.setAutoTransform(True)
        sz = reader.size()
        if sz.isValid() and max(sz.width(), sz.height()) > max_dim:
            reader.setScaledSize(sz.scaled(max_dim, max_dim, Qt.AspectRatioMode.KeepAspectRatio))
        img = reader.read()
        return QPixmap.fromImage(img) if not img.isNull() else QPixmap()

    def display_image(self, path: str) -> None:
        pix = self._load_bounded_pixmap(path, 2048)
        if pix.isNull():
            self.statusBar().showMessage("Не удалось открыть изображение." if get_lang() == "ru" else "Failed to open image.", 4000)
            return
        self.current_pixmap = pix
        self.current_image_path = path
        self.image_view.clear_brush()
        self.image_view.reset_zoom()
        self.image_view.setText("")
        if hasattr(self, "edit_cur_btn"):
            self.edit_cur_btn.setEnabled(True)
        self.btn_rot_left.setEnabled(True)
        self.btn_rot_right.setEnabled(True)
        self.copy_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
        self.del_btn.setEnabled(os.path.dirname(os.path.abspath(path)) == os.path.abspath(OUTPUTS_DIR))
        self.center_title.setText(os.path.basename(path))
        can_cmp = bool(self.btn_edit.isChecked() and self.input_image_path and os.path.isfile(self.input_image_path) and os.path.abspath(path) != os.path.abspath(self.input_image_path))
        if hasattr(self, "btn_split_compare"):
            self.btn_split_compare.setVisible(can_cmp)
            if can_cmp:
                self.btn_split_compare.setChecked(True)
        if hasattr(self, "btn_diff_overlay"):
            self.btn_diff_overlay.setVisible(can_cmp)
            if not can_cmp:
                self.btn_diff_overlay.setChecked(False)
        if hasattr(self, "btn_brush"):
            self.btn_brush.setVisible(can_cmp)
            if not can_cmp:
                self.btn_brush.setChecked(False)
        self._render_image()

    def _toggle_brush_mode(self, checked: bool) -> None:
        if checked and hasattr(self, "btn_split_compare") and self.btn_split_compare.isChecked():
            self.btn_split_compare.setChecked(False)
        if checked and hasattr(self, "btn_diff_overlay") and self.btn_diff_overlay.isChecked():
            self.btn_diff_overlay.setChecked(False)
        if hasattr(self, "brush_panel"):
            self.brush_panel.setVisible(bool(checked))
        self.image_view.set_brush_mode(bool(checked))
        if checked:
            self._render_image()

    def _undo_brush_stroke(self) -> None:
        if self.image_view.undo_brush():
            self._render_image()

    def _apply_brush_edits(self) -> None:
        comp = getattr(self.image_view, "_brush_composited", None)
        if comp is None or comp.isNull():
            return
        os.makedirs(OUTPUTS_DIR, exist_ok=True)
        out_path = ts_filename("am_brush")
        comp.save(out_path, "PNG")
        self.image_view.clear_brush()
        if hasattr(self, "btn_brush"):
            self.btn_brush.setChecked(False)
        self.refresh_gallery()
        self.display_image(out_path)
        self.statusBar().showMessage(tr("brush_saved"), 5000)

    def _render_image(self) -> None:
        if self.current_pixmap is None or self.current_pixmap.isNull():
            return
        has_in = bool(self.input_image_path and os.path.isfile(self.input_image_path))
        want_diff = bool(hasattr(self, "btn_diff_overlay") and self.btn_diff_overlay.isVisible() and self.btn_diff_overlay.isChecked() and has_in)
        can_cmp = bool(hasattr(self, "btn_split_compare") and self.btn_split_compare.isVisible() and self.btn_split_compare.isChecked() and has_in)
        cmp_pix = None
        want_brush = bool(hasattr(self, "btn_brush") and self.btn_brush.isVisible() and self.btn_brush.isChecked() and has_in)
        if can_cmp or want_diff or want_brush:
            if getattr(self, "_cached_cmp_path", None) != self.input_image_path or getattr(self, "_cached_cmp_pix", None) is None:
                self._cached_cmp_path = self.input_image_path
                self._cached_cmp_pix = self._load_bounded_pixmap(self.input_image_path, 2048)
            cmp_pix = self._cached_cmp_pix
        disp_pm = self.current_pixmap
        if want_diff and cmp_pix is not None and not cmp_pix.isNull():
            dk = (cmp_pix.cacheKey(), self.current_pixmap.cacheKey())
            if getattr(self, "_cached_diff_key", None) != dk:
                self._cached_diff_key = dk
                self._cached_diff_pix = _build_diff_overlay_pixmap(cmp_pix, self.current_pixmap)
            if self._cached_diff_pix is not None and not self._cached_diff_pix.isNull():
                disp_pm = self._cached_diff_pix
        scaled = disp_pm.scaled(self.image_view.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.image_view.setPixmap(scaled)
        self.image_view.set_compare(cmp_pix, disp_pm, can_cmp)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._render_image()

    def delete_current_image(self) -> None:
        path = self.current_image_path
        if not path or not os.path.isfile(path):
            return
        is_ru = get_lang() == "ru"
        msg = f"Удалить файл {os.path.basename(path)}?" if is_ru else f"Delete {os.path.basename(path)}?"
        res = ask_yes_no(self, APP_NAME, msg)
        if res:
            try:
                os.remove(path)
                self._remove_history_record(path)
                self._apply_placeholder()
                self.refresh_gallery()
                self.statusBar().showMessage((f"Удалено: {os.path.basename(path)}" if is_ru else f"Deleted: {os.path.basename(path)}"), 4000)
            except OSError as exc:
                QtWidgets.QMessageBox.warning(self, APP_NAME, (f"Не удалось удалить файл: {exc}" if is_ru else f"Failed to delete file: {exc}"))

    def save_as(self) -> None:
        if not self.current_image_path:
            return
        is_ru = get_lang() == "ru"
        qs = QtCore.QSettings("AM-Studio", "AM-Studio")
        save_dir = qs.value("last_save_dir", OUTPUTS_DIR, type=str)
        if not save_dir or not os.path.isdir(save_dir):
            save_dir = OUTPUTS_DIR
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            None, tr("save_as"),
            os.path.join(save_dir, "saved"),
            "PNG (*.png);;JPEG (*.jpg);;TIFF (*.tiff *.tif);;WebP (*.webp)")
        if not path:
            return
        qs.setValue("last_save_dir", os.path.dirname(path))
        if os.path.exists(path):
            q_msg = f"Файл «{os.path.basename(path)}» уже существует. Перезаписать?" if is_ru else f"File «{os.path.basename(path)}» already exists. Overwrite?"
            if not ask_yes_no(self, APP_NAME, q_msg):
                return
        ok_save = False
        try:
            if os.path.splitext(self.current_image_path)[1].lower() == os.path.splitext(path)[1].lower():
                shutil.copy2(self.current_image_path, path)
                ok_save = True
            else:
                rd = QtGui.QImageReader(self.current_image_path)
                im = rd.read()
                if not im.isNull():
                    ok_save = im.save(path)
        except Exception:
            ok_save = False
        if ok_save:
            self.statusBar().showMessage((f"Сохранено: {os.path.basename(path)}" if is_ru else f"Saved: {os.path.basename(path)}"))
        else:
            QtWidgets.QMessageBox.warning(self, APP_NAME, ("Не удалось сохранить файл." if is_ru else "Failed to save file."))

    # ------------------------------------------------------------- gallery ---
    def clear_all_outputs(self) -> None:
        is_ru = get_lang() == "ru"
        if not os.path.isdir(OUTPUTS_DIR):
            return
        files = [f for f in os.listdir(OUTPUTS_DIR) if f.lower().endswith(IMAGE_EXTS)]
        if not files:
            return
        ans = QtWidgets.QMessageBox.question(
            self, APP_NAME,
            (f"Удалить все изображения из ленты ({len(files)} шт.)?" if is_ru else f"Delete all {len(files)} images from gallery?"),
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No
        )
        if ans != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        for f in files:
            try:
                os.remove(os.path.join(OUTPUTS_DIR, f))
            except OSError:
                pass
        self._thumb_cache = {}
        try:
            if os.path.isfile(self._history_file()):
                os.remove(self._history_file())
        except OSError:
            pass
        if getattr(self, "current_image_path", None) and os.path.dirname(os.path.abspath(self.current_image_path)) == os.path.abspath(OUTPUTS_DIR):
            self._apply_placeholder()
        self.refresh_gallery()

    def refresh_gallery(self) -> None:
        self.gallery.clear()
        gal_dir = OUTPUTS_DIR
        if not os.path.isdir(gal_dir):
            return
        files = [f for f in os.listdir(gal_dir) if f.lower().endswith(IMAGE_EXTS)]
        try:
            files.sort(key=lambda f: os.path.getmtime(os.path.join(OUTPUTS_DIR, f)), reverse=True)
        except OSError:
            pass
        cache = getattr(self, "_thumb_cache", None)
        if cache is None:
            cache = {}
            self._thumb_cache = cache
        valid_set = set(files)
        for k in list(cache.keys()):
            if os.path.basename(k[0]) not in valid_set:
                cache.pop(k, None)
        while len(cache) > 200:
            cache.pop(next(iter(cache)))
        for name in files:
            full = os.path.join(OUTPUTS_DIR, name)
            try:
                mt = os.path.getmtime(full)
            except OSError:
                mt = 0
            icon = cache.get((full, mt))
            if icon is None:
                reader = QtGui.QImageReader(full)
                reader.setAutoTransform(True)
                sz = reader.size()
                if sz.isValid():
                    reader.setScaledSize(sz.scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio))
                img = reader.read()
                if img.isNull():
                    continue
                icon = QtGui.QIcon(QPixmap.fromImage(img))
                cache[(full, mt)] = icon
            item = QtWidgets.QListWidgetItem(icon, name)
            item.setData(Qt.ItemDataRole.UserRole, full)
            item.setSizeHint(QtCore.QSize(112, 128))
            item.setToolTip(full)
            self.gallery.addItem(item)

    def open_model_manager(self) -> None:
        self.show_settings(1)

    def show_about(self) -> None:
        self.show_settings(3)

    def show_settings(self, initial_tab: int = 0) -> None:
        is_ru = get_lang() == "ru"
        class _SafeSettingsDialog(QtWidgets.QDialog):
            def __init__(self, parent=None):
                super().__init__(parent)
                self._mm_ref = None
            def closeEvent(self, ev):
                if self._mm_ref is not None and self._mm_ref.is_downloading():
                    QtWidgets.QMessageBox.information(self, APP_NAME, tr("mm_busy_close"))
                    ev.ignore()
                    return
                super().closeEvent(ev)
        dlg = _SafeSettingsDialog(self)
        dlg.setWindowTitle("Центр управления — AM-Studio" if is_ru else "Control Center — AM-Studio")
        dlg.setMinimumSize(700, 560)
        main_lay = QtWidgets.QVBoxLayout(dlg)
        main_lay.setContentsMargins(12, 12, 12, 12)
        main_lay.setSpacing(10)

        tabs = QtWidgets.QTabWidget()
        main_lay.addWidget(tabs, 1)

        # ---------------- TAB 0: ОСНОВНЫЕ ----------------
        tab_gen = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(tab_gen)
        lay.setContentsMargins(10, 12, 10, 10)
        lay.setSpacing(10)

        th_box = QtWidgets.QGroupBox("Тема оформления" if is_ru else "Appearance theme")
        th_lay = QtWidgets.QHBoxLayout(th_box)
        b_dark = self._btn("🌙 Тёмная" if is_ru else "🌙 Dark")
        b_gray = self._btn("◐ Серая" if is_ru else "◐ Gray")
        b_light = self._btn("☀️ Светлая" if is_ru else "☀️ Light")
        for b, mode in ((b_dark, "dark"), (b_gray, "gray"), (b_light, "light")):
            b.setCheckable(True)
            b.setChecked(CURRENT_THEME == mode)
        def _switch_th(mode: str):
            _save_theme(mode)
            b_dark.setChecked(mode == "dark")
            b_gray.setChecked(mode == "gray")
            b_light.setChecked(mode == "light")
            app = QtWidgets.QApplication.instance()
            if app is not None:
                apply_style(app, mode)
        b_dark.clicked.connect(lambda: _switch_th("dark"))
        b_gray.clicked.connect(lambda: _switch_th("gray"))
        b_light.clicked.connect(lambda: _switch_th("light"))
        th_lay.addWidget(b_dark)
        th_lay.addWidget(b_gray)
        th_lay.addWidget(b_light)
        lay.addWidget(th_box)

        lang_box = QtWidgets.QGroupBox("Язык интерфейса" if is_ru else "Interface language")
        lang_lay = QtWidgets.QHBoxLayout(lang_box)
        b_ru = self._btn("🇷🇺 Русский")
        b_en = self._btn("🇬🇧 English")
        b_ru.setCheckable(True); b_en.setCheckable(True)
        b_ru.setChecked(is_ru); b_en.setChecked(not is_ru)
        b_ru.clicked.connect(lambda: self._switch_language_live("ru", dlg))
        b_en.clicked.connect(lambda: self._switch_language_live("en", dlg))
        lang_lay.addWidget(b_ru); lang_lay.addWidget(b_en)
        lay.addWidget(lang_box)

        gb = QtWidgets.QGroupBox("Папка хранения моделей" if is_ru else "Models storage folder")
        gl = QtWidgets.QVBoxLayout(gb)
        pl = QtWidgets.QLabel(MODELS_DIR)
        pl.setWordWrap(True)
        pl.setStyleSheet("color: #9ecbff; font-family: monospace;")
        gl.addWidget(pl)
        def _apply_dir_change(new_d: str):
            self._set_models_dir(new_d, pl)
            mm.models_dir = MODELS_DIR
            mm.comp_dir = COMPONENTS_DIR
            mm._fill()
        b_chg = self._btn("📂 Изменить папку…" if is_ru else "📂 Change folder…", lambda: (d := QtWidgets.QFileDialog.getExistingDirectory(dlg, "Папка моделей" if is_ru else "Models folder", MODELS_DIR)) and _apply_dir_change(d))
        b_rst = self._btn("↩ По умолчанию" if is_ru else "↩ Default", lambda: _apply_dir_change(DEFAULT_MODELS_DIR))
        gl.addWidget(self._row(b_chg, b_rst))
        lay.addWidget(gb)

        c_gb = QtWidgets.QGroupBox("Дополнительная папка ComfyUI (необязательно)" if is_ru else "Extra ComfyUI folder (optional)")
        c_gl = QtWidgets.QVBoxLayout(c_gb)
        c_pl = QtWidgets.QLabel(_load_comfyui_dir() or ("Не подключена" if is_ru else "Not connected"))
        c_pl.setWordWrap(True)
        c_pl.setStyleSheet("color: #9ecbff; font-family: monospace;")
        c_gl.addWidget(c_pl)
        def _set_comfy_dir(nd: str):
            _write_config({"comfyui_dir": nd})
            c_pl.setText(nd or ("Не подключена" if is_ru else "Not connected"))
            self.refresh_models()
            self.refresh_components()
            self._auto_select_components()
        b_c_chg = self._btn("📂 Выбрать папку ComfyUI…" if is_ru else "📂 Select ComfyUI folder…",
                            lambda: (d := QtWidgets.QFileDialog.getExistingDirectory(dlg, "ComfyUI", _load_comfyui_dir() or HOME)) and _set_comfy_dir(d))
        b_c_clr = self._btn("✕ Отключить" if is_ru else "✕ Disconnect", lambda: _set_comfy_dir(""))
        c_gl.addWidget(self._row(b_c_chg, b_c_clr))
        lay.addWidget(c_gb)

        dev_box = QtWidgets.QGroupBox("Устройство вычислений" if is_ru else "Compute device")
        dev_lay = QtWidgets.QHBoxLayout(dev_box)
        b_gpu = self._btn("⚡ Авто (GPU)" if is_ru else "⚡ Auto (GPU)")
        b_cpu = self._btn("🧠 Процессор (CPU)" if is_ru else "🧠 Processor (CPU)")
        b_gpu.setCheckable(True); b_cpu.setCheckable(True)
        cur_dev = _load_device()
        b_gpu.setChecked(cur_dev == "auto"); b_cpu.setChecked(cur_dev == "cpu")
        def _switch_dev(mode: str):
            _save_device(mode)
            b_gpu.setChecked(mode == "auto"); b_cpu.setChecked(mode == "cpu")
        b_gpu.clicked.connect(lambda: _switch_dev("auto"))
        b_cpu.clicked.connect(lambda: _switch_dev("cpu"))
        dev_lay.addWidget(b_gpu); dev_lay.addWidget(b_cpu)
        lay.addWidget(dev_box)

        b_upd = self._btn("🔄 Проверить обновления на GitHub" if is_ru else "🔄 Check for updates on GitHub", lambda: self._check_github_updates(dlg))
        lay.addWidget(b_upd)
        lay.addStretch(1)
        tabs.addTab(tab_gen, "⚙ Основные" if is_ru else "⚙ General")

        # ---------------- TAB 1: МОДЕЛИ ----------------
        mm = ModelManagerDialog(dlg, MODELS_DIR, COMPONENTS_DIR)
        dlg._mm_ref = mm
        mm.setWindowFlags(Qt.WindowType.Widget)
        if hasattr(mm, "btn_close"):
            mm.btn_close.hide()
        tabs.addTab(mm, "⬇ Модели" if is_ru else "⬇ Models")

        # ---------------- TAB 2: ПРЕСЕТЫ ----------------
        tab_pr = QtWidgets.QWidget()
        pr_lay = QtWidgets.QHBoxLayout(tab_pr)
        pr_lay.setContentsMargins(10, 12, 10, 10)
        pr_lay.setSpacing(10)

        left_pr = QtWidgets.QVBoxLayout()
        pr_list = QtWidgets.QListWidget()
        pr_list.setMinimumWidth(220)
        left_pr.addWidget(pr_list, 1)
        ord_row = QtWidgets.QHBoxLayout()
        b_pr_new = self._btn("+ Новый" if is_ru else "+ New")
        b_pr_up = self._btn("↑")
        b_pr_dn = self._btn("↓")
        b_pr_del = self._btn("🗑")
        b_pr_up.setFixedWidth(34); b_pr_dn.setFixedWidth(34); b_pr_del.setFixedWidth(36)
        ord_row.addWidget(b_pr_new, 1)
        ord_row.addWidget(b_pr_up)
        ord_row.addWidget(b_pr_dn)
        ord_row.addWidget(b_pr_del)
        left_pr.addLayout(ord_row)
        io_row = QtWidgets.QHBoxLayout()
        b_pr_exp = self._btn("📤 Экспорт .json" if is_ru else "📤 Export .json")
        b_pr_imp = self._btn("📥 Импорт .json" if is_ru else "📥 Import .json")
        io_row.addWidget(b_pr_exp, 1)
        io_row.addWidget(b_pr_imp, 1)
        left_pr.addLayout(io_row)
        pr_lay.addLayout(left_pr, 2)

        right_pr = QtWidgets.QVBoxLayout()
        right_pr.setSpacing(6)
        right_pr.addWidget(self._label("Название пресета:" if is_ru else "Preset title:", "groupTitle"))
        ed_pr_title = QtWidgets.QLineEdit()
        right_pr.addWidget(ed_pr_title)
        right_pr.addWidget(self._label("Промпт:" if is_ru else "Prompt:", "groupTitle"))
        ed_pr_prompt = QtWidgets.QTextEdit()
        ed_pr_prompt.setAcceptRichText(False)
        ed_pr_prompt.setMinimumHeight(80)
        right_pr.addWidget(ed_pr_prompt)
        right_pr.addWidget(self._label("Негативный промпт:" if is_ru else "Negative prompt:", "groupTitle"))
        ed_pr_neg = QtWidgets.QLineEdit()
        right_pr.addWidget(ed_pr_neg)

        sp_row = QtWidgets.QHBoxLayout()
        sp_steps = QtWidgets.QSpinBox(); sp_steps.setRange(1, 50); sp_steps.setValue(4)
        sp_cfg = QtWidgets.QDoubleSpinBox(); sp_cfg.setRange(1.0, 15.0); sp_cfg.setSingleStep(0.5); sp_cfg.setValue(1.0)
        sp_str = QtWidgets.QDoubleSpinBox(); sp_str.setRange(0.1, 1.0); sp_str.setSingleStep(0.05); sp_str.setValue(0.5)
        sp_row.addWidget(self._label("Steps:")); sp_row.addWidget(sp_steps)
        sp_row.addWidget(self._label("CFG:")); sp_row.addWidget(sp_cfg)
        sp_row.addWidget(self._label("Strength:")); sp_row.addWidget(sp_str)
        right_pr.addLayout(sp_row)

        pr_hint = QtWidgets.QLabel("Встроенные пресеты доступны только для просмотра (нажмите «+ Новый» или «Копировать в свои», чтобы отредактировать)." if is_ru else "Built-in presets are read-only (click «+ New» or «Copy to custom» to customize).")
        pr_hint.setObjectName("hint")
        pr_hint.setWordWrap(True)
        right_pr.addWidget(pr_hint)

        act_pr_row = QtWidgets.QHBoxLayout()
        b_pr_copy = self._btn("📋 Копировать в свои" if is_ru else "📋 Copy to custom")
        b_pr_save = self._btn("💾 Сохранить изменения" if is_ru else "💾 Save changes")
        b_pr_save.setObjectName("primaryBtn")
        act_pr_row.addWidget(b_pr_copy)
        act_pr_row.addWidget(b_pr_save, 1)
        right_pr.addLayout(act_pr_row)
        right_pr.addStretch(1)
        pr_lay.addLayout(right_pr, 3)

        def _refill_pr_editor(select_u_idx: int = -1):
            pr_list.blockSignals(True)
            pr_list.clear()
            user_items = self._load_user_presets()
            for idx_u, up in enumerate(user_items):
                it = QtWidgets.QListWidgetItem("★ " + str(up.get("title", "")))
                it.setData(Qt.ItemDataRole.UserRole, ("user", idx_u, up))
                pr_list.addItem(it)
            sys_titles = get_preset_titles()
            for idx_s, sp in enumerate(PRESETS):
                if idx_s == 0:
                    continue
                t_s = sys_titles[idx_s] if idx_s < len(sys_titles) else sp.get("title", "")
                it = QtWidgets.QListWidgetItem("🔒 " + str(t_s))
                it.setData(Qt.ItemDataRole.UserRole, ("sys", idx_s, sp))
                pr_list.addItem(it)
            pr_list.blockSignals(False)
            if pr_list.count() > 0:
                target = select_u_idx if 0 <= select_u_idx < len(user_items) else 0
                pr_list.setCurrentRow(target)
                _on_pr_sel(pr_list.currentItem(), None)

        def _on_pr_sel(cur, _prev):
            if not cur:
                return
            kind, u_idx, data = cur.data(Qt.ItemDataRole.UserRole)
            is_u = (kind == "user")
            ed_pr_title.setText(str(data.get("title", "")))
            ed_pr_prompt.setPlainText(str(data.get("prompt", "")))
            ed_pr_neg.setText(str(data.get("neg", "")))
            sp_steps.setValue(int(data.get("steps", 4)))
            sp_cfg.setValue(float(data.get("cfg", 1.0)))
            sp_str.setValue(float(data.get("strength", 0.5)))
            for w_ed in (ed_pr_title, ed_pr_prompt, ed_pr_neg, sp_steps, sp_cfg, sp_str):
                w_ed.setEnabled(is_u)
            b_pr_save.setEnabled(is_u)
            b_pr_del.setEnabled(is_u)
            b_pr_up.setEnabled(is_u and u_idx > 0)
            b_pr_dn.setEnabled(is_u and u_idx < len(self._load_user_presets()) - 1)

        pr_list.currentItemChanged.connect(_on_pr_sel)

        def _pr_create_new(from_current: bool = False):
            items = self._load_user_presets()
            base_t = ed_pr_title.text().strip() if from_current else ("Мой пресет" if is_ru else "My preset")
            new_item = {
                "title": (base_t + " (копия)" if (from_current and is_ru) else (base_t + " (copy)" if from_current else f"{base_t} #{len(items)+1}")),
                "prompt": ed_pr_prompt.toPlainText().strip() if from_current else self.prompt_edit.toPlainText().strip(),
                "neg": ed_pr_neg.text().strip() if from_current else self.neg_prompt_edit.text().strip(),
                "steps": sp_steps.value() if from_current else self.steps_slider.value(),
                "cfg": round(sp_cfg.value(), 1) if from_current else round(self.cfg_slider.value() / 10.0, 1),
                "strength": round(sp_str.value(), 2) if from_current else round(self.strength_slider.value() / 10.0, 2),
            }
            items.insert(0, new_item)
            self._write_user_presets(items)
            self._reload_presets_combo(select_title=new_item["title"])
            _refill_pr_editor(0)

        def _pr_save_cur():
            cur = pr_list.currentItem()
            if not cur:
                return
            kind, u_idx, _ = cur.data(Qt.ItemDataRole.UserRole)
            t_val = ed_pr_title.text().strip()
            items = self._load_user_presets()
            if kind == "user" and t_val and 0 <= u_idx < len(items):
                items[u_idx] = {
                    "title": t_val,
                    "prompt": ed_pr_prompt.toPlainText().strip(),
                    "neg": ed_pr_neg.text().strip(),
                    "steps": sp_steps.value(),
                    "cfg": round(sp_cfg.value(), 1),
                    "strength": round(sp_str.value(), 2),
                }
                self._write_user_presets(items)
                self._reload_presets_combo(select_title=t_val)
                _refill_pr_editor(u_idx)

        def _pr_move(delta: int):
            cur = pr_list.currentItem()
            if not cur:
                return
            kind, u_idx, _ = cur.data(Qt.ItemDataRole.UserRole)
            items = self._load_user_presets()
            nxt = u_idx + delta
            if kind == "user" and 0 <= u_idx < len(items) and 0 <= nxt < len(items):
                items[u_idx], items[nxt] = items[nxt], items[u_idx]
                self._write_user_presets(items)
                self._reload_presets_combo(select_title=items[nxt].get("title"))
                _refill_pr_editor(nxt)

        def _pr_delete_cur():
            cur = pr_list.currentItem()
            if not cur:
                return
            kind, u_idx, _ = cur.data(Qt.ItemDataRole.UserRole)
            items = self._load_user_presets()
            if kind == "user" and 0 <= u_idx < len(items):
                items.pop(u_idx)
                self._write_user_presets(items)
                self._reload_presets_combo()
                _refill_pr_editor(max(0, u_idx - 1))

        b_pr_new.clicked.connect(lambda: _pr_create_new(False))
        b_pr_copy.clicked.connect(lambda: _pr_create_new(True))
        b_pr_save.clicked.connect(_pr_save_cur)
        b_pr_up.clicked.connect(lambda: _pr_move(-1))
        b_pr_dn.clicked.connect(lambda: _pr_move(1))
        def _pr_export():
            items = self._load_user_presets()
            if not items:
                QtWidgets.QMessageBox.information(dlg, APP_NAME, "Нет пользовательских пресетов для экспорта." if is_ru else "No custom presets to export.")
                return
            fp, _ = QtWidgets.QFileDialog.getSaveFileName(dlg, "Экспорт пресетов" if is_ru else "Export presets", os.path.join(HOME, "am_studio_presets.json"), "JSON (*.json)")
            if fp:
                with open(fp, "w", encoding="utf-8") as f_out:
                    json.dump(items, f_out, ensure_ascii=False, indent=2)
                self.statusBar().showMessage((f"Экспортировано: {len(items)} пресет(ов)" if is_ru else f"Exported {len(items)} preset(s)"), 4000)

        def _pr_import():
            fp, _ = QtWidgets.QFileDialog.getOpenFileName(dlg, "Импорт пресетов" if is_ru else "Import presets", HOME, "JSON (*.json)")
            if not fp:
                return
            try:
                with open(fp, "r", encoding="utf-8") as f_in:
                    raw = json.load(f_in)
                if isinstance(raw, dict):
                    raw = [raw]
                if not isinstance(raw, list):
                    raise ValueError("Invalid JSON format")
                existing = self._load_user_presets()
                titles = {x.get("title") for x in existing}
                added = 0
                for item in raw:
                    if isinstance(item, dict) and item.get("title") and item.get("prompt"):
                        t = str(item["title"]).strip()
                        if t in titles:
                            t = f"{t} (imp)"
                        existing.insert(0, {
                            "title": t,
                            "prompt": str(item["prompt"]).strip(),
                            "neg": str(item.get("neg", "")).strip(),
                            "steps": int(item.get("steps", 4)),
                            "cfg": float(item.get("cfg", 1.0)),
                            "strength": float(item.get("strength", 0.5)),
                        })
                        titles.add(t)
                        added += 1
                self._write_user_presets(existing)
                self._reload_presets_combo()
                _refill_pr_editor(0)
                QtWidgets.QMessageBox.information(dlg, APP_NAME, (f"Импортировано пресетов: {added}" if is_ru else f"Imported presets: {added}"))
            except Exception as exc:
                QtWidgets.QMessageBox.warning(dlg, APP_NAME, (f"Ошибка импорта: {exc}" if is_ru else f"Import error: {exc}"))

        b_pr_del.clicked.connect(_pr_delete_cur)
        b_pr_exp.clicked.connect(_pr_export)
        b_pr_imp.clicked.connect(_pr_import)
        _refill_pr_editor(0)
        tabs.addTab(tab_pr, "★ Пресеты" if is_ru else "★ Presets")

        tab_help = build_help_tab(APP_VERSION, OUTPUTS_DIR)
        tabs.addTab(tab_help, "? Справка" if is_ru else "? Help")

        tabs.setCurrentIndex(max(0, min(3, int(initial_tab))))
        bot_row = QtWidgets.QHBoxLayout()
        b_site = self._btn("🌐 amgasanov.ru", lambda: QDesktopServices.openUrl(QUrl("https://amgasanov.ru/am-studio")))
        b_gh = self._btn("GitHub", lambda: QDesktopServices.openUrl(QUrl("https://github." + "com/amgasanoff/AM-Studio")))
        b_ok = self._btn("Закрыть" if is_ru else "Close", dlg.accept)
        bot_row.addWidget(b_site)
        bot_row.addWidget(b_gh)
        bot_row.addStretch(1)
        bot_row.addWidget(b_ok)
        main_lay.addLayout(bot_row)

        dlg.exec()
        self.refresh_models()
        self.refresh_components()
        if getattr(mm, "installed_main_file", None):
            i = self.model_combo.findText(mm.installed_main_file)
            if i >= 0:
                self.model_combo.setCurrentIndex(i)
        self._auto_select_components()

    def _user_presets_file(self) -> str:
        return os.path.join(AM_DIR, "presets.json")

    def _load_user_presets(self) -> list[dict]:
        fp = self._user_presets_file()
        try:
            if os.path.isfile(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return [x for x in data if isinstance(x, dict) and x.get("title")]
        except Exception:
            pass
        return []

    def _write_user_presets(self, items: list[dict]) -> None:
        os.makedirs(AM_DIR, exist_ok=True)
        tmp = self._user_presets_file() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self._user_presets_file())

    def _reload_presets_combo(self, select_title: str | None = None) -> None:
        if not hasattr(self, "preset_combo"):
            return
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self._all_presets: list[dict] = []
        sys_titles = get_preset_titles()
        for i, pr in enumerate(PRESETS):
            item = dict(pr)
            item["_user"] = False
            self._all_presets.append(item)
            self.preset_combo.addItem(sys_titles[i] if i < len(sys_titles) else pr.get("title", ""))
        for up in self._load_user_presets():
            item = dict(up)
            item["_user"] = True
            self._all_presets.append(item)
            self.preset_combo.addItem("★ " + str(up.get("title", "")))
        target_idx = 0
        if select_title:
            for i, it in enumerate(self._all_presets):
                if it.get("_user") and it.get("title") == select_title:
                    target_idx = i
                    break
        self.preset_combo.setCurrentIndex(target_idx)
        self.preset_combo.blockSignals(False)
        if hasattr(self, "btn_del_preset"):
            cur_u = 0 <= target_idx < len(self._all_presets) and bool(self._all_presets[target_idx].get("_user"))
            self.btn_del_preset.setVisible(cur_u)

    def _enhance_prompt(self) -> None:
        is_ru = get_lang() == "ru"
        raw = self.prompt_edit.toPlainText().strip()
        if not raw:
            QtWidgets.QMessageBox.information(self, APP_NAME, "Сначала введите краткую идею промпта." if is_ru else "Enter a brief prompt idea first.")
            return
        m_low = self.model_combo.currentText().lower()
        is_edit = self.btn_edit.isChecked()
        is_modern = any(k in m_low for k in ("fibo2", "flux", "qwen", "ideogram", "z_image", "z-image", "krea2", "krea-2", "iris-3b", "iris_3b", "minimax"))
        has_cyr = bool(re.search(r"[А-Яа-яЁё]", raw))

        if is_edit:
            if "fibo2" in m_low or "qwen" in m_low or "flux" in m_low or "minimax" in m_low:
                addon = (
                    ", при этом полностью сохранить черты лица, возраст, выражение, позу, одежду и естественное освещение исходного снимка без искажений и «пластиковой» кожи"
                    if has_cyr else
                    ", while strictly preserving the exact facial identity, age, expression, pose, clothing, and natural lighting of the original image with realistic textures and no artifacts"
                )
            else:
                addon = (
                    ", аккуратно сохраняя исходную композицию и детали, естественный свет, высокая детализация"
                    if has_cyr else
                    ", preserving original composition and identity, natural lighting, high detail, clean textures"
                )
        else:
            if not is_modern:
                addon = (
                    ", профессиональная фотография, мягкий студийный свет, высокая детализация, чёткий фокус, естественные цвета"
                    if has_cyr else
                    ", masterpiece, best quality, highly detailed, sharp focus, professional lighting, rich natural colors"
                )
                if not self.neg_prompt_edit.text().strip():
                    self.neg_prompt_edit.setText("blurry, low quality, worst quality, deformed, ugly, artifacts, watermark, text")
            elif "krea" in m_low:
                addon = (
                    ", естественное киношное освещение, живая текстура кожи с порами, съёмка на 35мм объектив, мягкая глубина резкости, без пластикового эффекта"
                    if has_cyr else
                    ", natural cinematic daylight, authentic skin texture with visible pores, shot on 35mm lens, shallow depth of field, realistic film grain, no plastic sheen"
                )
            elif "ideogram" in m_low:
                addon = (
                    ", выверенная графическая композиция, чёткая типографика без опечаток, сбалансированный свет, студийное качество"
                    if has_cyr else
                    ", balanced editorial composition, crisp legible typography with zero spelling errors, clean studio lighting, sharp focus"
                )
            else:
                addon = (
                    ", фотореалистичная съёмка, мягкое направленное освещение, естественные цвета и фактуры материалов, высокая детализация, чистый кадр"
                    if has_cyr else
                    ", photorealistic editorial photography, soft directional natural lighting, authentic material textures and colors, crisp focus, shallow depth of field"
                )

        if addon.strip(", ").lower()[:28] not in raw.lower():
            self.prompt_edit.setPlainText(raw.rstrip(" ,.") + addon)
            self.statusBar().showMessage("Промпт улучшен под выбранную модель" if is_ru else "Prompt enhanced for selected model", 3500)

    def _save_user_preset(self) -> None:
        is_ru = get_lang() == "ru"
        prompt = self.prompt_edit.toPlainText().strip()
        if not prompt:
            QtWidgets.QMessageBox.warning(self, APP_NAME, "Сначала введите текст промпта." if is_ru else "Enter a prompt first.")
            return
        idlg = QtWidgets.QInputDialog(self)
        idlg.setWindowTitle("Сохранить пресет" if is_ru else "Save preset")
        idlg.setLabelText("Название пресета:" if is_ru else "Preset name:")
        idlg.setMinimumWidth(440)
        idlg.resize(440, 140)
        if idlg.layout(): idlg.layout().setSizeConstraint(QtWidgets.QLayout.SizeConstraint.SetDefaultConstraint)
        ok = bool(idlg.exec())
        title = idlg.textValue()
        title = title.strip()
        if not ok or not title:
            return
        items = [x for x in self._load_user_presets() if x.get("title") != title]
        items.insert(0, {
            "title": title,
            "prompt": prompt,
            "neg": self.neg_prompt_edit.text().strip(),
            "steps": self.steps_slider.value(),
            "cfg": round(self.cfg_slider.value() / 10.0, 1),
            "strength": round(self.strength_slider.value() / 10.0, 2) if hasattr(self, "strength_slider") else 0.5,
        })
        self._write_user_presets(items)
        self._reload_presets_combo(select_title=title)
        self.statusBar().showMessage((f"Пресет «{title}» сохранён" if is_ru else f"Preset «{title}» saved"), 4000)

    def _delete_user_preset(self) -> None:
        idx = self.preset_combo.currentIndex()
        all_p = getattr(self, "_all_presets", [])
        if idx < 0 or idx >= len(all_p) or not all_p[idx].get("_user"):
            return
        is_ru = get_lang() == "ru"
        title = str(all_p[idx].get("title", ""))
        if not ask_yes_no(self, APP_NAME, (f"Удалить пресет «{title}»?" if is_ru else f"Delete preset «{title}»?")):
            return
        items = [x for x in self._load_user_presets() if x.get("title") != title]
        self._write_user_presets(items)
        self._reload_presets_combo()
        self.statusBar().showMessage((f"Пресет «{title}» удалён" if is_ru else f"Preset «{title}» deleted"), 4000)

    def _apply_preset(self, idx: int) -> None:
        all_p = getattr(self, "_all_presets", [])
        is_user = 0 <= idx < len(all_p) and bool(all_p[idx].get("_user"))
        if hasattr(self, "btn_del_preset"):
            self.btn_del_preset.setVisible(is_user)
        if idx < 0 or idx >= len(all_p):
            return
        pr = all_p[idx]
        if pr.get("prompt"):
            self.prompt_edit.setPlainText(pr["prompt"])
        self.neg_prompt_edit.setText(pr.get("neg", ""))
        if pr.get("steps") is not None:
            self.steps_slider.setValue(int(pr["steps"]))
        if pr.get("cfg") is not None:
            self.cfg_slider.setValue(int(round(float(pr["cfg"]) * 10)))
        if pr.get("strength") is not None and hasattr(self, "strength_slider"):
            self.strength_slider.setValue(int(round(float(pr["strength"]) * 10)))


    def toggle_lang(self) -> None:
        self._switch_language_live("en" if get_lang() == "ru" else "ru")

    def _set_models_dir(self, new_dir: str, lbl_widget=None) -> None:
        global MODELS_DIR, COMPONENTS_DIR, LORAS_DIR
        MODELS_DIR = new_dir
        COMPONENTS_DIR = os.path.join(MODELS_DIR, "components")
        LORAS_DIR = os.path.join(MODELS_DIR, "loras")
        ensure_dirs()
        _write_config({"models_dir": "" if os.path.abspath(new_dir) == os.path.abspath(DEFAULT_MODELS_DIR) else new_dir})
        if lbl_widget is not None:
            lbl_widget.setText(MODELS_DIR)
        self.refresh_models()
        self.refresh_components()
        self._auto_select_components()

    def _check_github_updates(self, parent_dlg) -> None:
        is_ru = get_lang() == "ru"
        gh_api = "https://api.github." + "com/repos/amgasanoff/AM-Studio/releases/latest"
        gh_rel = "https://github." + "com/amgasanoff/AM-Studio/releases"
        btn = self.sender()
        orig_txt = btn.text() if isinstance(btn, QtWidgets.QPushButton) else ""
        if isinstance(btn, QtWidgets.QPushButton):
            btn.setEnabled(False)
            btn.setText("⏳ Проверка…" if is_ru else "⏳ Checking…")
        self.statusBar().showMessage("Проверка обновлений…" if is_ru else "Checking for updates…", 4000)

        class _UpdBridge(QtCore.QObject):
            finished = QtCore.pyqtSignal(object, object)

        bridge = _UpdBridge(self)
        self._upd_bridge = bridge

        def _on_done(info, err):
            if isinstance(btn, QtWidgets.QPushButton):
                try:
                    btn.setEnabled(True)
                    btn.setText(orig_txt)
                except RuntimeError:
                    pass
            target = parent_dlg if (parent_dlg and parent_dlg.isVisible()) else self
            if err is not None:
                QtWidgets.QMessageBox.warning(target, "Обновление" if is_ru else "Update", f"Не удалось проверить обновления:\n{err}" if is_ru else f"Failed to check updates:\n{err}")
                return
            tag = str(info.get("tag_name", "")).strip()
            def _vtuple(v): return tuple(int(x) for x in re.findall(r"\d+", v))
            if tag and _vtuple(tag) > _vtuple(APP_VERSION):
                box = QtWidgets.QMessageBox(target)
                box.setWindowTitle("Обновление" if is_ru else "Update")
                box.setText(f"Доступна новая версия: {tag} (текущая {APP_VERSION})." if is_ru else f"New version available: {tag} (current {APP_VERSION}).")
                b_open = box.addButton("Открыть GitHub" if is_ru else "Open GitHub", QtWidgets.QMessageBox.ButtonRole.AcceptRole)
                box.addButton("Позже" if is_ru else "Later", QtWidgets.QMessageBox.ButtonRole.RejectRole)
                box.exec()
                if box.clickedButton() == b_open:
                    QDesktopServices.openUrl(QUrl(info.get("html_url") or gh_rel))
            else:
                QtWidgets.QMessageBox.information(target, "Обновление" if is_ru else "Update", f"Установлена актуальная версия ({APP_VERSION})." if is_ru else f"Latest version installed ({APP_VERSION}).")

        bridge.finished.connect(_on_done)

        def _worker():
            try:
                req = urllib.request.Request(gh_api, headers={"User-Agent": f"AM-Studio/{APP_VERSION}", "Accept": "application/vnd.github+json"})
                info = json.loads(urllib.request.urlopen(req, timeout=10, context=_SSL_CTX).read().decode("utf-8", "replace"))
                bridge.finished.emit(info, None)
            except Exception as exc:
                bridge.finished.emit(None, str(exc))

        threading.Thread(target=_worker, daemon=True).start()

    def _history_file(self) -> str:
        return os.path.join(OUTPUTS_DIR, "history.json")

    def _load_history(self) -> dict:
        hp = self._history_file()
        try:
            if os.path.isfile(hp):
                with open(hp, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _save_history_record(self, img_path: str, rec: dict) -> None:
        try:
            os.makedirs(OUTPUTS_DIR, exist_ok=True)
            data = self._load_history()
            data[os.path.basename(img_path)] = rec
            if len(data) > 500:
                for k in list(data.keys())[:-500]:
                    data.pop(k, None)
            tmp = self._history_file() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self._history_file())
        except Exception:
            pass

    def _remove_history_record(self, img_path: str) -> None:
        try:
            data = self._load_history()
            if data.pop(os.path.basename(img_path), None) is not None:
                tmp = self._history_file() + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                os.replace(tmp, self._history_file())
        except Exception:
            pass

    def _update_history_panel(self, path: str | None) -> None:
        if not hasattr(self, "hist_lbl"):
            return
        is_ru = get_lang() == "ru"
        if not path:
            self.hist_lbl.setText(tr("select_in_gal"))
            self.btn_restore_hist.setEnabled(False)
            return
        rec = self._load_history().get(os.path.basename(path))
        if not isinstance(rec, dict):
            self.hist_lbl.setText((f"{os.path.basename(path)}\n(нет сохранённых параметров)" if is_ru else f"{os.path.basename(path)}\n(no saved parameters)"))
            self.btn_restore_hist.setEnabled(False)
            return
        pr = str(rec.get("prompt", "")).strip()
        if len(pr) > 95:
            pr = pr[:92] + "..."
        info = (
            f"<b>{rec.get('model', '')}</b><br>"
            f"{rec.get('width', '?')}×{rec.get('height', '?')} · Steps: {rec.get('steps', '?')} · CFG: {rec.get('cfg', '?')} · Seed: {rec.get('seed', -1)}<br>"
            f"<i>{pr}</i>"
        )
        self.hist_lbl.setText(info)
        self.btn_restore_hist.setEnabled(True)

    def _restore_selected_history(self) -> None:
        item = self.gallery.currentItem()
        path = item.data(Qt.ItemDataRole.UserRole) if item else getattr(self, "current_image_path", None)
        self._restore_history_for_path(path)

    def _restore_history_for_path(self, path: str | None) -> None:
        if not path:
            return
        is_ru = get_lang() == "ru"
        rec = self._load_history().get(os.path.basename(path))
        if not isinstance(rec, dict):
            self.statusBar().showMessage("Для этого файла нет сохранённых параметров." if is_ru else "No saved parameters for this image.", 4000)
            return
        if rec.get("mode") == "edit":
            self.btn_edit.setChecked(True)
        else:
            self.btn_txt.setChecked(True)
        m_name = str(rec.get("model", ""))
        if m_name:
            idx = self.model_combo.findText(m_name)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
        self.prompt_edit.setPlainText(str(rec.get("prompt", "")))
        self.neg_prompt_edit.setText(str(rec.get("neg_prompt", "")))
        w, h = rec.get("width"), rec.get("height")
        if w and h:
            for i in range(self.res_combo.count()):
                if self.res_combo.itemData(i) == (w, h):
                    self.res_combo.setCurrentIndex(i)
                    break
        if rec.get("steps") is not None:
            self.steps_slider.setValue(int(rec["steps"]))
        if rec.get("cfg") is not None:
            self.cfg_slider.setValue(int(round(float(rec["cfg"]) * 10)))
        if rec.get("strength") is not None and hasattr(self, "strength_slider"):
            self.strength_slider.setValue(int(round(float(rec["strength"]) * 10)))
        if rec.get("seed") is not None and hasattr(self, "seed_spin"):
            self.seed_spin.setValue(int(rec["seed"]))
        self.statusBar().showMessage(f"Настройки восстановлены из {os.path.basename(path)}" if is_ru else f"Settings restored from {os.path.basename(path)}", 5000)

    def _on_gallery_clicked(self, item) -> None:
        path = item.data(Qt.ItemDataRole.UserRole)
        if path:
            self.display_image(path)
            self._update_history_panel(path)

    def _on_gallery_menu(self, pos) -> None:
        item = self.gallery.itemAt(pos)
        if not item:
            return
        self.gallery.setCurrentItem(item)
        menu = QtWidgets.QMenu(self)
        is_ru = get_lang() == "ru"
        act_rst = menu.addAction("↺ Повторить настройки" if is_ru else "↺ Restore settings")
        act_del = menu.addAction("Удалить изображение" if is_ru else "Delete image")
        chosen = menu.exec(self.gallery.mapToGlobal(pos))
        if chosen == act_rst:
            self._restore_history_for_path(item.data(Qt.ItemDataRole.UserRole))
        elif chosen == act_del:
            self._delete_selected_gallery_item()

    def _delete_selected_gallery_item(self) -> None:
        item = self.gallery.currentItem()
        if not item:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if not path or not os.path.isfile(path):
            return
        is_ru = get_lang() == "ru"
        msg = f"Удалить файл {os.path.basename(path)}?" if is_ru else f"Delete {os.path.basename(path)}?"
        res = ask_yes_no(self, APP_NAME, msg)
        if res:
            try:
                os.remove(path)
                self._remove_history_record(path)
                if self.current_image_path == path:
                    self._apply_placeholder()
                self.refresh_gallery()
                self.statusBar().showMessage((f"Удалено: {os.path.basename(path)}" if is_ru else f"Deleted: {os.path.basename(path)}"), 4000)
            except OSError as exc:
                QtWidgets.QMessageBox.warning(self, APP_NAME, (f"Не удалось удалить файл: {exc}" if is_ru else f"Failed to delete file: {exc}"))


# ----------------------------------------------------------------------------
# Тёмная тема (QSS) в духе AMD Amuse
# ----------------------------------------------------------------------------
def _ensure_check_icon() -> str:
    import tempfile
    icon_p = os.path.join(tempfile.gettempdir(), "am_studio_check_white.png")
    pm = QtGui.QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    pt = QtGui.QPainter(pm)
    pt.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    pen = QtGui.QPen(QtGui.QColor("#ffffff"), 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    pt.setPen(pen)
    pt.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(3.3, 8.3), QtCore.QPointF(6.6, 11.5), QtCore.QPointF(12.7, 4.7)]))
    pt.end()
    pm.save(icon_p, "PNG")
    return icon_p.replace("\\", "/")

def apply_style(app: QtWidgets.QApplication, theme: str | None = None) -> None:
    t_now = theme or CURRENT_THEME
    pal = QtGui.QPalette()
    if t_now == "light":
        pal.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor("#f3f4f7"))
        pal.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor("#181a1f"))
        pal.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor("#ffffff"))
        pal.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor("#181a1f"))
        pal.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor("#ffffff"))
        pal.setColor(QtGui.QPalette.ColorRole.ButtonText, QtGui.QColor("#181a1f"))
        pal.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor("#dbe4f0"))
        pal.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor("#181a1f"))
    else:
        bg_w = "#262626" if t_now == "gray" else "#141518"
        bg_b = "#2c2c2c" if t_now == "gray" else "#181a1e"
        pal.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor(bg_w))
        pal.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor("#e8e8ea"))
        pal.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor(bg_b))
        pal.setColor(QtGui.QPalette.ColorRole.AlternateBase, QtGui.QColor("#23252c"))
        pal.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor("#e8e8ea"))
        pal.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor("#2b2e36"))
        pal.setColor(QtGui.QPalette.ColorRole.ButtonText, QtGui.QColor("#e8e8ea"))
        pal.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor("#2b579a"))
        pal.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor("#ffffff"))
    app.setPalette(pal)
    if (theme or CURRENT_THEME) == "light":
        light_qss = """
        * { font-family: 'Inter','Segoe UI','Noto Sans',sans-serif; font-size: 13px; }
        QMainWindow, QWidget { background-color: #f3f4f7; color: #181a1f; }
        QScrollArea { background: transparent; border: none; }
        QScrollArea > QWidget > QWidget { background: transparent; }
        QScrollBar:vertical { background: #e6e8ee; width: 10px; margin: 0; }
        QScrollBar::handle:vertical { background: #c2c6d1; border-radius: 5px; min-height: 24px; }
        QScrollBar::handle:vertical:hover { background: #a5abb8; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #e6e8ee; height: 10px; margin: 0; }
        QScrollBar::handle:horizontal { background: #c2c6d1; border-radius: 5px; min-width: 24px; }
        QStatusBar { background: #e9ebf0; color: #4b5563; border-top: 1px solid #d5d8e0; }
        #appTitle { color: #111827; font-size: 17px; font-weight: 700; }
        #groupTitle, .groupTitle { font-weight: 600; color: #4b5563; font-size: 12px; text-transform: uppercase; letter-spacing: .5px; }
        #centerTitle { font-size: 14px; font-weight: 600; color: #1f2937; }
        #hint, .hint { color: #6b7280; font-size: 12px; }
        #sliderValue { color: #111827; font-weight: 600; min-width: 26px; }
        QComboBox { background: #ffffff; color: #181a1f; border: 1px solid #cfd4df; border-radius: 4px; padding: 4px 28px 4px 8px; }
            QSpinBox { background: #ffffff; color: #181a1f; border: 1px solid #cfd4df; border-radius: 4px; padding: 4px 20px 4px 6px; }
        QComboBox:hover, QSpinBox:hover { border-color: #9ca3af; }
        ArrowComboBox::drop-down { border: none; width: 28px; }
            ArrowSpinBox::up-button, ArrowSpinBox::down-button { border: none; background: transparent; width: 22px; }
        QComboBox QAbstractItemView { background: #ffffff; color: #181a1f; border: 1px solid #cfd4df; selection-background-color: #ed1c24; selection-color: #ffffff; }
        QSlider::groove:horizontal { height: 4px; background: #d1d5db; border-radius: 2px; }
        QSlider::sub-page:horizontal { background: #ed1c24; border-radius: 2px; }
        QSlider::add-page:horizontal { background: #d1d5db; border-radius: 2px; }
        QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; background: #ed1c24; }
        QPushButton { background: #ffffff; color: #1f2937; border: 1px solid #cfd4df; border-radius: 4px; padding: 5px 10px; }
        QPushButton:hover { background: #f9fafb; border-color: #9ca3af; }
        QPushButton:disabled { color: #9ca3af; background: #eceef3; border-color: #dcdfe6; }
        QPushButton:checked { background: #ed1c24; color: #ffffff; border-color: #ed1c24; }
        #primaryBtn { background: #ed1c24; color: #ffffff; font-weight: 700; border: 1px solid #ed1c24; }
        #primaryBtn:hover { background: #d9161e; }
        #primaryBtn:disabled { background: #f3a6a9; color: #ffffff; border-color: #f3a6a9; }
        QProgressBar { background: #ffffff; border: 1px solid #cfd4df; border-radius: 6px; text-align: center; color: #111827; }
        QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #c8141b, stop:1 #ed1c24); border-radius: 5px; }
        QPlainTextEdit, QTextEdit { background: #ffffff; border: 1px solid #cfd4df; border-radius: 7px; padding: 6px; color: #181a1f; }
        #logView { font-family: 'JetBrains Mono','DejaVu Sans Mono',monospace; font-size: 12px; }
        #collapsible { background: #ffffff; border: 1px solid #d5d8e0; border-radius: 8px; }
        #collapsibleHeader { background: #ebedf2; text-align: left; padding: 8px 10px; border: none; font-weight: 600; color: #1f2937; }
        #collapsibleHeader:hover { background: #e1e4ec; }
        #imageView { background: #e5e7ed; border: 1px solid #cfd4df; border-radius: 10px; color: #6b7280; }
        QTabWidget::pane { border: 1px solid #d5d8e0; border-radius: 6px; background: #ffffff; } QTabBar::tab { background: #e5e7ed; color: #374151; padding: 7px 14px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; font-weight: 600; } QTabBar::tab:selected { background: #ffffff; color: #111827; border: 1px solid #d5d8e0; border-bottom-color: #ffffff; } QGroupBox { border: 1px solid #d5d8e0; border-radius: 8px; margin-top: 8px; padding-top: 8px; font-weight: 600; }
        QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
        QTreeView, QListView, QListWidget { background: #ffffff; alternate-background-color: #f6f7fa; color: #181a1f; border: 1px solid #d5d8e0; border-radius: 8px; }
        QHeaderView::section { background-color: #ebedf2; color: #374151; padding: 4px; border: none; border-right: 1px solid #d5d8e0; }
        QListWidget::item { margin: 4px; border-radius: 6px; padding: 3px; }
        QListWidget::item:hover { background: #f3f4f6; }
        QListWidget::item:selected { background: #fee2e2; border: 1px solid #ed1c24; color: #111827; }
        QCheckBox { spacing: 8px; }
        QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px; border: 1.5px solid #9ca3af; background: #ffffff; }
        QCheckBox::indicator:hover { border-color: #ed1c24; background: #f9fafb; }
        QCheckBox::indicator:checked { background: #ed1c24; border-color: #ed1c24; image: url(__CHECK_ICON__); }
        """
        app.setStyleSheet(light_qss.replace("__CHECK_ICON__", _ensure_check_icon()))
        return
    qss = """
    * { font-family: 'Inter','Segoe UI','Noto Sans',sans-serif; font-size: 13px; }
    QMainWindow, QWidget { background-color: #141518; color: #e8e8ea; }
    QScrollArea { background: transparent; border: none; }
    QScrollArea > QWidget > QWidget { background: transparent; }
    QScrollBar:vertical { background: #1b1c20; width: 10px; margin: 0; }
    QScrollBar::handle:vertical { background: #34363d; border-radius: 5px; min-height: 24px; }
    QScrollBar::handle:vertical:hover { background: #4a4d55; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
    QScrollBar:horizontal { background: #1b1c20; height: 10px; margin: 0; }
    QScrollBar::handle:horizontal { background: #34363d; border-radius: 5px; min-width: 24px; }
    QStatusBar { background: #101113; color: #9aa0a6; border-top: 1px solid #23252b; }

    #appTitle { color: #ffffff; font-size: 17px; font-weight: 700; }
    #appTitle, .groupTitle, #groupTitle { color: #ffffff; }
    #groupTitle, .groupTitle { font-weight: 600; color: #cfd2d6; font-size: 12px;
                               text-transform: uppercase; letter-spacing: .5px; }
    #centerTitle { font-size: 14px; font-weight: 600; color: #d8dadd; }
    #hint, .hint { color: #8b9096; font-size: 12px; }
    #sliderValue { color: #ffffff; font-weight: 600; min-width: 26px; }

    QComboBox { background: #202228; border: 1px solid #30323a; border-radius: 4px;
                padding: 4px 28px 4px 8px; }
    QComboBox:hover { border-color: #454952; }
    ArrowComboBox::drop-down { border: none; width: 28px; }
            ArrowSpinBox::up-button, ArrowSpinBox::down-button { border: none; background: transparent; width: 22px; }
    ArrowComboBox::down-arrow { image: none; border-left: 4px solid transparent;
                            border-right: 4px solid transparent; border-top: 5px solid #9aa0a6;
                            margin-right: 8px; }
    QComboBox QAbstractItemView { background: #202228; border: 1px solid #30323a;
                                  selection-background-color: #ed1c24; }
    QComboBox QAbstractItemView::item { padding: 5px; }

    QSlider::groove:horizontal { height: 4px; background: #30323a; border-radius: 2px; }
    QSlider::sub-page:horizontal { background: #ed1c24; border-radius: 2px; }
    QSlider::add-page:horizontal { background: #30323a; border-radius: 2px; }
    QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0;
                                 border-radius: 7px; background: #ffffff; }
    QSlider::handle:horizontal:hover { background: #ffd9db; }

    QPushButton { background: #23252c; color: #e8e8ea; border: 1px solid #34363d;
                  border-radius: 4px; padding: 5px 10px; }
    QPushButton:hover { background: #2b2e36; border-color: #454952; }
    QPushButton:pressed { background: #23252c; }
    QPushButton:disabled { color: #5c6066; background: #1c1e23; border-color: #26282e; }
    QPushButton:checked { background: #ed1c24; color: #ffffff; border-color: #ed1c24; }
    QPushButton:checked:hover { background: #ff2f37; }
    #primaryBtn { background: #ed1c24; color: #ffffff; font-weight: 700;
                  border: 1px solid #ed1c24; }
    #primaryBtn:hover { background: #ff2f37; }
    #primaryBtn:disabled { background: #5a2326; color: #b8898c; border-color: #5a2326; }

    QProgressBar { background: #202228; border: 1px solid #30323a; border-radius: 6px;
                   text-align: center; color: #ffffff; }
    QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                       stop:0 #b3141b, stop:1 #ed1c24); border-radius: 5px; }

    QPlainTextEdit, QTextEdit { background: #181a1e; border: 1px solid #2c2e35;
                                border-radius: 7px; padding: 6px; color: #d8dadd; }
    QPlainTextEdit:focus, QTextEdit:focus { border-color: #4a4d55; }
    #logView { font-family: 'JetBrains Mono','DejaVu Sans Mono',monospace; font-size: 12px; }

    QTabWidget::pane { border: 1px solid #2c2e35; border-radius: 6px; background: #181a1e; } QTabBar::tab { background: #202228; color: #9aa0a6; padding: 7px 14px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; font-weight: 600; } QTabBar::tab:selected { background: #181a1e; color: #ffffff; border: 1px solid #2c2e35; border-bottom-color: #181a1e; } #collapsible { background: #181a1e; border: 1px solid #2c2e35; border-radius: 8px; }
    #collapsibleHeader { background: #1e2026; text-align: left; padding: 8px 10px;
                         border: none; font-weight: 600; color: #d8dadd; }
    #collapsibleHeader:hover { background: #262932; }

    
    QFileDialog QToolBar, QFileDialog QToolButton { background-color: #d8dade; color: #181a1f; border-radius: 4px; }
    QFileDialog QListView::item:selected, QFileDialog QTreeView::item:selected { background-color: #2b579a; color: #ffffff; }
    #imageView { background: #0e0f11; border: 1px solid #23252b; border-radius: 10px;
                 color: #6b7078; }

    QTreeView, QListView { background-color: #181a1e; alternate-background-color: #1e2026; color: #e8e8ea; border: 1px solid #2c2e35; }
    QHeaderView::section { background-color: #202228; color: #cfd2d6; padding: 4px; border: none; border-right: 1px solid #30323a; }
    QListWidget { background: #181a1e; border: 1px solid #2c2e35; border-radius: 8px; }
    QListWidget::item { margin: 4px; border-radius: 6px; padding: 3px; }
    QListWidget::item:hover { background: #23252c; }
    QListWidget::item:selected { background: #3a1214; border: 1px solid #ed1c24; }
    QCheckBox { spacing: 8px; }
    QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px; border: 1.5px solid #8b95a5; background: #2b303b; }
    QCheckBox::indicator:hover { border-color: #ed1c24; background: #343a46; }
    QCheckBox::indicator:checked { background: #ed1c24; border-color: #ed1c24; image: url(__CHECK_ICON__); }
    """
    if (theme or CURRENT_THEME) == "gray":
        qss = (
            qss.replace("#141518", "#737373")
               .replace("#181a1e", "#7d7d7d")
               .replace("#1b1c20", "#6e6e6e")
               .replace("#101113", "#666666")
               .replace("#202228", "#6b6b6b")
               .replace("#23252c", "#666666")
               .replace("#2b2e36", "#5c5c5c")
               .replace("#30323a", "#595959")
               .replace("#34363d", "#555555")
               .replace("#0e0f11", "#808080")
               .replace("#23252b", "#5c5c5c")
               .replace("#2c2e35", "#5c5c5c")
               .replace("#1e2026", "#696969")
               .replace("#262932", "#5e5e5e")
               .replace("#e8e8ea", "#f5f5f5")
               .replace("#d8dadd", "#f5f5f5")
               .replace("#cfd2d6", "#ececec")
               .replace("#8b9096", "#e0e0e0")
               .replace("#6b7078", "#e5e5e5")
               .replace("#ed1c24", "#3b6ea5")
               .replace("#ff2f37", "#487eb8")
               .replace("#b3141b", "#2d5785")
               .replace("#3a1214", "#4a5d73").replace("#1c1e23", "#686868").replace("#26282e", "#5c5c5c").replace("#5c6066", "#b8b8b8").replace("#5a2326", "#4b627a").replace("#b8898c", "#c8d4e0").replace("#2b303b", "#666666").replace("#343a46", "#5c5c5c").replace("#8b95a5", "#c8c8c8")
        )
        qss += "\nQPlainTextEdit:focus, QTextEdit:focus, QLineEdit:focus { border: 2px solid #5aa2f0; background: #666666; }"
    app.setStyleSheet(qss.replace("__CHECK_ICON__", _ensure_check_icon()))


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    os.makedirs(AM_DIR, exist_ok=True)
    for fn in os.listdir(AM_DIR):
        if fn.startswith((".tmp_in_", "am_in_")):
            try:
                os.remove(os.path.join(AM_DIR, fn))
            except OSError:
                pass
    def _excepthook(exc_type, exc_val, exc_tb):
        try:
            with open(os.path.join(AM_DIR, "crash.log"), "a", encoding="utf-8") as lf:
                import traceback
                lf.write("".join(traceback.format_exception(exc_type, exc_val, exc_tb)) + "\n")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_val, exc_tb)
    sys.excepthook = _excepthook
    app.setDesktopFileName("am-studio")
    if os.path.isfile("/usr/share/icons/hicolor/scalable/apps/am-studio.svg"):
        app.setWindowIcon(QtGui.QIcon("/usr/share/icons/hicolor/scalable/apps/am-studio.svg"))
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")
    apply_style(app)

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
