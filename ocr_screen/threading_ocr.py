import threading
import queue
from typing import List
import easyocr
import numpy as np


class OCRProcessor:
	def __init__(self, gpu: bool = True, langs: List[str] = ['en', 'ru']):
		"""
		Инициализация OCR процессора
		
		Args:
			gpu (bool): Использовать ли GPU для обработки
			langs (List[str]): Список языков для распознавания
		"""
		
		self.gpu = gpu
		self.langs = langs
		
		# Очереди для обработки
		self.input_queue = queue.Queue()
		self.output_queue = queue.Queue()
		
		# Флаг для управления потоком
		self._stop_event = threading.Event()
		self._processing_thread = None
		
		# Запуск потока обработки
		self._start_processing_thread()
	
	def _start_processing_thread(self):
		"""Запуск потока для обработки OCR"""
		self._processing_thread = threading.Thread(target=self._ocr_processing_loop, daemon=True)
		self._processing_thread.start()
	
	def _ocr_processing_loop(self):
		"""Основной цикл обработки OCR в отдельном потоке"""
		# Инициализируем OCR reader в потоке обработки
		text_reader = easyocr.Reader(self.langs, gpu=self.gpu)
		
		while not self._stop_event.is_set():
			try:
				# Пытаемся получить изображение из очереди с таймаутом
				cropped_pic = self.input_queue.get(timeout=0.1)
				
				if cropped_pic is None:  # Сигнал для остановки
					self.input_queue.task_done()
					break
				
				# Обработка изображения
				try:
					results = text_reader.readtext(cropped_pic)
					text_parts = [text_part for (bbox, text_part, prob) in results]
					processed_text = ' '.join(text_parts)
				except Exception as e:
					processed_text = f"OCR Error: {str(e)}"
				
				# Помещаем результат в выходную очередь
				self.output_queue.put(processed_text)
				self.input_queue.task_done()
				
			except queue.Empty:
				continue
			except Exception as e:
				# В случае ошибки помещаем сообщение об ошибке в очередь
				self.output_queue.put(f"Processing Error: {str(e)}")
	
	def process_screenshot(self, cropped_pic: np.ndarray) -> str:
		"""
		Синхронная обработка одного скриншота
		
		Args:
			cropped_pic: Изображение для обработки (numpy array)
			
		Returns:
			str: Распознанный текст
		"""
		# Добавляем изображение в очередь
		self.input_queue.put(cropped_pic)
		
		# Ждем результата
		result = self.output_queue.get()
		self.output_queue.task_done()
		
		return result
	
	def run_screencast(self) -> queue.Queue:
		"""
		Возвращает ссылку на входную очередь для потоковой обработки
		
		Returns:
			queue.Queue: Входная очередь для добавления изображений
		"""
		return self.input_queue
	
	def stop_screencast(self) -> List[str]:
		"""
		Ожидает завершения всех обработок и возвращает список результатов
		
		Returns:
			List[str]: Список распознанных текстов
		"""
		# Ждем пока все задачи в очереди будут обработаны
		self.input_queue.join()
		
		# Собираем все результаты
		results = []
		while not self.output_queue.empty():
			try:
				result = self.output_queue.get_nowait()
				self.output_queue.task_done()
				results.append(result)
			except queue.Empty:
				break
		
		return results
	
	def close(self):
		"""Остановка потока обработки"""
		if self._processing_thread and self._processing_thread.is_alive():
			self._stop_event.set()
			# Отправляем сигнал для завершения потока
			self.input_queue.put(None)
			self._processing_thread.join(timeout=5.0)
	
	def __del__(self):
		"""Гарантированная остановка потока при удалении объекта"""
		self.close()


# Пример использования:
if __name__ == '__main__':
	def shot():
		import keyboard
		import pyautogui
		
		# get screen rect thet need to process
		print('set rect first coordinates (click ctrl)')
		keyboard.wait('ctrl')
		x1, y1 = pyautogui.position()
		
		print('set rect seckond coordinates (click ctrl)')
		keyboard.wait('ctrl')
		x2, y2 = pyautogui.position()

		crop_box = [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
		
		# get screen image
		screenshot = pyautogui.screenshot()
		
		# crop and convert to opencv (np)
		cropped_screenshot = screenshot.crop(crop_box).convert('RGB')
		np_image = np.array(cropped_screenshot)
		return np_image

	# Создание процессора
	ocr_processor = OCRProcessor(gpu=True, langs=['en', 'ru'])
	
	# # Пример 1: Синхронная обработка
	img = shot()
	text = ocr_processor.process_screenshot(img)
	print(' --- ', text)
	
	# Пример 2: Потоковая обработка
	input_queue = ocr_processor.run_screencast()
	input_queue.put(shot())
	input_queue.put(shot())
	results = ocr_processor.stop_screencast()
	print(results)

	