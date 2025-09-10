import json
import os
from pathlib import Path
from typing import Any, Dict, List, Union


SettingsType = Dict[str, Union[str, bool, int, List[str]]]

DEFAULT_SETTINGS: SettingsType = {
	'save_dir': './screenshots/',
	'save_to_file': True,
	'copy_to_clipboard': True,
	'fps': 2,
	'compare_frames': True,
	'use_gpu': True,
	'languages': ['ru', 'en'],
	'shortcut': 'print screen+right ctrl'
}

_settings_types = {
	'save_dir': str,
	'save_to_file': bool,
	'copy_to_clipboard': bool,
	'fps': int,
	'compare_frames': bool,
	'use_gpu': bool,
	'languages': list,
	'shortcut': str
}


class SettingsManager:
	
	def __init__(self, settings_file_name: str):
		self._file = settings_file_name
		self._settings: SettingsType = DEFAULT_SETTINGS.copy()
		self.load_from_file()
	

	def set_default(self) -> None:
		self._settings = DEFAULT_SETTINGS.copy()

	# - - - - - - - - - - - - - - - - - - - File - - - - - - - - - - - - - - - - - - - 
	
	def load_from_file(self, settings_file_name: str = None) -> None:
		if settings_file_name:
			self._file = settings_file_name
		
		# if file not exist, set default
		if not os.path.exists(self._file):
			self.set_default()
			self.save_to_file()
		
		try:
			with open(self._file, 'r', encoding='utf-8') as f:
				settings = json.load(f)
			self._settings = SettingsManager._sum_settings(settings, self._settings)
				
		except (json.JSONDecodeError, IOError) as e:
			print(f"File opening error: {e}\nSettings load as default")
			self.set_default()
		
	def save_to_file(self, settings_file_name: str = None) -> None:
		if settings_file_name:
			self._file = settings_file_name
			
		try:
			with open(self._file, 'w', encoding='utf-8') as f:
				json.dump(self._settings, f, indent=4)
		except IOError as e:
			print(f"Save settings error: {e}")

	# - - - - - - - - - - - - Change setting (get, set, update) - - - - - - - - - - - -

	def update_settings(self, settings: SettingsType|dict) -> None:
		""" load dict to settings """
		self._settings = SettingsManager._sum_settings(settings, self._settings)
	
	def __setitem__(self, key: str, value: Any) -> None:
		if SettingsManager.is_pair_matches_setting_type(key, value):
			self._settings[key] = value
			if key == 'save_dir':
				self._settings[key] = str(Path(value).absolute())

	def __getitem__(self, key: str) -> str|bool|int|List[str]:
		if key in self._settings:
			return self._settings[key]
		return

	def __contains__(self, key: str) -> bool:
		return key in self._settings
	
	def get_all_settings(self) -> SettingsType:
		return self._settings.copy()

	# - - - - - - - - - - - - - - - - - - Validate - - - - - - - - - - - - - - - - - -

	@staticmethod
	def _sum_settings(first_priority_settings: Dict[str, Any], second_priority_settings: Dict[str, Any]) -> SettingsType|dict:
		"""
		Checks keys and values types with SettingsManager.validate_settings(),
		then adds to first_priority_settings values that are missing

		Args:
			first_priority_settings: main settings dict
			second_priority_settings: can be self._settings or DEFAULT_SETTINGS, will fill missings for the first one 
			
		Returns:
			result_settings: pairs that are ok + second priority pairs
		"""
		result_settings = SettingsManager.validate_settings(second_priority_settings)
		for key, value in SettingsManager.validate_settings(first_priority_settings).items():
			result_settings[key] = value
		return result_settings
	
	@staticmethod
	def validate_settings(settings: Dict[str, Any]) -> SettingsType|dict:
		"""
		Checks keys and values types

		Args:
			settings: dict that needs to check 
			
		Returns:
			validated_settings: pairs that are ok
		"""
		if not isinstance(settings, dict):
			return {}
			
		validated_settings: SettingsType = {}
		
		# Проходим по всем ключам и проверяем типы
		for key, value in settings.items():
			if SettingsManager.is_pair_matches_setting_type(key, value):
				validated_settings[key] = value
				if key == 'save_dir':
					validated_settings[key] = str(Path(value).absolute())
			
		return validated_settings

	@staticmethod
	def is_pair_matches_setting_type(key:str, value:Any) -> bool:
		if key not in _settings_types:
			return False
		return isinstance(value, _settings_types[key])


if __name__ == "__main__":
	settings = SettingsManager('settings.json')
	settings['use_gpu'] = False
	settings.update_settings({
		'fps': 5,
		'compare_frames': 's',
		'languages': ['ru', 'en', 'fr'],
	})
	settings.save_to_file()