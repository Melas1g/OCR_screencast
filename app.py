import sys
import keyboard
# main logic
from ocr_screen import ScreenManager, OCRProcessor, available_langs
from settings import SettingsManager
# gui
from gui import qt_app, GUIManager


class AppManager:
	settings_file_name = 'settings.json'

	def __init__(self):
		self.settings_manager = SettingsManager(self.settings_file_name)

		self.gui_manager = GUIManager(
			settings_settings = self.settings_manager.get_all_settings(),
			settings_langs = available_langs,
			settings_save_callback = self.save_callback,
			settings_set_default_callback = self.set_default_callback,
			settings_run_callback = self.run,
			settings_stop_callback = self.stop,
			settings_close_callback = self.close_callback,

			screen_shot_callback = self.shot,
			screen_cast_callback = self.start_cast
		)

		self.init_ocr()
		self.set_hotkey()

	# - - - - - - - - - - - - - - - - - settings - - - - - - - - - - - - - - - - -

	def open_settings(self):
		self.gui_manager.show_settings()

	def save_callback(self):
		settings_dict = self.gui_manager.get_settings()
		self.settings_manager.update_settings(settings_dict)
		self.settings_manager.save_to_file()

		self.reload_ocr()
		self.reload_hotkey()

	def set_default_callback(self):
		self.settings_manager.set_default()
		self.settings_manager.save_to_file()
		settings = self.settings_manager.get_all_settings()
		self.gui_manager.set_settings(settings)

		self.reload_ocr()
		self.reload_hotkey()

	def run(self):
		self.init_ocr()
		self.set_hotkey()

	def stop(self):
		self.close_ocr()
		self.clear_hotkey()

	def close_callback(self):
		if not self.ocr_processor:
			self.close()

	# - - - - - - - - - - - - - - - - - keyboard - - - - - - - - - - - - - - - - -

	def set_hotkey(self):
		keyboard.add_hotkey(self.settings_manager['shortcut'], self.shortcut_callback)

	def clear_hotkey(self):
		keyboard.clear_all_hotkeys()

	def reload_hotkey(self):
		self.clear_hotkey()
		self.set_hotkey()
	
	def shortcut_callback(self):
		if self.screen_manager.is_screencast_running():
			self.stop_cast()
		else:
			self.gui_manager.show_selection_signal.emit()

	# - - - - - - - - - - - - - - - - - OCR - - - - - - - - - - - - - - - - -

	def init_ocr(self):
		self.ocr_processor = OCRProcessor(
			gpu = self.settings_manager['use_gpu'],
			langs = self.settings_manager['languages']
		)

		self.screen_manager = ScreenManager(
			ocr_processor = self.ocr_processor,
			save_folder = self.settings_manager['save_dir'],
			copy_to_clipboard = self.settings_manager['copy_to_clipboard'],
			fps = self.settings_manager['fps'],
			compare_frames = self.settings_manager['compare_frames']
		)

	def close_ocr(self):
		if self.ocr_processor:
			self.ocr_processor.close()
			self.ocr_processor = None
		if self.screen_manager:
			self.screen_manager.close()
			self.screen_manager = None

	def reload_ocr(self):
		self.close_ocr()
		self.init_ocr()

	def shot(self, crop):
		self.screen_manager.screenshot(crop)
		self.gui_manager.hide_selection()

	# - - - - - - - - - - - - - - - - - cast - - - - - - - - - - - - - - - - -

	def start_cast(self, crop):
		self.screen_manager.start_screencast(crop)
		self.gui_manager.hide_selection()
		self.gui_manager.show_overlay()
		self.gui_manager.set_overlay_rect(crop)

	def stop_cast(self):
		self.screen_manager.stop_screencast()
		self.gui_manager.hide_overlay()

	# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -

	def close(self):
		self.close_ocr()
		self.clear_hotkey()
		self.gui_manager.close()

	def __del__(self):
		self.close()


def main(show_settings_first = False):
	app = AppManager()
	if show_settings_first:
		app.open_settings()

	sys.exit(qt_app.exec())

if __name__ == '__main__':
	main()