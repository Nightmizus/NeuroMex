from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QScrollArea, 
                               QFrame, QLabel, QApplication)
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QMimeData, QUrl, QPoint
from PySide6.QtGui import (QPainter, QColor, QPen, QFont, QBrush, QPolygonF, 
                           QDrag, QMouseEvent, QPixmap)
import style

class TimelineContent(QWidget):
    """时间轴内容组件，支持视频片段拖放和移动"""
    
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(2000)  # 可滚动
        self.setMinimumHeight(300)
        
        # 视频片段数据
        self.clips = []  # 存储视频片段信息
        self.tracks = 4  # 轨道数量
        self.track_height = 50
        
        # 播放头位置
        self.playhead_position = 400
        self.is_dragging_playhead = False
        
        # 拖拽状态
        self.dragged_clip = None
        self.drag_offset = QPoint()
        
        self.setAcceptDrops(True)
        
    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), style.Theme.BG_PANEL)
        
        # 绘制轨道背景线
        for i in range(self.tracks):
            y = i * self.track_height
            p.setPen(QPen(QColor("#2a2a2a"), 1))
            p.drawLine(0, y + self.track_height, self.width(), y + self.track_height)
            
        # 绘制视频片段
        for clip in self.clips:
            self.draw_clip(p, clip)
            
        # 绘制播放头
        self.draw_playhead(p)
        
    def draw_clip(self, painter, clip):
        """绘制视频片段"""
        x = clip['position']
        y = clip['track'] * self.track_height + 2
        width = clip['duration']
        height = self.track_height - 4
        
        rect = QRectF(x, y, width, height)
        
        # 根据轨道类型设置颜色
        if clip['track'] < 2:  # 视频轨
            color = QColor("#3a6ea5")
            text_color = Qt.white
        else:  # 音频轨
            color = QColor("#2a9d8f")
            text_color = Qt.white
            
        # 绘制片段背景
        painter.setBrush(color)
        painter.setPen(QColor("black"))
        painter.drawRoundedRect(rect, 4, 4)
        
        # 绘制片段文字
        painter.setPen(text_color)
        painter.setFont(QFont("Arial", 8))
        painter.drawText(rect.adjusted(5, 0, -5, 0), Qt.AlignVCenter, clip['name'])
        
    def draw_playhead(self, painter):
        """绘制播放头"""
        painter.setPen(QPen(QColor("#d64942"), 2))
        painter.drawLine(self.playhead_position, 0, self.playhead_position, self.height())
        
        # 绘制播放头三角形
        painter.setBrush(QColor("#d64942"))
        painter.drawPolygon(QPolygonF([
            QPointF(self.playhead_position - 5, 0),
            QPointF(self.playhead_position + 5, 0),
            QPointF(self.playhead_position, 10)
        ]))
        
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            # 检查是否点击了播放头
            if abs(event.x() - self.playhead_position) < 5:
                self.is_dragging_playhead = True
            else:
                # 检查是否点击了视频片段
                clicked_clip = self.get_clip_at_position(event.pos())
                if clicked_clip:
                    self.dragged_clip = clicked_clip
                    self.drag_offset = QPoint(
                        event.x() - clicked_clip['position'],
                        event.y() - (clicked_clip['track'] * self.track_height)
                    )
                    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.is_dragging_playhead:
            # 移动播放头
            self.playhead_position = max(0, min(self.width(), event.x()))
            self.update()
            # 发送播放头位置变化信号给标尺
            if hasattr(self.parent(), 'parent') and hasattr(self.parent().parent(), 'ruler'):
                self.parent().parent().ruler.update_playhead_position(self.playhead_position)
        elif self.dragged_clip:
            # 移动视频片段
            new_position = max(0, event.x() - self.drag_offset.x())
            new_track = max(0, min(self.tracks - 1, 
                                 (event.y() - self.drag_offset.y()) // self.track_height))
            
            self.dragged_clip['position'] = new_position
            self.dragged_clip['track'] = int(new_track)
            self.update()
            
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        self.is_dragging_playhead = False
        self.dragged_clip = None
        
    def get_clip_at_position(self, pos):
        """获取指定位置的视频片段"""
        for clip in self.clips:
            x = clip['position']
            y = clip['track'] * self.track_height
            width = clip['duration']
            height = self.track_height
            
            if (x <= pos.x() <= x + width and 
                y <= pos.y() <= y + height):
                return clip
        return None
        
    def add_clip(self, file_path, position=0, track=0, duration=200):
        """添加视频片段"""
        clip = {
            'file_path': file_path,
            'name': file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1],
            'position': position,
            'track': track,
            'duration': duration
        }
        self.clips.append(clip)
        self.update()
        
    def dragEnterEvent(self, event):
        """拖入事件"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()
            
    def dragMoveEvent(self, event):
        """拖放移动事件"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()
            
    def dropEvent(self, event):
        """放下事件"""
        file_path = event.mimeData().text()
        
        # 计算放置位置
        position = max(0, event.x())
        track = max(0, min(self.tracks - 1, event.y() // self.track_height))
        
        # 添加视频片段
        self.add_clip(file_path, position, track)
        event.acceptProposedAction()

class DraggablePlayhead(QWidget):
    """可拖拽的播放头部件"""
    position_changed = Signal(int)  # 位置改变信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.position = 0
        self.is_dragging = False
        self.setFixedSize(10, 30)
        self.setCursor(Qt.SizeHorCursor)
        
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        
        # 绘制播放头
        p.setPen(QPen(QColor("#d64942"), 2))
        p.drawLine(5, 0, 5, self.height())
        
        p.setBrush(QColor("#d64942"))
        p.drawPolygon(QPolygonF([
            QPointF(0, 0),
            QPointF(10, 0),
            QPointF(5, 10)
        ]))
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_start_x = event.globalX()
            self.drag_start_pos = self.position
            
    def mouseMoveEvent(self, event):
        if self.is_dragging:
            delta = event.globalX() - self.drag_start_x
            new_pos = max(0, self.drag_start_pos + delta)
            self.set_position(new_pos)
            self.position_changed.emit(new_pos)
            
    def mouseReleaseEvent(self, event):
        self.is_dragging = False
        
    def set_position(self, pos):
        self.position = pos
        self.move(pos - 5, self.y())