from PySide6.QtWidgets import QWidget
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPainter, QPen, QColor, QPaintEvent

class RectWidget(QWidget):
	def __init__(self, parent = None, rect=QRect(0, 0, 0, 0), pen=QPen(QColor(255, 255, 255), 2)):
		super().__init__(parent)

		self._rect = rect
		self._pen = pen
		
		self.setAttribute(Qt.WA_TransparentForMouseEvents)
		self.setAttribute(Qt.WA_TranslucentBackground)
		self.setAutoFillBackground(False)
		
		self.set_rect(rect)

	def set_rect(self, rect=QRect(0, 0, 0, 0)):
		self._rect = rect
		self.update()

	def paintEvent(self, event: QPaintEvent):
		painter = QPainter(self)
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)

		# сclear back
		painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
		painter.fillRect(self._rect, Qt.GlobalColor.transparent)
		
		# draw rect
		painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
		painter.setPen(self._pen)
		painter.setBrush(Qt.BrushStyle.NoBrush)
		painter.drawRect(self._rect)
		painter.end()