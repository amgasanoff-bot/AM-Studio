import os
from PyQt6 import QtCore

def get_lang() -> str:
    s = QtCore.QSettings("AM-Studio", "AM-Studio")
    saved = str(s.value("ui_lang", ""))
    if saved in ("ru", "en"):
        return saved
    sys_lang = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    return "ru" if sys_lang.startswith("ru") else "en"

def set_lang(lang: str) -> None:
    s = QtCore.QSettings("AM-Studio", "AM-Studio")
    s.setValue("ui_lang", lang)
    s.sync()

TEXTS = {
    "ru": {
        "main_model": "ОСНОВНАЯ МОДЕЛЬ",
        "dl_models": "Скачать модели…",
        "refresh": "Обновить",
        "open_models": "Открыть папку моделей",
        "mode": "РЕЖИМ",
        "txt2img": "Создать по тексту",
        "img2img": "Редактировать фото",
        "choose_photo": "Выбрать фото…",
        "selected": "Выбрано",
        "prompt": "ПРОМПТ",
        "prompt_ph": "Опишите изображение…",
        "neg_prompt": "НЕГАТИВНЫЙ ПРОМПТ (ДЛЯ SDXL / SD)",
        "comp_btn": "▸ Компоненты (Fibo 2.0 / FLUX / SD3)",
        "comp_btn_open": "▾ Компоненты (Fibo 2.0 / FLUX / SD3)",
        "resolution": "РАЗРЕШЕНИЕ",
        "generate": "Сгенерировать",
        "cancel": "Отмена",
        "logs": "▸ Logs (sd-cli)",
        "logs_open": "▾ Logs (sd-cli)",
        "preview": "Просмотр",
        "save_as": "Сохранить как…",
        "delete": "Удалить",
        "outputs": "ЛЕНТА (OUTPUTS)",
        "yes": "Да",
        "no": "Нет",
        "mm_title": "Менеджер моделей — AM-Studio",
        "mm_intro": "Выберите модель для скачивания (энкодеры и VAE загружаются автоматически):",
        "mm_ready": "Готово к загрузке",
        "mm_installed": "●  УСТАНОВЛЕНО",
        "mm_btn_installed": "✓ Модель уже установлена",
        "mm_btn_dl": "Скачать",
        "mm_btn_del": "Удалить модель",
        "mm_btn_cancel": "Отмена",
        "mm_btn_close": "Закрыть",
        "mm_done": "Загрузка завершена!",
        "mm_dl_cancelled": "Загрузка отменена.",
        "mm_dl_broken": "Загрузка прервана или файл не найден.",
        "mm_dl_err": "Ошибка {fn}: {err}",
        "mm_del_confirm": "Удалить файл модели {fn} с диска?\n(Общие компоненты в папке components сохранятся)",
        "mm_del_ok": "Удалено: {fn}",
        "mm_del_err": "Не удалось удалить: {err}",
        "mm_inst_ok": "Модель {fn} успешно установлена!",
        "mm_busy_close": "Дождитесь завершения или отмените скачивание перед закрытием.",
        "lang_switched": "Язык интерфейса изменён. Перезапустите AM-Studio, чтобы обновить все подписи.",
    },
    "en": {
        "main_model": "BASE MODEL",
        "dl_models": "Download models…",
        "refresh": "Refresh",
        "open_models": "Open models folder",
        "mode": "MODE",
        "txt2img": "Text to Image",
        "img2img": "Edit Photo",
        "choose_photo": "Choose photo…",
        "selected": "Selected",
        "prompt": "PROMPT",
        "prompt_ph": "Describe the image…",
        "neg_prompt": "NEGATIVE PROMPT (FOR SDXL / SD)",
        "comp_btn": "▸ Components (Fibo 2.0 / FLUX / SD3)",
        "comp_btn_open": "▾ Components (Fibo 2.0 / FLUX / SD3)",
        "resolution": "RESOLUTION",
        "generate": "Generate",
        "cancel": "Cancel",
        "logs": "▸ sd-cli Logs",
        "logs_open": "▾ sd-cli Logs",
        "preview": "Preview",
        "save_as": "Save As…",
        "delete": "Delete",
        "outputs": "GALLERY (OUTPUTS)",
        "yes": "Yes",
        "no": "No",
        "mm_title": "Model Manager — AM-Studio",
        "mm_intro": "Select a model to download (encoders and VAE are downloaded automatically):",
        "mm_ready": "Ready to download",
        "mm_installed": "●  INSTALLED",
        "mm_btn_installed": "✓ Already installed",
        "mm_btn_dl": "Download",
        "mm_btn_del": "Delete model",
        "mm_btn_cancel": "Cancel",
        "mm_btn_close": "Close",
        "mm_done": "Download complete!",
        "mm_dl_cancelled": "Download cancelled.",
        "mm_dl_broken": "Download interrupted or file not found.",
        "mm_dl_err": "Error {fn}: {err}",
        "mm_del_confirm": "Delete model file {fn} from disk?\n(Shared files in components folder will be kept)",
        "mm_del_ok": "Deleted: {fn}",
        "mm_del_err": "Failed to delete: {err}",
        "mm_inst_ok": "Model {fn} installed successfully!",
        "mm_busy_close": "Please wait or cancel the download before closing.",
        "lang_switched": "Interface language updated. Restart AM-Studio to apply all labels.",
    },
}

def tr(key: str) -> str:
    lang = get_lang()
    return TEXTS.get(lang, TEXTS["en"]).get(key, key)
