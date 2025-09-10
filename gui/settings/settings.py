from PySide6.QtWidgets import QMainWindow, QFileDialog, QApplication
from PySide6.QtGui import QCloseEvent

import keyboard
from typing import Iterable

from gui.settings.custom_widgets.MultiComboBox import MultiComboBox
from gui.settings.settings_ui import Ui_Settings


class SettingsWindow(QMainWindow):
	def __init__(self, settings: dict, langs:list = ['ru', 'en'],
			  	save_callback=lambda: None, set_default_callback=lambda: None, run_callback=lambda: None, stop_callback=lambda: None,
				close_callback = None, can_close = True):
		super().__init__()
		self.ui = Ui_Settings()
		self.ui.setupUi(self)

		self._rebuild_ui(langs)

		self.set_settings(settings)
		self.can_close = can_close
		self._close_callback = close_callback

		# connect events
		self.ui.saveButton.clicked.connect(save_callback)
		self.ui.setDefaultButton.clicked.connect(set_default_callback)
		self.ui.runButton.clicked.connect(run_callback)
		self.ui.stopButton.clicked.connect(stop_callback)

		# local events
		self.ui.fpsSlider.valueChanged.connect(
			lambda value: self.ui.fpsValueLabel.setText(str(value))
		)
		self.ui.shortcutPickerButton.clicked.connect(self._shortcut_listener)
		self.ui.savePathPickerButton.clicked.connect(self._browse_dir)

	def _rebuild_ui(self, langs):
		# change default combo box to multiple
		# delete old one (from designer)
		self.ui.SettingsFormLayout.removeWidget(self.ui.languagesComboBox)
		self.ui.languagesComboBox.deleteLater()
		# set new
		self.ui.languagesComboBox = MultiComboBox()
		self.ui.languagesComboBox.setObjectName(u"languagesComboBox")
		self.ui.SettingsFormLayout.setWidget(7, self.ui.SettingsFormLayout.ItemRole.FieldRole, self.ui.languagesComboBox)
		self.ui.languagesComboBox.addItems(langs)


	def closeEvent(self, event: QCloseEvent):
		if self.can_close:
			event.accept()
		else:
			if self._close_callback:
				self._close_callback()
			event.ignore()


	def _shortcut_listener(self):
		self.ui.shortcutValueLabel.setText('Listening...')

		self.pressed_keys = set()
		self.released_keys = set()

		def on_key_event(event):
			if event.event_type == keyboard.KEY_DOWN:
				self.pressed_keys.add(event.name)

			elif event.event_type == keyboard.KEY_UP:
				self.released_keys.add(event.name)

				if self.pressed_keys == self.released_keys:
					keyboard.unhook_all()
					self.ui.shortcutValueLabel.setText(shortcut_list_to_str(self.released_keys))
					self.pressed_keys = set()
					self.released_keys = set()
				
		keyboard.hook(on_key_event)


	def _browse_dir(self):
		currient = self.ui.savePathLineEdit.text()
		if not currient:
			currient = './'
		dir = QFileDialog.getExistingDirectory(self, "Select Directory", currient)
		if dir:
			self.ui.savePathLineEdit.setText(dir)


	def set_settings(self, settings):
		self.ui.savePathLineEdit.setText(settings['save_dir'])
		self.ui.saveToFileCheckBox.setChecked(settings['save_to_file'])
		self.ui.copyCheckBox.setChecked(settings['copy_to_clipboard'])
		self.ui.fpsSlider.setValue(settings['fps'])
		self.ui.fpsValueLabel.setText(str(settings['fps']))
		self.ui.skipFramesCheckBox.setChecked(settings['compare_frames'])
		self.ui.useGpuCheckBox.setChecked(settings['use_gpu'])
		self.ui.languagesComboBox.setCurrentData(settings['languages'])
		self.ui.shortcutValueLabel.setText(settings['shortcut'])
		

	def get_settings(self):
		return {
			'save_dir': self.ui.savePathLineEdit.text(),
			'save_to_file': self.ui.saveToFileCheckBox.isChecked(),
			'copy_to_clipboard': self.ui.copyCheckBox.isChecked(),
			'fps': self.ui.fpsSlider.value(),
			'compare_frames': self.ui.skipFramesCheckBox.isChecked(),
			'use_gpu': self.ui.useGpuCheckBox.isChecked(),
			'languages': self.ui.languagesComboBox.currentData(),
			'shortcut': self.ui.shortcutValueLabel.text()
		}
	

def shortcut_list_to_str(shortcut: Iterable):
	return '+'.join(shortcut)


if __name__ == "__main__":
	import sys

	app = QApplication(sys.argv)
	window = SettingsWindow({})
	window.show()
	sys.exit(app.exec())