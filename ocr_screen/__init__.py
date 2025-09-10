from ocr_screen.screen_manager import ScreenManager
from ocr_screen.threading_ocr import OCRProcessor

from easyocr import config
available_langs = config.all_lang_list.copy()
available_langs.sort()