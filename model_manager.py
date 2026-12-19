from i18n import tr, get_lang
import os
import time
import urllib.request
import ssl
try:
    import certifi
    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL_CTX = ssl.create_default_context()

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

HF = "https://huggingface." + "co"

MODEL_CATALOG = [
    {
        "title_ru": "FLUX.2 Klein 4B (Q4_K_M · 6–8 ГБ VRAM · Текст и Фото)",
        "title_en": "FLUX.2 Klein 4B (Q4_K_M · 6–8 GB VRAM · Text & Photo)",
        "desc_ru": "Универсальная быстрая модель (4 шага, CFG 1.0): создание по тексту + редактирование фото. Для видеокарт 6–8 ГБ.",
        "desc_en": "Fast all-round model (4 steps, CFG 1.0): text-to-image + photo editing. For 6–8 GB GPUs.",
        "size_ru": "~5.1 ГБ", "size_en": "~5.1 GB",
        "main_file": "flux-2-klein-4b-Q4_K_M.gguf",
        "files": [
            ("models", "flux-2-klein-4b-Q4_K_M.gguf", f"{HF}/unsloth/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_K_M.gguf"),
            ("components", "Qwen3-4B-Q4_K_M.gguf", f"{HF}/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "FLUX.2 Klein 9B (Q4_K_M · 12–16 ГБ VRAM · Текст и Фото)",
        "title_en": "FLUX.2 Klein 9B (Q4_K_M · 12–16 GB VRAM · Text & Photo)",
        "desc_ru": "Студийный фотореализм за 4 шага (CFG 1.0): создание по тексту + редактирование фото. Для видеокарт от 12 ГБ.",
        "desc_en": "Studio photorealism in 4 steps (CFG 1.0): text-to-image + photo editing. For 12+ GB GPUs.",
        "size_ru": "~10.5 ГБ", "size_en": "~10.5 GB",
        "main_file": "flux-2-klein-9b-Q4_K_M.gguf",
        "files": [
            ("models", "flux-2-klein-9b-Q4_K_M.gguf", f"{HF}/unsloth/FLUX.2-klein-9b-GGUF/resolve/main/flux-2-klein-9b-Q4_K_M.gguf"),
            ("components", "Qwen3-8B-Q4_K_M.gguf", f"{HF}/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "Fibo 2.0 Edit Turbo (Q4_K_M · 8–12 ГБ VRAM · Реставрация и Текст)",
        "title_en": "Fibo 2.0 Edit Turbo (Q4_K_M · 8–12 GB VRAM · Restoration & Text)",
        "desc_ru": "Лучшая для реставрации, раскрашивания и правки фото + генерация по тексту (4–6 шагов, CFG 1.0). Для карт 8–12 ГБ.",
        "desc_en": "Best for photo restoration, colorization & editing + text-to-image (4–6 steps, CFG 1.0). For 8–12 GB GPUs.",
        "size_ru": "~8.4 ГБ", "size_en": "~8.4 GB",
        "main_file": "fibo2_edit_turbo-Q4_K_M.gguf",
        "files": [
            ("models", "fibo2_edit_turbo-Q4_K_M.gguf", f"{HF}/Abiray/Fibo-2.0-edit-turbo-GGUF/resolve/main/fibo2_edit_turbo-Q4_K_M.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-4B-Instruct-F16.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-F16.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "Fibo 2.0 Edit Turbo (Q8_0 · 16–24 ГБ VRAM · Реставрация и Текст)",
        "title_en": "Fibo 2.0 Edit Turbo (Q8_0 · 16–24 GB VRAM · Restoration & Text)",
        "desc_ru": "Максимальное качество реставрации, правки фото и генерации (4–6 шагов, CFG 1.0). Для мощных карт 16–24 ГБ.",
        "desc_en": "Maximum quality for photo restoration, editing & generation (4–6 steps, CFG 1.0). For 16–24 GB GPUs.",
        "size_ru": "~12.2 ГБ", "size_en": "~12.2 GB",
        "main_file": "fibo2_edit_turbo-Q8_0.gguf",
        "files": [
            ("models", "fibo2_edit_turbo-Q8_0.gguf", f"{HF}/Abiray/Fibo-2.0-edit-turbo-GGUF/resolve/main/fibo2_edit_turbo-Q8_0.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-4B-Instruct-F16.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-4B-Instruct-F16.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "Ideogram 4.6 Dev (Q4_K_M · 12–16 ГБ VRAM · Текст и Фото)",
        "title_en": "Ideogram 4.6 Dev (Q4_K_M · 12–16 GB VRAM · Text & Photo)",
        "desc_ru": "Флагманская модель с точным текстом и редактированием фото (12 шагов, CFG 1.0). Для карт от 12 ГБ VRAM.",
        "desc_en": "Flagship model with accurate typography & photo editing (12 steps, CFG 1.0). For 12+ GB VRAM GPUs.",
        "size_ru": "~11.5 ГБ", "size_en": "~11.5 GB",
        "main_file": "ideogram_4.6-Q4_K_M.gguf",
        "files": [
            ("models", "ideogram_4.6-Q4_K_M.gguf", f"{HF}/leejet/Ideogram-4.6-dev-GGUF/resolve/main/ideogram_4.6-Q4_K_M.gguf"),
            ("components", "Qwen3VL-8B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-8B-Instruct-GGUF/resolve/main/Qwen3VL-8B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf", f"{HF}/Qwen/Qwen3-VL-8B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "MiniMax-H3-Image (Q4_K_M · 16–24 ГБ VRAM · Текст и Фото)",
        "title_en": "MiniMax-H3-Image (Q4_K_M · 16–24 GB VRAM · Text & Photo)",
        "desc_ru": "Мощная 20B/33B модель для генерации и редактирования по референсам до 16 МП (6 шагов, CFG 1.0). Требует ~33 ГБ на диске.",
        "desc_en": "Heavy 20B/33B model for generation & multi-reference editing up to 16 MP (6 steps, CFG 1.0). Requires ~33 GB disk space.",
        "size_ru": "~33.7 ГБ", "size_en": "~33.7 GB",
        "main_file": "minimax_h3_image_pruned-Q4_K_M.gguf",
        "files": [
            ("models", "minimax_h3_image_pruned-Q4_K_M.gguf", f"{HF}/aevionlabs/MiniMax-H3-Image-GGUF/resolve/main/minimax_h3_image_pruned-Q4_K_M.gguf"),
            ("components", "qwen3vl_32b_minimax_h3-Q4_K_M.gguf", f"{HF}/unsloth/MiniMax-H3-GGUF/resolve/main/qwen3vl_32b_minimax_h3-Q4_K_M.gguf"),
            ("components", "minimax_h3_image_vae_fp16.safetensors", f"{HF}/Comfy-Org/MiniMax-H3-Image/resolve/main/vae/minimax_h3_image_vae_fp16.safetensors"),
        ],
    },
    {
        "title_ru": "Krea 2 Turbo (Q4_K_M · 10–12 ГБ VRAM · Текст)",
        "title_en": "Krea 2 Turbo (Q4_K_M · 10–12 GB VRAM · Text)",
        "desc_ru": "Второе поколение Krea для естественного фотореализма и живого освещения без «пластиковой» кожи (4–6 шагов, CFG 1.0).",
        "desc_en": "2nd-gen Krea model for natural photorealism and realistic lighting without plastic skin (4–6 steps, CFG 1.0).",
        "size_ru": "~10.3 ГБ", "size_en": "~10.3 GB",
        "main_file": "krea2_turbo-Q4_K_M.gguf",
        "files": [
            ("models", "krea2_turbo-Q4_K_M.gguf", f"{HF}/vantagewithai/Krea-2-Turbo-GGUF/resolve/main/krea2_turbo-Q4_K_M.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "qwen_image_vae.safetensors", f"{HF}/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors"),
        ],
    },
    {
        "title_ru": "Iris-3B Turbo (Q6_K · 6–8 ГБ VRAM · Быстрый Текст)",
        "title_en": "Iris-3B Turbo (Q6_K · 6–8 GB VRAM · Fast Text)",
        "desc_ru": "Лёгкая и быстрая пиксельная модель без VAE (4–6 шагов, CFG 1.0). Подходит для видеокарт 6–8 ГБ VRAM.",
        "desc_en": "Lightweight, fast pixel-space model without VAE (4–6 steps, CFG 1.0). Great for 6–8 GB VRAM GPUs.",
        "size_ru": "~5.9 ГБ", "size_en": "~5.9 GB",
        "main_file": "iris-3b-turbo-Q6_K.gguf",
        "files": [
            ("models", "iris-3b-turbo-Q6_K.gguf", f"{HF}/python-processing-unit/Iris-3B-Turbo-GGUF/resolve/main/iris-3b-turbo-Q6_K.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
        ],
    },
    {
        "title_ru": "FLUX.3 Image Klein 5.6B (Q4_K · 8 ГБ VRAM · Текст и Фото)",
        "title_en": "FLUX.3 Image Klein 5.6B (Q4_K · 8 GB VRAM · Text & Photo)",
        "desc_ru": "Новейшая модель BFL (16 шагов, CFG 1.0): генерация по тексту и редактирование по нескольким фото. Для карт от 8 ГБ.",
        "desc_en": "Latest BFL model (16 steps, CFG 1.0): text-to-image & multi-reference photo editing. For 8+ GB GPUs.",
        "size_ru": "~6.7 ГБ", "size_en": "~6.7 GB",
        "main_file": "flux3-image-klein-Q4_K.gguf",
        "files": [
            ("models", "flux3-image-klein-Q4_K.gguf", f"{HF}/leejet/flux-3-image-klein-GGUF/resolve/main/flux3-image-klein-Q4_K.gguf"),
            ("components", "Qwen3VL-4B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/main/Qwen3VL-4B-Instruct-Q4_K_M.gguf"),
            ("components", "flux2-vae.safetensors", f"{HF}/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors"),
        ],
    },
    {
        "title_ru": "Qwen-Image 2.1 7B (Q4_K · 10–12 ГБ VRAM · Текст и Фото)",
        "title_en": "Qwen-Image 2.1 7B (Q4_K · 10–12 GB VRAM · Text & Photo)",
        "desc_ru": "Новое поколение модели от Alibaba (20 шагов, CFG 1.0–2.5): генерация и редактирование фото. Для карт 10–12 ГБ.",
        "desc_en": "Next-gen Alibaba model (20 steps, CFG 1.0–2.5): image generation & editing. For 10–12 GB GPUs.",
        "size_ru": "~10.8 ГБ", "size_en": "~10.8 GB",
        "main_file": "qwen_image_2.1-Q4_K.gguf",
        "files": [
            ("models", "qwen_image_2.1-Q4_K.gguf", f"{HF}/leejet/Qwen-Image-2.1-GGUF/resolve/main/qwen_image_2.1-Q4_K.gguf"),
            ("components", "Qwen3VL-8B-Instruct-Q4_K_M.gguf", f"{HF}/Qwen/Qwen3-VL-8B-Instruct-GGUF/resolve/main/Qwen3VL-8B-Instruct-Q4_K_M.gguf"),
            ("components", "mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf", f"{HF}/Qwen/Qwen3-VL-8B-Instruct-GGUF/resolve/main/mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf"),
            ("components", "qwen_image_2.1_vae_bf16.safetensors", f"{HF}/Comfy-Org/Qwen-Image-2.1/resolve/main/vae/qwen_image_2.1_vae_bf16.safetensors"),
        ],
    },
    {
        "title_ru": "Z-Image-Turbo 6B (Q4_K · 4–6 ГБ VRAM · Только текст)",
        "title_en": "Z-Image-Turbo 6B (Q4_K · 4–6 GB VRAM · Text-to-Image)",
        "desc_ru": "Сверхбыстрая фотореалистичная модель для слабых видеокарт (8 шагов, CFG 1.0). Работает даже на 4 ГБ VRAM.",
        "desc_en": "Ultra-fast photorealistic model for low-VRAM GPUs (8 steps, CFG 1.0). Runs even on 4 GB VRAM.",
        "size_ru": "~6.6 ГБ", "size_en": "~6.6 GB",
        "main_file": "z_image_turbo-Q4_K.gguf",
        "files": [
            ("models", "z_image_turbo-Q4_K.gguf", f"{HF}/leejet/Z-Image-Turbo-GGUF/resolve/main/z_image_turbo-Q4_K.gguf"),
            ("components", "Qwen3-4B-Q4_K_M.gguf", f"{HF}/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf"),
            ("components", "ae.safetensors", f"{HF}/ffxvs/vae-flux/resolve/main/ae.safetensors"),
        ],
    },
    {
        "title_ru": "SDXL-Turbo 1.0 (fp16 · 6–8 ГБ VRAM · Только текст / img2img)",
        "title_en": "SDXL-Turbo 1.0 (fp16 · 6–8 GB VRAM · Text / img2img)",
        "desc_ru": "Сверхбыстрая генерация за 4 шага (CFG 1.0–1.5) с поддержкой негативного промпта. Для карт от 6 ГБ.",
        "desc_en": "Ultra-fast 4-step generation (CFG 1.0–1.5) with negative prompt support. For 6+ GB GPUs.",
        "size_ru": "~6.5 ГБ", "size_en": "~6.5 GB",
        "main_file": "sd_xl_turbo_1.0_fp16.safetensors",
        "files": [
            ("models", "sd_xl_turbo_1.0_fp16.safetensors", f"{HF}/stabilityai/sdxl-turbo/resolve/main/sd_xl_turbo_1.0_fp16.safetensors"),
        ],
    },
    {
        "title_ru": "FLUX.1-schnell (Q4_K_S · 12+ ГБ VRAM · Только текст)",
        "title_en": "FLUX.1-schnell (Q4_K_S · 12+ GB VRAM · Text-to-Image)",
        "desc_ru": "Классическая генерация по тексту с высокой детализацией (4 шага, CFG 1.0). Для карт от 12 ГБ VRAM.",
        "desc_en": "Classic high-detail text-to-image generation (4 steps, CFG 1.0). For 12+ GB VRAM GPUs.",
        "size_ru": "~11.5 ГБ", "size_en": "~11.5 GB",
        "main_file": "flux1-schnell-Q4_K_S.gguf",
        "files": [
            ("models", "flux1-schnell-Q4_K_S.gguf", f"{HF}/city96/FLUX.1-schnell-gguf/resolve/main/flux1-schnell-Q4_K_S.gguf"),
            ("components", "clip_l.safetensors", f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors"),
            ("components", "t5xxl_fp8_e4m3fn.safetensors", f"{HF}/comfyanonymous/flux_text_encoders/resolve/main/t5xxl_fp8_e4m3fn.safetensors"),
            ("components", "ae.safetensors", f"{HF}/ffxvs/vae-flux/resolve/main/ae.safetensors"),
        ],
    },
    {
        "title_ru": "Upscaler: Sber Real-ESRGAN x4 (ai-forever · ~64 МБ)",
        "title_en": "Upscaler: Sber Real-ESRGAN x4 (ai-forever · ~64 MB)",
        "desc_ru": "Апскейлер 4x от Sber (ai-forever) для фото и реставрации. Работает без Python/PyTorch (нажмите «2x» или «4x» под фото).",
        "desc_en": "4x upscaler by Sber (ai-forever) for photos & restoration. Runs natively without PyTorch (click 2x/4x below image).",
        "size_ru": "~64 МБ", "size_en": "~64 MB",
        "main_file": "Sber-RealESRGAN_x4.pth",
        "files": [
            ("components", "Sber-RealESRGAN_x4.pth", f"{HF}/ai-forever/Real-ESRGAN/resolve/main/RealESRGAN_x4.pth"),
        ],
    },
    {
        "title_ru": "Upscaler: Real-ESRGAN x4+ (Фото / Универсальный · ~64 МБ)",
        "title_en": "Upscaler: Real-ESRGAN x4+ (Photo / Universal · ~64 MB)",
        "desc_ru": "Классический фотореалистичный апскейлер 4x для портретов и любых изображений. Работает нативно на Vulkan / Metal.",
        "desc_en": "Classic photorealistic 4x upscaler for portraits and general images. Runs natively on Vulkan / Metal.",
        "size_ru": "~64 МБ", "size_en": "~64 MB",
        "main_file": "RealESRGAN_x4plus.pth",
        "files": [
            ("components", "RealESRGAN_x4plus.pth", f"{HF}/lllyasviel/Annotators/resolve/main/RealESRGAN_x4plus.pth"),
        ],
    },
    {
        "title_ru": "Upscaler: 4x-UltraSharp (Чёткие детали · ~67 МБ)",
        "title_en": "Upscaler: 4x-UltraSharp (Crisp Details · ~67 MB)",
        "desc_ru": "Апскейлер 4x с повышенной резкостью мелких текстур кожи, волос и реставрированных фото.",
        "desc_en": "4x upscaler with enhanced sharpness for skin textures, hair and restored photos.",
        "size_ru": "~67 МБ", "size_en": "~67 MB",
        "main_file": "4x-UltraSharp.pth",
        "files": [
            ("components", "4x-UltraSharp.pth", f"{HF}/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.pth"),
        ],
    },
]

def _entry_field(entry: dict, key: str) -> str:
    lang = "ru" if get_lang() == "ru" else "en"
    return entry.get(f"{key}_{lang}") or entry.get(f"{key}_en") or entry.get(key, "")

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
    btn_no = QtWidgets.QPushButton(tr("no"))
    btn_yes = QtWidgets.QPushButton(tr("yes"))
    btn_yes.setObjectName("primaryBtn")
    for b in (btn_no, btn_yes):
        b.setMinimumSize(88, 32)
    btn_no.clicked.connect(dlg.reject)
    btn_yes.clicked.connect(dlg.accept)
    row.addWidget(btn_no)
    row.addWidget(btn_yes)
    lay.addLayout(row)
    return dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted

def _resolve_asset_path(models_dir: str, comp_dir: str, folder: str, fname: str) -> tuple[str, str]:
    low = fname.lower()
    if folder == "models":
        target_dir = os.path.join(models_dir, "unet")
        legacy_paths = [os.path.join(models_dir, fname)]
    elif any(k in low for k in ("esrgan", "ultrasharp", "upscale")):
        target_dir = os.path.join(models_dir, "upscale_models")
        legacy_paths = [os.path.join(comp_dir, fname)]
    elif "vae" in low or low == "ae.safetensors":
        target_dir = os.path.join(models_dir, "vae")
        legacy_paths = [os.path.join(comp_dir, fname)]
    else:
        target_dir = os.path.join(models_dir, "text_encoders")
        legacy_paths = [os.path.join(comp_dir, fname)]
    for lp in legacy_paths:
        if os.path.isfile(lp) and os.path.getsize(lp) > 1024 * 1024:
            return lp, os.path.dirname(lp)
    return os.path.join(target_dir, fname), target_dir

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
        mb_u = "МБ" if get_lang() == "ru" else "MB"
        spd_u = "МБ/с" if get_lang() == "ru" else "MB/s"
        for idx, (folder, fname, url) in enumerate(files, start=1):
            if self._cancelled:
                self.failed.emit(tr("mm_dl_cancelled"))
                return
            dest, dst_dir = _resolve_asset_path(self.models_dir, self.comp_dir, folder, fname)
            os.makedirs(dst_dir, exist_ok=True)
            if os.path.isfile(dest) and os.path.getsize(dest) >= 1024 * 1024:
                continue
            part = dest + ".part"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "AM-Studio/1.1.12"})
                with urllib.request.urlopen(req, timeout=30, context=_SSL_CTX) as resp:
                    tot = int(resp.headers.get("Content-Length") or 0)
                    done, t0 = 0, time.time()
                    with open(part, "wb") as f:
                        while not self._cancelled:
                            chunk = resp.read(524288)
                            if not chunk:
                                break
                            f.write(chunk)
                            done += len(chunk)
                            spd = (done / 1048576) / max(0.1, time.time() - t0)
                            pct = int(done * 100 / tot) if tot > 0 else 0
                            self.progress_changed.emit(pct, f"[{idx}/{len(files)}] {fname}: {done/1048576:.0f}/{tot/1048576:.0f} {mb_u} ({spd:.1f} {spd_u})")
                if self._cancelled or os.path.getsize(part) < 1048576 or (tot > 0 and done < tot):
                    if os.path.exists(part):
                        os.remove(part)
                    self.failed.emit(tr("mm_dl_cancelled") if self._cancelled else tr("mm_dl_broken"))
                    return
                os.replace(part, dest)
            except Exception as exc:
                if os.path.exists(part):
                    os.remove(part)
                self.failed.emit(tr("mm_dl_err").format(fn=fname, err=exc))
                return
        self.finished_ok.emit(self.entry["main_file"])

class ModelVerifyWorker(QtCore.QThread):
    progress_changed = QtCore.pyqtSignal(int, str)
    finished_report = QtCore.pyqtSignal(bool, str)

    def __init__(self, entry: dict, models_dir: str, comp_dir: str):
        super().__init__()
        self.entry = entry
        self.models_dir = models_dir
        self.comp_dir = comp_dir
        self._stop = False

    def cancel(self) -> None:
        self._stop = True

    def _fetch_remote_sha256(self, url: str) -> tuple[str | None, int]:
        import json
        try:
            marker = "/resolve/main/"
            if marker in url and "huggingface." in url:
                left, rel_path = url.split(marker, 1)
                parts = left.rstrip("/").split("/")
                repo_id = "/".join(parts[-2:])
                api_url = f"{HF}/api/models/{repo_id}?blobs=true"
                req = urllib.request.Request(api_url, headers={"User-Agent": "AM-Studio"})
                with urllib.request.urlopen(req, timeout=15, context=_SSL_CTX) as r:
                    info = json.loads(r.read().decode("utf-8"))
                for sib in info.get("siblings", []):
                    if sib.get("rfilename") == rel_path:
                        lfs = sib.get("lfs") or {}
                        sha = (lfs.get("sha256") or "").strip().lower()
                        sz = int(lfs.get("size") or sib.get("size") or 0)
                        if len(sha) == 64 and all(c in "0123456789abcdef" for c in sha):
                            return sha, sz
                        return None, sz
        except Exception:
            pass
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "AM-Studio"})
            with urllib.request.urlopen(req, timeout=15, context=_SSL_CTX) as r:
                sz = int(r.headers.get("Content-Length") or 0)
                return None, sz
        except Exception:
            return None, 0

    def run(self) -> None:
        import hashlib
        is_ru = get_lang() == "ru"
        files = self.entry.get("files", [])
        lines = []
        all_ok = True
        file_infos = []
        total_bytes = 0
        for fld, fn, url in files:
            fp = _resolve_asset_path(self.models_dir, self.comp_dir, fld, fn)[0]
            sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
            total_bytes += sz
            file_infos.append((fn, url, fp, sz))

        done_bytes = 0
        for fn, url, fp, local_sz in file_infos:
            if self._stop:
                self.finished_report.emit(False, "Проверка остановлена." if is_ru else "Verification cancelled.")
                return
            if not os.path.isfile(fp) or local_sz == 0:
                all_ok = False
                lines.append(f"❌ {fn}: " + ("файл не найден" if is_ru else "file missing"))
                continue

            self.progress_changed.emit(int(done_bytes * 100 / max(1, total_bytes)), f"SHA256: {fn}…")
            remote_sha, remote_sz = self._fetch_remote_sha256(url)

            h = hashlib.sha256()
            try:
                with open(fp, "rb") as f:
                    while True:
                        if self._stop:
                            self.finished_report.emit(False, "Проверка остановлена." if is_ru else "Verification cancelled.")
                            return
                        chunk = f.read(4 * 1024 * 1024)
                        if not chunk:
                            break
                        h.update(chunk)
                        done_bytes += len(chunk)
                        pct = min(99, int(done_bytes * 100 / max(1, total_bytes)))
                        self.progress_changed.emit(pct, f"SHA256: {fn} ({pct}%)")
            except OSError as exc:
                all_ok = False
                lines.append(f"❌ {fn}: {exc}")
                continue

            local_sha = h.hexdigest().lower()
            if remote_sha:
                if local_sha == remote_sha:
                    lines.append(f"✅ {fn}" + chr(10) + f"    SHA256: {local_sha[:16]}…{local_sha[-8:]} (OK)")
                else:
                    all_ok = False
                    lines.append(
                        f"❌ {fn}: " + ("ХЕШ НЕ СОВПАДАЕТ (файл повреждён)!" if is_ru else "SHA256 MISMATCH (corrupted)!") +
                        chr(10) + f"    Local:  {local_sha[:16]}…" + chr(10) + f"    Server: {remote_sha[:16]}…"
                    )
            elif remote_sz > 0 and local_sz != remote_sz:
                all_ok = False
                lines.append(f"❌ {fn}: " + (f"размер {local_sz} != {remote_sz}" if is_ru else f"size {local_sz} != {remote_sz}"))
            else:
                lines.append(f"✅ {fn}" + chr(10) + f"    SHA256: {local_sha[:16]}…{local_sha[-8:]}")

        self.progress_changed.emit(100, "SHA256 OK" if all_ok else ("Найдены ошибки" if is_ru else "Errors found"))
        self.finished_report.emit(all_ok, (chr(10)*2).join(lines))


class ModelManagerDialog(QtWidgets.QDialog):
    def __init__(self, parent, models_dir: str, comp_dir: str):
        super().__init__(parent)
        self.models_dir = models_dir
        self.comp_dir = comp_dir
        self.worker = None
        self.installed_main_file = None
        self.setWindowTitle(tr("mm_title"))
        self.resize(760, 460)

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
        self.btn_dl = QtWidgets.QPushButton(tr("mm_btn_dl"))
        self.btn_dl.setObjectName("primaryBtn")
        self.btn_dl.clicked.connect(self._start)
        self.btn_del = QtWidgets.QPushButton(tr("mm_btn_del"))
        self.btn_del.clicked.connect(self._delete_model)
        self.btn_stop = QtWidgets.QPushButton(tr("mm_btn_cancel"))
        self.btn_stop.setVisible(False)
        self.btn_verify = QtWidgets.QPushButton("🔍 SHA256")
        self.btn_verify.setToolTip("Проверить целостность (SHA256) файлов модели" if get_lang() == "ru" else "Verify SHA256 checksums of model files")
        self.btn_verify.clicked.connect(self._verify_model)
        self.btn_stop.clicked.connect(lambda: (self.worker.cancel() if self.worker else None, getattr(self, "v_worker", None).cancel() if getattr(self, "v_worker", None) else None))
        self.btn_close = QtWidgets.QPushButton(tr("mm_btn_close"))
        self.btn_close.clicked.connect(self.reject)
        for b in (self.btn_dl, self.btn_verify, self.btn_del, self.btn_stop, self.btn_close):
            b.setMinimumHeight(32)
            row.addWidget(b)
        v.addLayout(row)
        self._fill()

    def is_downloading(self) -> bool:
        return bool((self.worker is not None and self.worker.isRunning()) or (getattr(self, "v_worker", None) is not None and self.v_worker.isRunning()))

    def closeEvent(self, event) -> None:
        if self.is_downloading():
            QtWidgets.QMessageBox.information(self, "AM-Studio", tr("mm_busy_close"))
            event.ignore()
            return
        super().closeEvent(event)

    def _is_ok(self, e: dict) -> bool:
        for fld, fn, _ in e["files"]:
            fp = _resolve_asset_path(self.models_dir, self.comp_dir, fld, fn)[0]
            if not os.path.isfile(fp) or os.path.getsize(fp) < 1048576:
                return False
        return True

    def _fill(self) -> None:
        self.lw.setWordWrap(True)
        self.lw.setUniformItemSizes(False)
        self.lw.setSpacing(4)
        self.lw.clear()
        for e in MODEL_CATALOG:
            ok = self._is_ok(e)
            sz = _entry_field(e, "size")
            st = tr("mm_installed") if ok else f"⬇  {sz}"
            it = QtWidgets.QListWidgetItem(f"{_entry_field(e, 'title')}    {st}\n{_entry_field(e, 'desc')}")
            it.setToolTip(_entry_field(e, "desc"))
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
            sz = _entry_field(e, "size")
            self.btn_dl.setText(tr("mm_btn_installed") if ok else f"{tr('mm_btn_dl')} ({sz})")
            self.btn_dl.setEnabled(not ok and not self.is_downloading())
            main_fp = _resolve_asset_path(self.models_dir, self.comp_dir, e["files"][0][0], e["main_file"])[0]
            has_main = os.path.isfile(main_fp)
            self.btn_del.setEnabled(has_main and not self.is_downloading())
            if hasattr(self, "btn_verify"):
                self.btn_verify.setEnabled(has_main and not self.is_downloading())

    def _delete_model(self) -> None:
        it = self.lw.currentItem()
        if not it:
            return
        e = it.data(Qt.ItemDataRole.UserRole)
        main_fp = _resolve_asset_path(self.models_dir, self.comp_dir, e["files"][0][0], e["main_file"])[0]
        if not os.path.isfile(main_fp):
            return
        if ask_yes_no(self, "AM-Studio", tr("mm_del_confirm").format(fn=e["main_file"])):
            try:
                os.remove(main_fp)
                self.lbl.setText(tr("mm_del_ok").format(fn=e["main_file"]))
                self._fill()
            except OSError as exc:
                QtWidgets.QMessageBox.warning(self, "AM-Studio", tr("mm_del_err").format(err=exc))

    def _start(self) -> None:
        it = self.lw.currentItem()
        if not it or self.is_downloading():
            return
        e = it.data(Qt.ItemDataRole.UserRole)
        self.btn_dl.setEnabled(False)
        self.btn_del.setEnabled(False)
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
        self.lbl.setText(tr("mm_done"))
        self._fill()
        QtWidgets.QMessageBox.information(self, "AM-Studio", tr("mm_inst_ok").format(fn=fn))

    def _err(self, msg: str) -> None:
        self.pb.setVisible(False)
        self.btn_stop.setVisible(False)
        self.btn_close.setEnabled(True)
        self.lbl.setText(msg)
        self._upd()
        QtWidgets.QMessageBox.warning(self, "AM-Studio", msg)

    def _verify_model(self) -> None:
        it = self.lw.currentItem()
        if not it or self.is_downloading():
            return
        e = it.data(Qt.ItemDataRole.UserRole)
        self.btn_dl.setEnabled(False)
        self.btn_del.setEnabled(False)
        self.btn_verify.setEnabled(False)
        self.btn_close.setEnabled(False)
        self.btn_stop.setVisible(True)
        self.pb.setVisible(True)
        self.pb.setValue(0)
        self.v_worker = ModelVerifyWorker(e, self.models_dir, self.comp_dir)
        self.v_worker.progress_changed.connect(lambda p, t: (self.pb.setValue(p), self.lbl.setText(t)))
        self.v_worker.finished_report.connect(self._verify_done)
        self.v_worker.start()

    def _verify_done(self, ok: bool, report: str) -> None:
        is_ru = get_lang() == "ru"
        self.btn_stop.setVisible(False)
        self.btn_close.setEnabled(True)
        self._upd()
        title = ("Проверка SHA256 — Всё чисто" if is_ru else "SHA256 Check — All OK") if ok else ("Проверка SHA256 — Ошибка" if is_ru else "SHA256 Check — Failed")
        if ok:
            QtWidgets.QMessageBox.information(self, title, report)
        else:
            QtWidgets.QMessageBox.warning(self, title, report)
