from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPen

from gui.screen.custom_widgets.Rect import RectWidget

class RectOverlay(QWidget):
	def __init__(self, rect = QRect(0, 0, 0, 0)):
		super().__init__()
		
		# transparent full screen
		self.setWindowFlags(
			Qt.WindowType.FramelessWindowHint | 
			Qt.WindowType.WindowStaysOnTopHint | 
			Qt.WindowType.Tool
		)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		self.setAttribute(Qt.WA_TransparentForMouseEvents)

		screen = QApplication.primaryScreen().geometry()
		self.setGeometry(screen)

		pen = QPen(Qt.PenStyle.DotLine)
		pen.setWidth(2)
		pen.setCapStyle(Qt.PenCapStyle.RoundCap)
		pen.setColor(QColor(255, 255, 255))

		self.rectWidget = RectWidget(self, rect = rect, pen = pen)
		self.rectWidget.setGeometry(self.rect())

	def set_rect(self, rect = QRect(0, 0, 0, 0)):
		self.rectWidget.set_rect(rect)

		
if __name__ == "__main__":
	import sys

	app = QApplication(sys.argv)
	window = RectOverlay(rect = QRect(100, 200, 400, 300))
	window.show()
	sys.exit(app.exec())