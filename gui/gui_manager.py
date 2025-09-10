from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject, QRect, Slot, Signal

from gui.settings.settings import SettingsWindow
from gui.screen.screen import ScreenWindow
from gui.screen.rect_overlay import RectOverlay

class GUIManager(QObject):
	show_selection_signal = Signal()

	def __init__(self, 
			  	settings_settings,
				settings_langs,
			  	settings_save_callback,
				settings_set_default_callback,
				settings_run_callback,
				settings_stop_callback,
				settings_close_callback,

				screen_shot_callback,
				screen_cast_callback
				):
		super().__init__()
		
		self.settings_close_callback = settings_close_callback
		self.screen_shot_callback = screen_shot_callback
		self.screen_cast_callback = screen_cast_callback


		self._settings_window = SettingsWindow(
			settings = settings_settings,
			langs = settings_langs,
			save_callback = settings_save_callback,
			set_default_callback = settings_set_default_callback,
			run_callback = settings_run_callback,
			stop_callback = settings_stop_callback,
			can_close = False,
			close_callback = self.hide_settings
		)
		
		self._crop_selection_window = ScreenWindow(
			close_callback = self.hide_selection,
			open_settings_callback = self.show_settings,
			end_selection_callback = self.end_selection
		)

		self._rect_overlay = RectOverlay()

		self.show_selection_signal.connect(self.show_selection)

	# - - - - - - - - - - - - settings - - - - - - - - - - - - 

	def show_settings(self):
		self._crop_selection_window.hide()
		self._settings_window.show()

	def hide_settings(self):
		self._settings_window.hide()
		self.settings_close_callback()

	def get_settings(self):
		return self._settings_window.get_settings()
	
	def set_settings(self, settings):
		self._settings_window.set_settings(settings)

	# - - - - - - - - - - - selection - - - - - - - - - - - - -

	def show_selection(self):
		self._crop_selection_window.show()
		self._crop_selection_window.activateWindow()

	def hide_selection(self):
		self._crop_selection_window.hide()

	def end_selection(self):
		shot = self._crop_selection_window.get_mode()
		crop = self._crop_selection_window.get_rect()
		if shot:
			self.screen_shot_callback(crop)
		else:
			self.screen_cast_callback(crop)

	# - - - - - - - - - - - - overlay - - - - - - - - - - - - -

	def show_overlay(self):
		self._rect_overlay.show()

	def hide_overlay(self):
		self._rect_overlay.hide()

	def set_overlay_rect(self, crop):
		x, y = crop[0], crop[1]
		w, h = crop[2]-crop[0], crop[3]-crop[1]
		# from global crop to qt rect
		scale = QApplication.primaryScreen().devicePixelRatio()
		x, y, w, h = [i/scale for i in (x, y, w, h)]
		rect = QRect(x, y, w, h)
		self._rect_overlay.set_rect(rect)

	# - - - - - - - - - - - - - - - - - - - - - - - - - - - - -

	def close(self):
		self._settings_window.can_close = True
		self._settings_window.close()
		self._crop_selection_window.close()
		self._rect_overlay.close()
		QApplication.quit()
	
	def __del__(self):
		self.close()