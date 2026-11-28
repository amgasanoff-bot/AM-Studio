from i18n import get_lang

PRESETS = [
    {"ru": "— Выберите пресет (необязательно) —", "en": "— Choose a preset (optional) —", "steps": None, "cfg": None, "prompt": "", "neg": ""},
    {"ru": "1. Реставрация и раскрашивание ч/б фото", "en": "1. Restore & Colorize B&W Photo", "steps": 6, "cfg": 1.0, "prompt": "Restore and colorize this vintage black-and-white photograph into a realistic natural color photo. Remove all scratches, dust, creases, and film grain. Apply natural, warm human skin tones, realistic hair and eye colors, and authentic period-accurate colors for the clothing and background. Keep the exact facial features, gender, age, expressions, and composition completely unchanged.", "neg": ""},
    {"ru": "2. Улучшение резкости и очистка старого фото", "en": "2. Denoise & Sharpen Old Photo", "steps": 5, "cfg": 1.0, "prompt": "Restore and enhance this photograph, removing blur, compression artifacts, noise, and scratches while keeping natural textures, realistic lighting, and exact facial identity unchanged.", "neg": ""},
    {"ru": "3. Студийный портрет с размытием фона", "en": "3. Studio Portrait Background Blur", "steps": 6, "cfg": 1.0, "prompt": "Keep the person, face, expression, and clothing completely unchanged, and replace the background with a clean, softly blurred neutral studio backdrop with soft diffused portrait lighting.", "neg": ""},
    {"ru": "4. Мягкая портретная ретушь и свет", "en": "4. Natural Portrait Retouch & Lighting", "steps": 5, "cfg": 1.0, "prompt": "Enhance portrait lighting with soft warm natural light, gently clean up skin blemishes while preserving natural skin texture, pores, and exact facial features, eye color, hair, and clothing.", "neg": ""},
    {"ru": "5. Цветокоррекция в стиле 35мм киноплёнки", "en": "5. 35mm Cinema Film Color Grade", "steps": 5, "cfg": 1.0, "prompt": "Apply rich 35mm Kodak Portra film color grading, balanced highlights, deep natural shadows, and subtle cinematic contrast while keeping every object, face, and detail in the photo completely unchanged.", "neg": ""},
    {"ru": "6. Удаление лишних объектов с фона", "en": "6. Clean Up Background Distractions", "steps": 6, "cfg": 1.0, "prompt": "Keep the main subject in the foreground completely unchanged and cleanly remove distracting people, wires, and clutter from the background, filling it naturally to match the environment.", "neg": ""},
]

def get_preset_titles() -> list[str]:
    lang = get_lang()
    return [p["ru"] if lang == "ru" else p["en"] for p in PRESETS]
