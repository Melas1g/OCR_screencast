import threading
import time
import os
from typing import List, Optional, Tuple
import numpy as np
import mss
from datetime import datetime
import pyperclip

from ocr_screen.threading_ocr import OCRProcessor

class ScreenManager:
	def __init__(self,
				 ocr_processor,
				 save_folder: Optional[str] = None,
				 copy_to_clipboard: bool = False,
				 fps: float = 1.0,
				 compare_frames: bool = True
				):
		"""
		Args:
			ocr_processor: Экземпляр OCRProcessor для обработки изображений
			save_folder: Папка для сохранения текстовых файлов (если None - не сохранять)
			copy_to_clipboard: Копировать ли результат в буфер обмена
			fps: Частота кадров для скринкаста
			compare_frames: Сравнивать ли последовательные кадры для оптимизации
		"""
		self.ocr_processor = ocr_processor
		self.save_folder = save_folder
		self.copy_to_clipboard = copy_to_clipboard
		self.compare_frames = compare_frames
		self.frame_duration = 1.0 / fps if fps > 0 else 0.1
		
		if self.save_folder:
			os.makedirs(self.save_folder, exist_ok=True)
		
		# for cast
		self._screencast_thread = None
		self._stop_screencast_event = threading.Event()
		
		# for frame comparing
		self._last_frame = None
	
	def _capture_screenshot(self, crop: Tuple[int, int, int, int]) -> np.ndarray:
		x1, y1, x2, y2 = crop
		
		with mss.mss() as sct:
			monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
			
			screenshot = sct.grab(monitor)
			np_image = np.asarray(screenshot)
			
			return np_image
	
	def _frames_are_similar(self, frame1: np.ndarray, frame2: np.ndarray, threshold: float = 0.97) -> bool:
		"""
		compare 2 frames
		
		Args:
			frame1: Первый кадр
			frame2: Второй кадр
			threshold: Порог схожести (0-1)
			
		Returns:
			bool: True если кадры схожи
		"""
		if frame1 is None or frame2 is None:
			return False
		
		if frame1.shape != frame2.shape:
			return False
		
		if len(frame1.shape) == 3:
			# convert to grayscale
			gray1 = np.dot(frame1[...,:3], [0.2989, 0.5870, 0.1140])
			gray2 = np.dot(frame2[...,:3], [0.2989, 0.5870, 0.1140])
		else:
			gray1 = frame1
			gray2 = frame2
		
		# calc correlation
		mean1 = np.mean(gray1)
		mean2 = np.mean(gray2)
		if np.std(gray1) == 0 or np.std(gray2) == 0:
			return np.array_equal(gray1, gray2)
		correlation = np.mean((gray1 - mean1) * (gray2 - mean2)) / (np.std(gray1) * np.std(gray2))
		
		# check is frames are simular
		return correlation >= threshold
	
	def _save_text(self, text: str, prefix: str = "screenshot"):
		""" save text to file {prefix}_{timestamp} """
		if not self.save_folder:
			return
			
		timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
		filename = f"{prefix}_{timestamp}.txt"
		filepath = os.path.join(self.save_folder, filename)
		
		try:
			with open(filepath, 'w', encoding='utf-8') as f:
				f.write(text)
		except Exception as e:
			print(f"Ошибка при сохранении файла: {e}")
	
	def _copy_to_clipboard(self, text: str):
		try:
			pyperclip.copy(text)
		except Exception as e:
			print(f"Ошибка при копировании в буфер: {e}")
	
	def screenshot(self, crop: Tuple[int, int, int, int]) -> str:
		""" make screenshot with crop and process OCR """
		np_image = self._capture_screenshot(crop) # shot
		text = self.ocr_processor.process_screenshot(np_image) #process
		
		# save
		if self.save_folder is not None:
			self._save_text(text, "screenshot")
		if self.copy_to_clipboard:
			self._copy_to_clipboard(text)
		
		return text
	
	def _screencast_loop(self, crop: Tuple[int, int, int, int]):
		"""
		main screencast loop.
		makes shots with fps, loads to OCR
		"""

		input_queue = self.ocr_processor.run_screencast()
		
		self._last_frame = None
		
		while not self._stop_screencast_event.is_set():
			start_time = time.time()
			
			try:
				np_image = self._capture_screenshot(crop)
				
				# skip if frame are not changed
				if self.compare_frames and self._frames_are_similar(self._last_frame, np_image):
					pass
				else:
					self._last_frame = np_image.copy() if self.compare_frames else None
					
					# process shot
					input_queue.put(np_image)
					
			except Exception as e:
				print(f"Ошибка захвата скриншота: {e}")
			
			# wait to match fps
			end_time = time.time()
			processing_duration = end_time - start_time
			sleep_duration = self.frame_duration - processing_duration
			
			if sleep_duration > 0:
				# check if stopped
				if self._stop_screencast_event.wait(sleep_duration):
					break
	
	def start_screencast(self, crop: Tuple[int, int, int, int]):
		if self.is_screencast_running():
			return
			
		self._stop_screencast_event.clear()
		
		self._screencast_thread = threading.Thread(
			target=self._screencast_loop, 
			args=(crop,),
			daemon=True
		)
		self._screencast_thread.start()
		
	
	def stop_screencast(self) -> List[str]:
		""" returns screencast OCR result """
		if not self.is_screencast_running():
			return []
		
		self._stop_screencast_event.set()
		self._screencast_thread.join(timeout=5.0)
		
		# get results and join to one string
		results = self.ocr_processor.stop_screencast()
		combined_text = '\n'.join(results)
		
		# save
		if self.save_folder is not None:
			self._save_text(combined_text, "screencast")
		if self.copy_to_clipboard:
			self._copy_to_clipboard(combined_text)
		
		self._last_frame = None
		
		return results
	
	def is_screencast_running(self) -> bool:
		return self._screencast_thread and self._screencast_thread.is_alive()
	
	def close(self):
		if self.is_screencast_running():
			self.stop_screencast()
	
	def __del__(self):
		self.close()
		
		
# Пример использования:
if __name__ == '__main__':
	# Пример использования компонентов вместе
	ocr_processor = OCRProcessor(gpu=True, langs=['en', 'ru'])
	screenshot_manager = ScreenManager(
		ocr_processor=ocr_processor,
		save_folder="./screenshots",
		copy_to_clipboard=True,
		fps=2.0,
		compare_frames=True
	)
	
	# Единичный скриншот
	crop_area = (100, 100, 500, 300)  # x1, y1, x2, y2
	text = screenshot_manager.screenshot(crop_area)
	print(f"Распознанный текст: {text}")
	
	# Скринкаст
	screenshot_manager.start_screencast(crop_area)
	time.sleep(10)  # Скринкаст 10 секунд
	results = screenshot_manager.stop_screencast()
	print(f"Получено {len(results)} результатов скринкаста")
	# pass