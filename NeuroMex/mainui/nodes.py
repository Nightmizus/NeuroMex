from PySide6.QtWidgets import (QGraphicsView, QGraphicsScene, QGraphicsItem, 
                               QGraphicsPathItem)
from PySide6.QtCore import Qt, QRectF, QPointF, QEvent, QMimeData
from PySide6.QtGui import (QPainter, QColor, QPen, QBrush, QLinearGradient, 
                           QPainterPath, QFont, QPolygonF, QRadialGradient, 
                           QCursor, QMouseEvent, QDrag, QPixmap)
import style
import os
from thumbnail_generator import ThumbnailGenerator


# ==================== 3. 核心：带物理连线的节点系统 ====================

class NodeSocket(QGraphicsItem):
    def __init__(self, parent_node, is_input=True):
        super().__init__(parent_node)
        self.parent_node = parent_node
        self.is_input = is_input
        self.setAcceptHoverEvents(True)
        self.radius = 5.5
        # 位置计算
        x = -10 if is_input else parent_node.width + 10
        y = parent_node.height / 2
        self.setPos(x, y)
        self.connections = [] # 存储连接线

    def boundingRect(self):
        return QRectF(-8, -8, 16, 16)

    def paint(self, painter, option, widget):
        # 接口颜色：未连接是灰色，连接是彩色
        color = QColor("#888") if not self.connections else style.Theme.ACCENT
        if self.isUnderMouse(): color = Qt.white
        
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        if self.is_input:
            painter.drawPolygon(QPolygonF([QPointF(-6, -6), QPointF(6, 0), QPointF(-6, 6)]))
        else:
            painter.drawEllipse(-5, -5, 10, 10)

class ConnectionCurve(QGraphicsPathItem):
    """ 贝塞尔曲线连接线 """
    def __init__(self, start_socket, end_socket=None, cur_pos=None):
        super().__init__()
        self.start_socket = start_socket
        self.end_socket = end_socket
        self.cur_pos = cur_pos # 如果是拖动中，终点坐标
        self.setZValue(-1)
        self.update_path()

    def update_path(self):
        p1 = self.start_socket.scenePos()
        if self.end_socket:
            p2 = self.end_socket.scenePos()
        else:
            p2 = self.cur_pos if self.cur_pos else p1

        path = QPainterPath()
        path.moveTo(p1)
        
        dx = abs(p2.x() - p1.x())
        ctrl1 = QPointF(p1.x() + dx * 0.5, p1.y())
        ctrl2 = QPointF(p2.x() - dx * 0.5, p2.y())
        
        path.cubicTo(ctrl1, ctrl2, p2)
        self.setPath(path)

    def paint(self, painter, option, widget):
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 渐变连线
        pen = QPen(style.Theme.LINK_COLOR, 2)
        if self.end_socket is None: # 拖拽中是虚线
            pen.setStyle(Qt.DashLine)
            pen.setColor(Qt.white)
        else:
            pen.setStyle(Qt.SolidLine)
            
        painter.setPen(pen)
        painter.drawPath(self.path())

class ResolveNode(QGraphicsItem):
    def __init__(self, name, x, y, file_path=None):
        super().__init__()
        self.name = name
        self.width = 120  # 减小节点尺寸
        self.height = 70
        self.file_path = file_path
        self.thumbnail = None
        self.setPos(x, y)
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)
        
        self.in_socket = NodeSocket(self, True)
        self.out_socket = NodeSocket(self, False)
        
        # 生成缩略图
        if file_path and os.path.exists(file_path):
            self.generate_thumbnail()

    def generate_thumbnail(self):
        """生成缩略图"""
        try:
            if self.file_path and os.path.exists(self.file_path):
                self.thumbnail = ThumbnailGenerator.generate_thumbnail(self.file_path, 124, 56)
        except Exception as e:
            print(f"Error generating thumbnail for node: {e}")
            
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            # 移动时更新连线
            for conn in self.in_socket.connections + self.out_socket.connections:
                conn.update_path()
        return super().itemChange(change, value)

    def boundingRect(self):
        return QRectF(0, 0, self.width, self.height)

    def paint(self, painter, option, widget):
        # 阴影
        painter.setBrush(QColor(0,0,0,100))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(4, 4, self.width, self.height, 6, 6)
        
        # 节点本体
        grad = QLinearGradient(0, 0, 0, self.height)
        grad.setColorAt(0, QColor("#333"))
        grad.setColorAt(1, QColor("#222"))
        
        # 选中高亮
        border = style.Theme.ACCENT if self.isSelected() else QColor("#111")
        width = 2 if self.isSelected() else 1
        
        painter.setBrush(grad)
        painter.setPen(QPen(border, width))
        painter.drawRoundedRect(0, 0, self.width, self.height, 6, 6)
        
        # 缩略图区
        if self.thumbnail and not self.thumbnail.isNull():
            # 绘制实际缩略图
            thumb_rect = QRectF(8, 22, self.width-16, self.height-30)
            painter.drawPixmap(thumb_rect.toRect(), self.thumbnail)
        else:
            # 绘制默认缩略图背景
            painter.setBrush(Qt.black)
            painter.setPen(Qt.NoPen)
            painter.drawRect(8, 22, self.width-16, self.height-30)
        
        # 标题栏
        painter.setPen(QColor("#ccc"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))  # 减小字体
        painter.drawText(QRectF(0, 2, self.width, 16), Qt.AlignCenter, self.name)

