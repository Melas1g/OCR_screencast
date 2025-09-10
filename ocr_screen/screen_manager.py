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
		Инициализация менеджера скриншотов
		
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
		
		# Проверка и создание папки для сохранения
		if self.save_folder:
			os.makedirs(self.save_folder, exist_ok=True)
		
		# Для скринкаста
		self._screencast_thread = None
		self._stop_screencast_event = threading.Event()
		
		# Для сравнения кадров
		self._last_frame = None
	
	def _capture_screenshot(self, crop: Tuple[int, int, int, int]) -> np.ndarray:
		"""
		Захват скриншота указанной области
		
		Args:
			crop: Координаты области (x1, y1, x2, y2)
			
		Returns:
			np.ndarray: Изображение в формате numpy array
		"""
		x1, y1, x2, y2 = crop
		
		# Создаем новый экземпляр mss для текущего потока
		with mss.mss() as sct:
			monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
			
			# Захват экрана
			screenshot = sct.grab(monitor)
			
			# Конвертация в numpy array (BGRA)
			np_image = np.asarray(screenshot)
			
			return np_image
	
	def _frames_are_similar(self, frame1: np.ndarray, frame2: np.ndarray, threshold: float = 0.97) -> bool:
		"""
		Сравнение двух кадров на схожесть
		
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
		
		# Сравнение через корреляцию (нормализованная взаимная корреляция)
		# Используем только яркостный канал для ускорения
		if len(frame1.shape) == 3:
			# Преобразуем в оттенки серого если это цветное изображение
			gray1 = np.dot(frame1[...,:3], [0.2989, 0.5870, 0.1140])
			gray2 = np.dot(frame2[...,:3], [0.2989, 0.5870, 0.1140])
		else:
			gray1 = frame1
			gray2 = frame2
		
		# Нормализация
		mean1 = np.mean(gray1)
		mean2 = np.mean(gray2)
		
		# Избегаем деления на ноль
		if np.std(gray1) == 0 or np.std(gray2) == 0:
			return np.array_equal(gray1, gray2)
		
		# Вычисляем нормированную корреляцию
		correlation = np.mean((gray1 - mean1) * (gray2 - mean2)) / (np.std(gray1) * np.std(gray2))
		
		return correlation >= threshold
	
	def _save_text(self, text: str, prefix: str = "screenshot"):
		"""
		Сохранение текста в файл
		
		Args:
			text: Текст для сохранения
			prefix: Префикс для имени файла
		"""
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
		"""
		Копирование текста в буфер обмена
		
		Args:
			text: Текст для копирования
		"""
		try:
			pyperclip.copy(text)
		except Exception as e:
			print(f"Ошибка при копировании в буфер: {e}")
	
	def screenshot(self, crop: Tuple[int, int, int, int]) -> str:
		"""
		Создание единичного скриншота и OCR обработки
		
		Args:
			crop: Координаты области (x1, y1, x2, y2)
			
		Returns:
			str: Распознанный текст
		"""
		# Захват скриншота
		np_image = self._capture_screenshot(crop)
		
		# OCR обработка
		text = self.ocr_processor.process_screenshot(np_image)
		
		# Сохранение, если требуется
		if self.save_folder is not None:
			self._save_text(text, "screenshot")
		
		# Копирование в буфер, если требуется
		if self.copy_to_clipboard:
			self._copy_to_clipboard(text)
		
		return text
	
	def _screencast_loop(self, crop: Tuple[int, int, int, int]):
		"""Основной цикл скринкаста"""
		# Получаем очередь для скринкаста
		input_queue = self.ocr_processor.run_screencast()
		
		# Сбрасываем последний кадр при начале нового скринкаста
		self._last_frame = None
		
		while not self._stop_screencast_event.is_set():
			start_time = time.time()
			
			# Захват скриншота
			try:
				np_image = self._capture_screenshot(crop)
				
				# Проверка на схожесть кадров, если включено
				if self.compare_frames and self._frames_are_similar(self._last_frame, np_image):
					# Кадры схожи, пропускаем обработку
					pass
				else:
					# Обновляем последний кадр
					self._last_frame = np_image.copy() if self.compare_frames else None
					# Отправляем на обработку
					input_queue.put(np_image)
					
			except Exception as e:
				print(f"Ошибка захвата скриншота: {e}")
			
			# Ограничение FPS
			end_time = time.time()
			processing_duration = end_time - start_time
			sleep_duration = self.frame_duration - processing_duration
			
			if sleep_duration > 0:
				# Проверяем событие остановки во время сна
				if self._stop_screencast_event.wait(sleep_duration):
					break
	
	def start_screencast(self, crop: Tuple[int, int, int, int]):
		"""
		Запуск скринкаста в отдельном потоке
		
		Args:
			crop: Координаты области (x1, y1, x2, y2)
		"""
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
		"""
		Остановка скринкаста и получение результатов
		
		Returns:
			List[str]: Список распознанных текстов
		"""
		if not self.is_screencast_running():
			return []
		
		# Останавливаем скринкаст
		self._stop_screencast_event.set()
		self._screencast_thread.join(timeout=5.0)
		
		# Получаем результаты OCR
		results = self.ocr_processor.stop_screencast()
		
		# Объединяем результаты
		combined_text = '\n'.join(results)
		
		# Сохранение, если требуется
		if self.save_folder is not None:
			self._save_text(combined_text, "screencast")
		
		# Копирование в буфер, если требуется
		if self.copy_to_clipboard:
			self._copy_to_clipboard(combined_text)
		
		# Сбрасываем последний кадр после остановки
		self._last_frame = None
		
		return results
	
	def is_screencast_running(self) -> bool:
		"""Проверка, запущен ли скринкаст"""
		return self._screencast_thread and self._screencast_thread.is_alive()
	
	def close(self):
		"""Закрытие ресурсов"""
		if self.is_screencast_running():
			self.stop_screencast()
	
	def __del__(self):
		"""Гарантированная остановка потока при удалении объекта"""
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