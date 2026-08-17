from PySide6.QtWidgets import (QFrame, QHBoxLayout, QPushButton, QLabel, 
                               QVBoxLayout, QSlider, QWidget)
from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import (QPainter, QPen, QBrush, QLinearGradient, 
                           QColor, QMouseEvent, QPaintEvent)
import style

# ==================== 2. 像素级复刻 Windows 标题栏 ====================
class WinTitleBar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_win = parent
        self.setFixedHeight(32)
        self.setStyleSheet(f"background: {style.Theme.BG_HEADER.name()}; border-bottom: 1px solid black;")
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 0, 0)
        layout.setSpacing(0)
        
        # Logo & Title
        lbl = QLabel("NeuroMex")
        lbl.setStyleSheet("color: #ccc; font-size: 12px; font-weight: 600;")
        layout.addWidget(lbl)
        
        # Menu (File, Edit...)
        for menu in ["File", "Edit", "Trim", "Timeline", "Clip", "Mark", "View"]:
            btn = QPushButton(menu)
            btn.setStyleSheet("""
                QPushButton { border: none; color: #999; padding: 0 8px; font-size: 11px; }
                QPushButton:hover { color: white; background: #383838; border-radius: 4px; }
            """)
            btn.setFixedHeight(24)
            layout.addWidget(btn)
            
        layout.addStretch()
        
        # Window Controls (Min, Max, Close)
        self.btn_min = self.create_win_btn("min")
        self.btn_max = self.create_win_btn("max")
        self.btn_close = self.create_win_btn("close")
        
        # 连接按钮点击事件
        self.btn_min.clicked.connect(self.minimize_window)
        self.btn_max.clicked.connect(self.maximize_window)
        self.btn_close.clicked.connect(self.close_window)
        
        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_max)
        layout.addWidget(self.btn_close)

    def create_win_btn(self, btype):
        btn = QPushButton()
        btn.setFixedSize(46, 32)
        btn.setFlat(True)
        btn.btype = btype
        btn.installEventFilter(self) # 使用 paintEvent 自绘
        return btn

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Paint and isinstance(obj, QPushButton):
            painter = QPainter(obj)
            painter.setRenderHint(QPainter.Antialiasing, False) # 关闭抗锯齿以获得Crisp线条
            
            # 背景逻辑
            is_hover = obj.underMouse()
            if is_hover:
                if obj.btype == "close": painter.fillRect(obj.rect(), style.Theme.BTN_CLOSE_HOVER)
                else: painter.fillRect(obj.rect(), style.Theme.BTN_HOVER)
            
            # 图标绘制 (白色细线)
            painter.setPen(QPen(Qt.white, 1))
            w, h = obj.width(), obj.height()
            
            if obj.btype == "min":
                painter.drawLine(18, h//2 + 2, 28, h//2 + 2)
            elif obj.btype == "max":
                # 根据窗口状态绘制最大化或还原图标
                if self.parent_win.isMaximized():
                    # 还原图标：两个重叠矩形
                    painter.drawRect(20, 12, 6, 6)
                    painter.drawRect(22, 14, 6, 6)
                else:
                    # 最大化图标：单个矩形
                    painter.drawRect(19, 11, 10, 10)
            elif obj.btype == "close":
                painter.drawLine(20, 12, 26, 18)
                painter.drawLine(26, 12, 20, 18)
            return True
        return super().eventFilter(obj, event)
    
    def minimize_window(self):
        self.parent_win.showMinimized()
    
    def maximize_window(self):
        if self.parent_win.isMaximized():
            self.parent_win.showNormal()
        else:
            self.parent_win.showMaximized()
    
    def close_window(self):
        self.parent_win.close()

# ==================== 4. 监视器 (Viewer) ====================
class ViewerPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background: black; border: 1px solid {style.Theme.BORDER_MAIN.name()};")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        
        # 1. 视频区域
        self.video_area = QLabel("NO CLIP SELECTED")
        self.video_area.setAlignment(Qt.AlignCenter)
        self.video_area.setStyleSheet("color: #444; font-size: 20px; font-weight: bold;")
        layout.addWidget(self.video_area, 1)
        
        # 2. 控制条背景
        controls = QFrame()
        controls.setFixedHeight(45)
        controls.setStyleSheet(f"background: {style.Theme.BG_PANEL.name()};")
        clayout = QVBoxLayout(controls)
        clayout.setContentsMargins(10, 5, 10, 5)
        
        # 3. 进度条 (Scrubber)
        scrubber = QSlider(Qt.Horizontal)
        scrubber.setStyleSheet(f"""
            QSlider::groove:horizontal {{ height: 4px; background: #333; border-radius: 2px; }}
            QSlider::handle:horizontal {{ width: 12px; margin: -4px 0; border-radius: 6px; background: {style.Theme.ACCENT.name()}; }}
        """)
        clayout.addWidget(scrubber)
        
        # 4. 按钮组
        btns = QHBoxLayout()
        # Timecode
        tc = QLabel("01:00:24:12")
        tc.setStyleSheet("color: #ccc; font-family: Consolas; font-size: 14px;")
        btns.addWidget(tc)
        btns.addStretch()
        
        # Play controls
        for txt in ["⏮", "◀", "▶", "■", "⏭"]:
            b = QPushButton(txt)
            b.setFixedSize(30, 24)
            b.setStyleSheet("border: none; color: #ccc; font-size: 14px;")
            btns.addWidget(b)
            
        btns.addStretch()
        # Zoom level
        zm = QLabel("Fit")
        zm.setStyleSheet("color: #888;")
        btns.addWidget(zm)
        
        clayout.addLayout(btns)
        layout.addWidget(controls)