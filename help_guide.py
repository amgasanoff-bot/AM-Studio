from PyQt6 import QtWidgets
from i18n import get_lang


def build_help_tab(app_version: str, outputs_dir: str) -> QtWidgets.QWidget:
    is_ru = get_lang() == "ru"
    tab_help = QtWidgets.QWidget()
    h_lay = QtWidgets.QVBoxLayout(tab_help)
    guide = (
        f"""AM-Studio {app_version} — Краткое руководство

Нативная студия для локальной генерации, реставрации и увеличения фото поверх stable-diffusion.cpp (Vulkan / Metal / CPU).

1. БЫСТРЫЙ СТАРТ И ГДЕ ЛЕЖАТ РЕЗУЛЬТАТЫ
• Установка моделей: перейдите на вкладку «⬇ Модели». Для карт 6–8 ГБ — FLUX.2 Klein 4B или Z-Image-Turbo 6B; для реставрации и редактирования фото — Fibo 2.0 Edit Turbo.
• Где искать готовые фото: все результаты генерации и апскейла сразу появляются в правой колонке «ЛЕНТА (OUTPUTS)» и автоматически сохраняются в папку {outputs_dir}. Кнопка 💾 под фото сохраняет копию в любую выбранную папку.

2. КАК УВЕЛИЧИТЬ ФОТО (2x / 4x) БЕЗ ПЕРЕРИСОВКИ
• Простое увеличение: переключите режим слева на «Редактировать фото» → нажмите «📁 Выбрать» (или перетащите снимок в окно) → сразу нажмите «2x» или «4x» на нижней панели под картинкой. Выбирать модель генерации и вводить промпт для этого не нужно (достаточно скачать один из апскейлеров Real-ESRGAN / 4x-UltraSharp во вкладке «⬇ Модели»).

3. РЕДАКТИРОВАНИЕ И ПАКЕТНАЯ ОБРАБОТКА ПАПКИ
• Одиночное фото: выберите режим «Редактировать фото», загрузите снимок и выберите подходящий сценарий в списке «Пресеты» (реставрация, колоризация, удаление объекта, расширение полей Uncrop).
• Несколько референс-фото: после загрузки основного снимка можно добавить «+ Фото 2» и «+ Фото 3» для переноса человека на другой фон или объединения кадров.
• Крупные сканы (> 1600 px): отметьте «🧩 HD по фрагментам», чтобы обработать снимок в полном исходном разрешении по частям.
• Пакетный режим: в режиме «Редактировать фото» нажмите кнопку «📂 Папка…» рядом с выбором фото, укажите папку и нажмите «Сгенерировать» (пакетная реставрация по пресету) либо сразу «2x» / «4x» (пакетное увеличение всей папки).
• Сравнение и ручная правка: используйте «◫ До / После» (шторка), «◈ Изменения» (подсветка правок) и «🖌 Кисть» (мягкий возврат деталей с исходного фото).

4. НА ЧТО ВЛИЯЮТ ПАРАМЕТРЫ
• Steps (Шаги): число шагов прорисовки. Для Turbo, FLUX.2 и Fibo оптимально 4–6 шагов (больше не улучшит картинку, но замедлит генерацию). Для обычных моделей — 15–25.
• CFG: сила следования текстовому промпту. Для Turbo / FLUX.2 / Fibo / Ideogram держите строго 1.0 (высокие значения дают пережжённые цвета).
• Strength (Сила изменений, для классических моделей): от 0.1 до 1.0. При 0.3–0.5 бережно сохраняются черты лица оригинала; при 0.7–0.85 кадр перерисовывается сильнее.
• Seed (Зерно) и 📌: случайное число композиции. Нажмите 📌, чтобы зафиксировать удачный кадр и доработать промпт без смены ракурса.
• Горячие клавиши: Ctrl+Enter — запустить генерацию, Ctrl+S — сохранить фото как…, Ctrl+C — копировать в буфер обмена.

5. НАСТРОЙКА КОМПОНЕНТОВ (ДЛЯ СТОРОННИХ МОДЕЛЕЙ)
• VAE: декодер изображения (переводит латентное пространство нейросети в готовую картинку).
• CLIP-L и T5-XXL / LLM: текстовые энкодеры, отвечающие за понимание вашего промпта.
• Vision Projector (mmproj): визуальный модуль для моделей редактирования фото (Fibo 2.0 Edit, Ideogram 4.6, Qwen-Image).
• Связка для FLUX.1 (в т.ч. Krea): VAE = ae.safetensors · CLIP-L = clip_l · LLM = t5xxl · Vision = Не выбрано.
• Связка для FLUX.2 Klein: VAE = flux2-vae · LLM = Qwen3-4B / 8B · остальные = Не выбрано.
• Связка для Fibo 2.0 Edit: VAE = flux2-vae · LLM = Qwen3VL-4B · Vision = mmproj-Qwen3VL-4B."""
    ) if is_ru else (
        f"""AM-Studio {app_version} — Quick Guide

Native studio for local image generation, photo restoration and upscaling powered by stable-diffusion.cpp (Vulkan / Metal / CPU).

1. QUICK START & WHERE OUTPUTS ARE SAVED
• Installing models: open the «⬇ Models» tab. Use FLUX.2 Klein 4B or Z-Image-Turbo 6B for 6–8 GB VRAM; Fibo 2.0 Edit Turbo for photo restoration & editing.
• Where to find results: all generated and upscaled images appear immediately in the right-hand «GALLERY (OUTPUTS)» panel and are saved automatically to {outputs_dir}. Click 💾 below the preview to save a copy anywhere.

2. HOW TO UPSCALE PHOTOS (2x / 4x) WITHOUT AI REDRAWING
• Simple upscaling: switch mode on the left to «Edit Photo» → click «📁 Choose» (or drag & drop an image) → click «2x» or «4x» on the bottom toolbar below the preview. No generation model or prompt is required (just download any Real-ESRGAN / 4x-UltraSharp upscaler in «⬇ Models»).

3. PHOTO EDITING & BATCH FOLDER PROCESSING
• Single photo: select «Edit Photo», load an image, and pick a scenario from «Presets» (restoration, colorization, object removal, Uncrop zoom-out).
• Multi-reference images: once a main photo is loaded, attach «+ Ref 2» and «+ Ref 3» to combine a subject with a new background or merge references.
• Large scans (> 1600 px): check «🧩 HD Tiled Restore» to process the image at full native resolution in overlapping tiles.
• Batch mode: in «Edit Photo» mode, click «📂 Batch…» next to the photo selector, choose a folder, and click «Generate» (batch preset restoration) or «2x» / «4x» (batch upscale the whole folder).
• Comparison & retouching: use «◫ Before / After» (split slider), «◈ Changes» (diff highlight), and «🖌 Brush» (softly restore original details).

4. PARAMETER REFERENCE
• Steps: denoising iterations. Use 4–6 for Turbo, FLUX.2 & Fibo models (higher values slow down generation without extra detail), or 15–25 for standard models.
• CFG: prompt guidance scale. Keep at 1.0 for Turbo / FLUX.2 / Fibo / Ideogram (higher values cause oversaturated artifacts).
• Strength (Edit mode, classic models): 0.1–1.0. Use 0.3–0.5 to preserve original faces; 0.7–0.85 for stronger creative changes.
• Seed & 📌: random noise seed controlling composition. Click 📌 to lock a good composition while tweaking the prompt.
• Shortcuts: Ctrl+Enter — start generation, Ctrl+S — save image as…, Ctrl+C — copy to clipboard.

5. COMPONENTS GUIDE (FOR CUSTOM MODELS)
• VAE: image decoder converting latent tensors into pixels.
• CLIP-L & T5-XXL / LLM: text encoders that interpret your prompt.
• Vision Projector (mmproj): visual encoder required for image-editing models (Fibo 2.0 Edit, Ideogram 4.6, Qwen-Image).
• FLUX.1 (incl. Krea): VAE = ae.safetensors · CLIP-L = clip_l · LLM = t5xxl · Vision = None.
• FLUX.2 Klein: VAE = flux2-vae · LLM = Qwen3-4B / 8B · others = None.
• Fibo 2.0 Edit: VAE = flux2-vae · LLM = Qwen3VL-4B · Vision = mmproj-Qwen3VL-4B."""
    )
    tb = QtWidgets.QTextBrowser()
    tb.setOpenExternalLinks(True)
    tb.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
    tb.setStyleSheet("background: transparent; font-size: 13px; line-height: 1.45;")
    lines_out = []
    in_ul = False
    for raw_l in guide.splitlines():
        line = raw_l.strip()
        if not line:
            if in_ul:
                lines_out.append("</ul>")
                in_ul = False
            continue
        if line.startswith("AM-Studio "):
            lines_out.append(f"<div style=font-size:15px;font-weight:700;margin-top:0;margin-bottom:6px;>{line}</div>")
        elif line[0].isdigit() and ". " in line[:4]:
            if in_ul:
                lines_out.append("</ul>")
                in_ul = False
            lines_out.append(f"<div style=font-size:13.5px;font-weight:700;margin-top:14px;margin-bottom:6px;>{line}</div>")
        elif line.startswith("• "):
            if not in_ul:
                lines_out.append("<ul style=margin-top:2px;margin-bottom:8px;padding-left:20px;>")
                in_ul = True
            item = line[2:]
            if ":" in item:
                k, v = item.split(":", 1)
                item = f"<b>{k}:</b>{v}"
            lines_out.append(f"<li style=margin-bottom:6px;>{item}</li>")
        else:
            if in_ul:
                lines_out.append("</ul>")
                in_ul = False
            lines_out.append(f"<p style=margin-top:4px;margin-bottom:8px;>{line}</p>")
    if in_ul:
        lines_out.append("</ul>")
    tb.setHtml("".join(lines_out))
    h_lay.addWidget(tb, 1)
    return tab_help
