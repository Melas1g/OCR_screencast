from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QRect, Qt, QPoint
from PySide6.QtGui import QPainter, QColor, QPaintEvent, QBrush, QMouseEvent, QKeyEvent

from gui.screen.custom_widgets.Rect import RectWidget
from gui.screen.screen_btns_ui import Ui_ModeSelect


class ScreenWindow(QWidget):
	def __init__(self, close_callback = None, open_settings_callback = lambda: None, end_selection_callback = lambda: None):
		super().__init__()
		self.ui = Ui_ModeSelect()
		self.ui.setupUi(self)

		# local vars
		if not close_callback:
			close_callback = self.close
		self._close_callback = close_callback
		self._end_selection_callback = end_selection_callback

		# all btns for show/hide events and cursor changes
		self._btns = (
			self.ui.setScreenshotModeButton,
			self.ui.setScreencastModeButton,
			self.ui.openSettingsButton,
			self.ui.closeButton
		)
		# area selection
		self._now_selecting = False
		self._start_position = QPoint(0, 0)
		self._stop_position = QPoint(0, 0)
		self._selected_rect = QRect(0, 0, 0, 0)
		# selected rect for output
		self._last_selected_rect = QRect(0, 0, 0, 0)

		self._rebuild_ui()
		self._shot_mode = True
		
		# connect events
		self.ui.openSettingsButton.clicked.connect(open_settings_callback)
		self.ui.closeButton.clicked.connect(close_callback)

		# local events
		self.ui.setScreenshotModeButton.clicked.connect(self.switch_mode)
		self.ui.setScreencastModeButton.clicked.connect(self.switch_mode)
		

	def _rebuild_ui(self):
		self.setWindowTitle('OCR')
		# transparent full screen
		self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
		self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
		screen = QApplication.primaryScreen().geometry()
		self.setGeometry(screen)
		# self.showFullScreen() # changet to setGeometry cause of painter error

		# set cursors
		self.setCursor(Qt.CursorShape.CrossCursor)
		for btn in self._btns:
			btn.setCursor(Qt.CursorShape.ArrowCursor)

		# switch mode btns
		self.ui.setScreenshotModeButton.setCheckable(True)
		self.ui.setScreencastModeButton.setCheckable(True)

		# rect for area selection
		self.rectWidget = RectWidget(self)
		self.rectWidget.setGeometry(self.rect())


	def switch_mode(self):
		self._shot_mode = not self._shot_mode
		self.ui.setScreenshotModeButton.setChecked(self._shot_mode)
		self.ui.setScreencastModeButton.setChecked(not self._shot_mode)

	def get_mode(self) -> bool:
		return self._shot_mode
	
	def get_rect(self) -> tuple:
		rect = self._last_selected_rect
		scale = QApplication.primaryScreen().devicePixelRatio()
		# rect to crop
		x1, y1 = rect.x(), rect.y()
		x2, y2 = x1 + rect.width(), y1 + rect.height()
		return tuple([int(i * scale) for i in (x1, y1, x2, y2)])

	def _show_btns(self):
		for btn in self._btns:
			btn.show()

	def _hide_btns(self):
		for btn in self._btns:
			btn.hide()
		
			
	def paintEvent(self, event: QPaintEvent):
		painter = QPainter(self)
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)
		
		# set half transparent back
		overlay_color = QColor(0, 0, 0, 128)
		painter.setBrush(QBrush(overlay_color))
		painter.setPen(Qt.PenStyle.NoPen)
		painter.drawRect(self.rect())

		# update selection rect
		if not self._selected_rect.isNull():
			self.rectWidget.set_rect(self._selected_rect)
			
		painter.end()

	def keyPressEvent(self, event: QKeyEvent):
		if event.key() == Qt.Key_Escape:
			self._close_callback()
		
	# - - - - - - - - - - - - area selection - - - - - - - - - - - - 
	
	def mousePressEvent(self, event: QMouseEvent):
		if event.button() == Qt.MouseButton.LeftButton:
			self._now_selecting = True
			self._start_position = event.position().toPoint()

			self._hide_btns()

	
	def mouseMoveEvent(self, event: QMouseEvent):
		if self._now_selecting:
			self._stop_position = event.position().toPoint()

			# get rect from start and end points
			x, y = min(self._start_position.x(), self._stop_position.x()), min(self._start_position.y(), self._stop_position.y())
			w, h = max(self._start_position.x(), self._stop_position.x()) - x, max(self._start_position.y(), self._stop_position.y()) - y
			self._selected_rect = QRect(x, y, w, h)

			self.update()
	

	def mouseReleaseEvent(self, event: QMouseEvent):
		if event.button() == Qt.MouseButton.LeftButton and self._now_selecting:
			self._last_selected_rect = self._selected_rect

			# set temp area selection vars to zero
			self._start_position = QPoint(0, 0)
			self._stop_position = QPoint(0, 0)
			self._selected_rect = QRect(0, 0, 0, 0)
			self._now_selecting = False
			self.rectWidget.set_rect()

			self._end_selection_callback()

		self._show_btns()

	
if __name__ == "__main__":
	import sys

	app = QApplication(sys.argv)
	window = ScreenWindow()
	window.show()
	sys.exit(app.exec())