class NodeGraphView(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setAcceptDrops(True)
        self.setStyleSheet("background: #181818; border: none;")
        
        # 交互状态
        self.temp_cable = None # 当前正在拖拽的线
        self.dragging_from = None # 从哪个Socket开始拖
        
        # 缩放相关
        self.scale_factor = 1.0
        self.min_scale = 0.1
        self.max_scale = 3.0
        
        # 自动调整场景大小
        self.update_scene_rect()

    def update_scene_rect(self):
        """根据所有节点的位置更新场景边界"""
        if not self.scene.items():
            self.scene.setSceneRect(-100, -100, 200, 200)
            return
            
        # 获取所有节点的边界
        items = self.scene.items()
        if items:
            bounding_rect = items[0].sceneBoundingRect()
            for item in items[1:]:
                bounding_rect = bounding_rect.united(item.sceneBoundingRect())
            
            # 添加一些边距
            margin = 100
            self.scene.setSceneRect(bounding_rect.adjusted(-margin, -margin, margin, margin))
        
    def wheelEvent(self, event):
        """鼠标滚轮缩放"""
        if event.modifiers() == Qt.ControlModifier:
            # 计算缩放因子
            angle = event.angleDelta().y()
            factor = 1.1 if angle > 0 else 0.9
            
            # 限制缩放范围
            new_scale = self.scale_factor * factor
            if self.min_scale <= new_scale <= self.max_scale:
                self.scale_factor = new_scale
                self.setTransform(QTransform().scale(self.scale_factor, self.scale_factor))
            
            event.accept()
        else:
            super().wheelEvent(event)
    
    def drawBackground(self, painter, rect):
        painter.fillRect(rect, style.Theme.BG_PANEL)
        # 绘制网格
        left = int(rect.left()) - (int(rect.left()) % 50)
        top = int(rect.top()) - (int(rect.top()) % 50)
        points = []
        for x in range(left, int(rect.right()), 50):
            for y in range(top, int(rect.bottom()), 50):
                points.append(QPointF(x, y))
        painter.setPen(QPen(QColor(255,255,255,15), 1))
        painter.drawPoints(points)

    def mousePressEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        # 检测是否点击了 Socket
        if isinstance(item, NodeSocket) and not item.is_input:
            self.dragging_from = item
            self.temp_cable = ConnectionCurve(item, None, self.mapToScene(event.position().toPoint()))
            self.scene.addItem(self.temp_cable)
            # 禁止拖动视图，开始连线
            self.setDragMode(QGraphicsView.NoDrag) 
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.temp_cable:
            # 更新临时线终点
            self.temp_cable.cur_pos = self.mapToScene(event.position().toPoint())
            self.temp_cable.update_path()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.temp_cable:
            # 检测释放位置是否有 Socket
            item = self.itemAt(event.position().toPoint())
            if isinstance(item, NodeSocket) and item.is_input and item.parent_node != self.dragging_from.parent_node:
                # 建立正式连接
                real_cable = ConnectionCurve(self.dragging_from, item)
                self.scene.addItem(real_cable)
                self.dragging_from.connections.append(real_cable)
                item.connections.append(real_cable)
                
            # 清理临时线
            self.scene.removeItem(self.temp_cable)
            self.temp_cable = None
            self.dragging_from = None
            self.setDragMode(QGraphicsView.RubberBandDrag)
        super().mouseReleaseEvent(event)

    # 拖拽添加节点
    def dragEnterEvent(self, event):
        if event.mimeData().hasText(): 
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dragMoveEvent(self, event): 
        if event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dropEvent(self, event):
        """处理拖放事件，创建新节点"""
        file_path = event.mimeData().text()
        scene_pos = self.mapToScene(event.position().toPoint())
        
        # 创建新节点
        node_name = file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1]
        new_node = ResolveNode(node_name, scene_pos.x() - 60, scene_pos.y() - 35, file_path)
        
        # 添加节点到场景
        self.scene.addItem(new_node)
        
        # 更新场景边界
        self.update_scene_rect()
        
        event.acceptProposedAction()