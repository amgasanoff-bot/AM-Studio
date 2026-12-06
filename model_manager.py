from i18n import tr, get_lang
import os
import time
import urllib.request
import ssl
try:
    import certifi
    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl._create_unverified_context()

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

HF = "https://huggingface." + "co"

MODEL_CATALOG = [
    {
        "title": "FLUX.2 Klein 4B (Q4_K_M · 6–8 ГБ VRAM · Текст и Фото)",
        "desc": "Универсальная быстрая модель (4 шага, CFG 1.0): создание по тексту + редактирование фото. Для видеокарт 6–8 ГБ.",
        "size": "~5.1 ГБ",
        "main_file": "flux-2-klein-4b-Q4_K_M.gguf",
        "files": [
            ("models", "flux-2-klein-4b-Q4_K_M.gguf", f"{HF}/unsloth/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_K_M.gguf"),
            ("components", "Qwen3-4B-Q4_K_M.gguf", f"{HF}/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title": "FLUX.2 Klein 9B (Q4_K_M · 12–16 ГБ VRAM · Текст и Фото)",
        "desc": "Студийный фотореализм за 4 шага (CFG 1.0): создание по тексту + редактирование фото. Для видеокарт от 12 ГБ.",
        "size": "~10.5 ГБ",
        "main_file": "flux-2-klein-9b-Q4_K_M.gguf",
        "files": [
            ("models", "flux-2-klein-9b-Q4_K_M.gguf", f"{HF}/unsloth/FLUX.2-klein-9b-GGUF/resolve/main/flux-2-klein-9b-Q4_K_M.gguf"),
            ("components", "Qwen3-8B-Q4_K_M.gguf", f"{HF}/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title": "Fibo 2.0 Edit Turbo (Q4_K_M · 8–12 ГБ VRAM · Реставрация и Текст)",
        "desc": "Лучшая для реставрации, раскрашивания и правки фото + генерация по тексту (4–6 шагов, CFG 1.0). Для карт 8–12 ГБ.",
        "size": "~8.4 ГБ",
        "main_file": "fibo2_edit_turbo-Q4_K_M.gguf",
        "files": [
            ("models", "fibo2_edit_turbo-Q4_K_M.gguf", f"{HF}/Abiray/Fibo-2.0-edit-turbo-GGUF/resolve/main/fibo2_edit_turbo-Q4_K_M.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-4B-Instruct-F16.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-F16.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title": "Fibo 2.0 Edit Turbo (Q8_0 · 16–24 ГБ VRAM · Реставрация и Текст)",
        "desc": "Максимальное качество реставрации, правки фото и генерации (4–6 шагов, CFG 1.0). Для мощных карт 16–24 ГБ.",
        "size": "~12.2 ГБ",
        "main_file": "fibo2_edit_turbo-Q8_0.gguf",
        "files": [
            ("models", "fibo2_edit_turbo-Q8_0.gguf", f"{HF}/Abiray/Fibo-2.0-edit-turbo-GGUF/resolve/main/fibo2_edit_turbo-Q8_0.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-4B-Instruct-F16.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-F16.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title": "SDXL-Turbo 1.0 (fp16 · 6–8 ГБ VRAM · Только текст / img2img)",
        "desc": "Сверхбыстрая генерация за 4 шага (CFG 1.0–1.5) с поддержкой негативного промпта. Для карт от 6 ГБ.",
        "size": "~6.5 ГБ",
        "main_file": "sd_xl_turbo_1.0_fp16.safetensors",
        "files": [
            ("models", "sd_xl_turbo_1.0_fp16.safetensors", f"{HF}/stabilityai/sdxl-turbo/resolve/main/sd_xl_turbo_1.0_fp16.safetensors"),
        ],
    },
    {
        "title": "FLUX.1-schnell (Q4_K_S · 12+ ГБ VRAM · Только текст)",
        "desc": "Классическая генерация по тексту с высокой детализацией (4 шага, CFG 1.0). Для карт от 12 ГБ VRAM.",
        "size": "~11.5 ГБ",
        "main_file": "flux1-schnell-Q4_K_S.gguf",
        "files": [
            ("models", "flux1-schnell-Q4_K_S.gguf", f"{HF}/city96/FLUX.1-schnell-gguf/resolve/main/flux1-schnell-Q4_K_S.gguf"),
            ("components", "clip_l.safetensors", f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors"),
            ("components", "t5xxl_fp8_e4m3fn.safetensors", f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors"),
            ("components", "ae.safetensors", f"{HF}/ffxvs/vae-flux/resolve/main/ae.safetensors"),
        ],
    },
    {
        "title": "Upscaler: Sber Real-ESRGAN x4 (ai-forever · ~64 МБ)",
        "desc": "Апскейлер 4x от Sber (ai-forever) для фото и реставрации. Работает без Python/PyTorch (нажмите «Апскейл 4x» под фото).",
        "size": "~64 МБ",
        "main_file": "Sber-RealESRGAN_x4.pth",
        "files": [
            ("components", "Sber-RealESRGAN_x4.pth", f"{HF}/ai-forever/Real-ESRGAN/resolve/main/RealESRGAN_x4.pth"),
        ],
    },
    {
        "title": "Upscaler: Real-ESRGAN x4+ (Фото / Универсальный · ~64 МБ)",
        "desc": "Классический фотореалистичный апскейлер 4x для портретов и любых изображений. Работает нативно на Vulkan / Metal.",
        "size": "~64 МБ",
        "main_file": "RealESRGAN_x4plus.pth",
        "files": [
            ("components", "RealESRGAN_x4plus.pth", f"{HF}/lllyasviel/Annotators/resolve/main/RealESRGAN_x4plus.pth"),
        ],
    },
    {
        "title": "Upscaler: 4x-UltraSharp (Чёткие детали · ~67 МБ)",
        "desc": "Апскейлер 4x с повышенной резкостью мелких текстур кожи, волос и реставрированных фото.",
        "size": "~67 МБ",
        "main_file": "4x-UltraSharp.pth",
        "files": [
            ("components", "4x-UltraSharp.pth", f"{HF}/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.pth"),
        ],
    },
]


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
    btn_no = QtWidgets.QPushButton("Нет")
    btn_yes = QtWidgets.QPushButton("Да")
    btn_yes.setObjectName("primaryBtn")
    for b in (btn_no, btn_yes):
        b.setMinimumSize(88, 32)
    btn_no.clicked.connect(dlg.reject)
    btn_yes.clicked.connect(dlg.accept)
    row.addWidget(btn_no)
    row.addWidget(btn_yes)
    lay.addLayout(row)
    return dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted

class ModelDownloadWorker(QtCore.QThread):
    progress_changed = QtCore.pyqtSignal(int, str)
    finished_ok = QtCore.pyqtSignal(str)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, entry: dict, models_dir: str, comp_dir: str):
        super().__init__()
        self.entry = entry
        self.models_dir = models_dir
        self.comp_dir = comp_dir
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        os.makedirs(self.models_dir, exist_ok=True)
        os.makedirs(self.comp_dir, exist_ok=True)
        files = self.entry["files"]
        for idx, (folder, fname, url) in enumerate(files, start=1):
            if self._cancelled:
                self.failed.emit("Загрузка отменена.")
                return
            dest = os.path.join(self.comp_dir if folder == "components" else self.models_dir, fname)
            if os.path.isfile(dest) and os.path.getsize(dest) >= 1024 * 1024:
                continue
            part = dest + ".part"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "AM-Studio/0.2.0"})
                with urllib.request.urlopen(req, timeout=30, context=_SSL_CTX) as resp:
                    tot = int(resp.headers.get("Content-Length") or 0)
                    done = 0
                    t0 = time.time()
                    with open(part, "wb") as f:
                        while not self._cancelled:
                            chunk = resp.read(524288)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                            spd = (done / 1048576) / max(0.1, time.time() - t0)
                            pct = int(done * 100 / tot) if tot > 0 else 0
                            txt = f"[{idx}/{len(files)}] {fname}: {done/1048576:.0f}/{tot/1048576:.0f} МБ ({spd:.1f} МБ/с)"
                            self.progress_changed.emit(pct, txt)
                if self._cancelled or os.path.getsize(part) < 1048576:
                    if os.path.exists(part):
                        os.remove(part)
                    self.failed.emit("Загрузка прервана или файл не найден.")
                    return
                os.replace(part, dest)
            except Exception as exc:
                if os.path.exists(part):
                    os.remove(part)
                self.failed.emit(f"Ошибка {fname}: {exc}")
                return
        self.finished_ok.emit(self.entry["main_file"])


class ModelManagerDialog(QtWidgets.QDialog):
    def __init__(self, parent, models_dir: str, comp_dir: str):
        super().__init__(parent)
        self.models_dir = models_dir
        self.comp_dir = comp_dir
        self.worker = None
        self.installed_main_file = None
        self.setWindowTitle(tr("mm_title"))
        self.resize(680, 440)

        v = QtWidgets.QVBoxLayout(self)
        v.addWidget(QtWidgets.QLabel(tr("mm_intro")))
        self.lw = QtWidgets.QListWidget()
        self.lw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lw.currentRowChanged.connect(self._upd)
        v.addWidget(self.lw, 1)

        self.lbl = QtWidgets.QLabel(tr("mm_ready"))
        v.addWidget(self.lbl)
        self.pb = QtWidgets.QProgressBar()
        self.pb.setVisible(False)
        v.addWidget(self.pb)

        row = QtWidgets.QHBoxLayout()
        self.btn_dl = QtWidgets.QPushButton("Скачать")
        self.btn_dl.setObjectName("primaryBtn")
        self.btn_dl.clicked.connect(self._start)
        self.btn_del = QtWidgets.QPushButton(tr("mm_btn_del"))
        self.btn_del.clicked.connect(self._delete_model)
        self.btn_stop = QtWidgets.QPushButton(tr("mm_btn_cancel"))
        self.btn_stop.setVisible(False)
        self.btn_stop.clicked.connect(lambda: self.worker.cancel() if self.worker else None)
        self.btn_close = QtWidgets.QPushButton(tr("mm_btn_close"))
        self.btn_close.clicked.connect(self.reject)
        for b in (self.btn_dl, self.btn_del, self.btn_stop, self.btn_close):
            b.setMinimumHeight(32)
            row.addWidget(b)
        v.addLayout(row)
        self._fill()

    def _is_ok(self, e: dict) -> bool:
        for fld, fn, _ in e["files"]:
            fp = os.path.join(self.comp_dir if fld == "components" else self.models_dir, fn)
            if not os.path.isfile(fp) or os.path.getsize(fp) < 1048576:
                return False
        return True

    def _fill(self) -> None:
        self.lw.setWordWrap(True)
        self.lw.setSpacing(4)
        self.lw.clear()
        for e in MODEL_CATALOG:
            ok = self._is_ok(e)
            st = tr("mm_installed") if ok else f"⬇  {e['size']}"
            it = QtWidgets.QListWidgetItem(f"{e['title']}    {st}\n{e['desc']}")
            it.setData(Qt.ItemDataRole.UserRole, e)
            if ok:
                it.setForeground(QtGui.QColor("#3fb950"))
            self.lw.addItem(it)
        self.lw.setCurrentRow(0)

    def _upd(self) -> None:
        it = self.lw.currentItem()
        if it:
            e = it.data(Qt.ItemDataRole.UserRole)
            ok = self._is_ok(e)
            self.btn_dl.setText(tr("mm_btn_installed") if ok else f"Скачать ({e['size']})")
            self.btn_dl.setEnabled(not ok)
            main_fp = os.path.join(self.models_dir, e["main_file"])
            self.btn_del.setEnabled(os.path.isfile(main_fp))

    def _delete_model(self) -> None:
        it = self.lw.currentItem()
        if not it:
            return
        e = it.data(Qt.ItemDataRole.UserRole)
        main_fp = os.path.join(self.models_dir, e["main_file"])
        if not os.path.isfile(main_fp):
            return
        res = ask_yes_no(self, "AM-Studio", f"Удалить файл модели {e['main_file']} с диска?\n(Общие компоненты в папке components сохранятся)")
        if res:
            try:
                os.remove(main_fp)
                self.lbl.setText(f"Удалено: {e['main_file']}")
                self._fill()
            except OSError as exc:
                QtWidgets.QMessageBox.warning(self, "AM-Studio", f"Не удалось удалить: {exc}")

    def _start(self) -> None:
        it = self.lw.currentItem()
        if not it:
            return
        e = it.data(Qt.ItemDataRole.UserRole)
        self.btn_dl.setEnabled(False)
        self.btn_close.setEnabled(False)
        self.btn_stop.setVisible(True)
        self.pb.setVisible(True)
        self.pb.setValue(0)
        self.worker = ModelDownloadWorker(e, self.models_dir, self.comp_dir)
        self.worker.progress_changed.connect(lambda p, t: (self.pb.setValue(p), self.lbl.setText(t)))
        self.worker.finished_ok.connect(self._done)
        self.worker.failed.connect(self._err)
        self.worker.start()

    def _done(self, fn: str) -> None:
        self.installed_main_file = fn
        self.btn_stop.setVisible(False)
        self.btn_close.setEnabled(True)
        self.btn_dl.setEnabled(True)
        self.lbl.setText(tr("mm_done"))
        self._fill()
        QtWidgets.QMessageBox.information(self, "AM-Studio", f"Модель {fn} успешно установлена!")

    def _err(self, msg: str) -> None:
        self.pb.setVisible(False)
        self.btn_stop.setVisible(False)
        self.btn_close.setEnabled(True)
        self.btn_dl.setEnabled(True)
        self.lbl.setText(msg)
        QtWidgets.QMessageBox.warning(self, "AM-Studio", msg)
