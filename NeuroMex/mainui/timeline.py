from PySide6.QtWidgets import (QWidget, QHBoxLayout, QPushButton, QLabel, QVBoxLayout, 
                               QScrollArea, QFrame, QApplication)
from PySide6.QtCore import Qt, QRectF, QPointF, QMimeData, QUrl, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QBrush, QPolygonF, QDrag, QMouseEvent
import style
from timeline_content import TimelineContent

# ==================== 5. 复杂时间轴 (Timeline) ====================
class TimelineTrackHeader(QWidget):
    def __init__(self, name, type="v"):
        super().__init__()
        self.setFixedSize(120, 50)
        self.setStyleSheet(f"background: {style.Theme.BG_DARKER.name()}; border-bottom: 1px solid #333; border-right: 1px solid black;")
        
        l = QHBoxLayout(self)
        l.setContentsMargins(5,0,5,0)
        
        col = "#5a8cba" if type == "v" else "#4a8a7a"
        lbl = QLabel(name)
        lbl.setStyleSheet(f"color: {col}; font-weight: bold;")
        l.addWidget(lbl)
        l.addStretch()
        
        # Mute/Solo Buttons
        for t in ["M", "S"]:
            b = QPushButton(t)
            b.setFixedSize(20, 20)
            b.setStyleSheet("background: #333; color: #888; border: none; font-size: 10px;")
            l.addWidget(b)

class TimelineRuler(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(25)
        self.setStyleSheet("background: #222; border-bottom: 1px solid #444;")
        self.playhead_position = 0
        self.time_scale = 1.0  # 时间缩放因子
        
    def update_playhead_position(self, position):
        """更新播放头位置"""
        self.playhead_position = position
        self.update()
        
    def update_time_scale(self, scale):
        """更新时间缩放"""
        self.time_scale = scale
        self.update()
        
    def paintEvent(self, event):
        p = QPainter(self)
        p.setPen(QColor("#666"))
        p.setFont(QFont("Arial", 8))
        
        # 绘制时间刻度（根据缩放调整）
        step = int(100 * self.time_scale)
        if step < 10:
            step = 10
        elif step > 200:
            step = 200
            
        for i in range(0, self.width(), step):
            p.drawLine(i, 15, i, 25)
            # 模拟时间码
            secs = int(i / self.time_scale // 10)
            tc = f"01:00:{secs:02d}:00"
            p.drawText(i+5, 12, tc)
            
            # 小刻度
            for j in range(1, 10):
                x = i + j * (step/10)
                h = 22
                if j == 5: h = 18
                p.drawLine(int(x), h, int(x), 25)
                
        # 绘制播放头位置
        if self.playhead_position > 0:
            p.setPen(QPen(QColor("#d64942"), 2))
            p.drawLine(self.playhead_position, 0, self.playhead_position, 25)

# 使用新的TimelineContent组件
TimelineContent = TimelineContent