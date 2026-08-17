import sys
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QFrame, 
                               QSplitter, QListWidget, QListWidgetItem, 
                                QSizePolicy, QAbstractItemView, QScrollArea, QFileDialog)
from PySide6.QtCore import Qt, QPoint, QSize, QMimeData, QRect, QPropertyAnimation, QEasingCurve, QUrl
from PySide6.QtGui import (QPainter, QColor, QPen, QBrush, QLinearGradient, 
                           QFont, QIcon, QPixmap, QDrag, QCursor, QDropEvent)
from PySide6.QtWidgets import QApplication
import style
import components
import nodes
import timeline
from media_pool import MediaPoolWidget

# ==================== 6. 主窗口组装 ====================
class NeuroDavinciPro(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        # 设置窗口大小为最小窗口大小
        self.resize(900, 600)
        self.setMinimumSize(900, 600)
        
        # 阴影效果 (简单实现)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 主容器
        self.root = QWidget()
        self.root.setStyleSheet(f"background: {style.Theme.BG_ROOT.name()}; border: 1px solid {style.Theme.BORDER_LIGHT.name()};")
        self.setCentralWidget(self.root)
        
        self.layout = QVBoxLayout(self.root)
        self.layout.setContentsMargins(1, 1, 1, 1) # 1px 边框
        self.layout.setSpacing(0)
        
        # 1. 标题栏
        self.title_bar = components.WinTitleBar(self)
        self.layout.addWidget(self.title_bar)
        
        # 2. 顶部工作区 (Splitter)
        top_splitter = QSplitter(Qt.Horizontal)
        top_splitter.setHandleWidth(2)
        top_splitter.setStyleSheet("QSplitter::handle { background: #121212; }")
        
        # A. 媒体池 (左)
        self.media_panel = self.create_panel("Media Pool")
        self.media_list = MediaPoolWidget()  # 使用自定义的媒体池组件
        self.media_panel.layout().addWidget(self.media_list)
        
        # B. 监视器 (中)
        self.viewer = components.ViewerPanel()
        
        # C. 节点编辑器 (右)
        self.node_panel = self.create_panel("Fusion / Color Nodes")
        self.node_graph = nodes.NodeGraphView()
        
        # 初始节点
        src = nodes.ResolveNode("MediaIn 1", 50, 100)
        color = nodes.ResolveNode("Color Corrector", 250, 100)
        out = nodes.ResolveNode("MediaOut 1", 450, 100)
        self.node_graph.scene.addItem(src)
        self.node_graph.scene.addItem(color)
        self.node_graph.scene.addItem(out)
        
        # 初始连线
        self.node_graph.scene.addItem(nodes.ConnectionCurve(src.out_socket, color.in_socket))
        self.node_graph.scene.addItem(nodes.ConnectionCurve(color.out_socket, out.in_socket))
        src.out_socket.connections.append(self.node_graph.scene.items()[-2])
        
        self.node_panel.layout().addWidget(self.node_graph)
        
        # 添加到顶部 Splitter
        top_splitter.addWidget(self.media_panel)
        top_splitter.addWidget(self.viewer)
        top_splitter.addWidget(self.node_panel)
        # 设置为三等分布局
        top_splitter.setStretchFactor(0, 1)
        top_splitter.setStretchFactor(1, 1)
        top_splitter.setStretchFactor(2, 1)
        
        # 3. 中间工具条
        toolbar = QFrame()
        toolbar.setFixedHeight(32)
        toolbar.setStyleSheet(f"background: {style.Theme.BG_PANEL.name()}; border-top: 1px solid black; border-bottom: 1px solid black;")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(10, 0, 10, 0)
        for icon in ["✂", "🧲", "🚩", "🔗"]: # 剪切，吸附，标记，链接
            btn = QPushButton(icon)
            btn.setFixedSize(28, 22)
            btn.setStyleSheet("border: none; color: #999; font-size: 14px;")
            tb_layout.addWidget(btn)
        tb_layout.addStretch()
        
        # 4. 底部时间轴
        timeline_group = QWidget()
        tg_layout = QVBoxLayout(timeline_group)
        tg_layout.setContentsMargins(0,0,0,0)
        tg_layout.setSpacing(0)
        
        # 标尺区域
        ruler_area = QWidget()
        ruler_area.setFixedHeight(25)
        r_layout = QHBoxLayout(ruler_area)
        r_layout.setContentsMargins(0,0,0,0)
        r_layout.setSpacing(0)
        # 左侧空出给Header
        spacer = QWidget()
        spacer.setFixedSize(120, 25)
        spacer.setStyleSheet(f"background: {style.Theme.BG_PANEL.name()}; border-right: 1px solid black;")
        r_layout.addWidget(spacer)
        self.ruler = timeline.TimelineRuler()  # 保存引用
        r_layout.addWidget(self.ruler)
        
        # 轨道区域 (ScrollArea)
        track_area = QScrollArea()
        track_area.setWidgetResizable(True)
        track_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        track_area.setStyleSheet(f"""
            QScrollArea {{ border: none; background: {style.Theme.BG_PANEL.name()}; }}
            QScrollBar:horizontal {{ height: 10px; background: #121212; }}
            QScrollBar::handle:horizontal {{ background: #444; border-radius: 4px; min-width: 50px; }}
        """)
        
        track_container = QWidget()
        tc_layout = QHBoxLayout(track_container)
        tc_layout.setContentsMargins(0,0,0,0)
        tc_layout.setSpacing(0)
        
        # 左侧 Header 列 (固定)
        headers_col = QVBoxLayout()
        headers_col.setContentsMargins(0,0,0,0)
        headers_col.setSpacing(0)
        headers_col.addWidget(timeline.TimelineTrackHeader("V1", "v"))
        headers_col.addWidget(timeline.TimelineTrackHeader("V2", "v"))
        headers_col.addWidget(timeline.TimelineTrackHeader("A1", "a"))
        headers_col.addWidget(timeline.TimelineTrackHeader("A2", "a"))
        headers_col.addStretch()
        
        header_widget = QWidget()
        header_widget.setLayout(headers_col)
        header_widget.setFixedWidth(120)
        header_widget.setFixedHeight(200)  # 固定高度
        
        # 右侧内容 (可滚动)
        self.timeline_content = timeline.TimelineContent()
        self.timeline_content.setFixedHeight(200)  # 固定高度
        
        # 创建内容滚动区域
        content_scroll = QScrollArea()
        content_scroll.setWidget(self.timeline_content)
        content_scroll.setWidgetResizable(True)
        content_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        content_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content_scroll.setStyleSheet(f"""
            QScrollArea {{ border: none; background: {style.Theme.BG_PANEL.name()}; }}
            QScrollBar:horizontal {{ height: 10px; background: #121212; }}
            QScrollBar::handle:horizontal {{ background: #444; border-radius: 4px; min-width: 50px; }}
        """)
        
        tc_layout.addWidget(header_widget)
        tc_layout.addWidget(content_scroll)
        
        track_area.setWidget(track_container)
        
        tg_layout.addWidget(ruler_area)
        tg_layout.addWidget(track_area)
        
        # 组装主界面
        main_splitter = QSplitter(Qt.Vertical)
        main_splitter.setHandleWidth(2)
        main_splitter.setStyleSheet("QSplitter::handle { background: #121212; }")
        main_splitter.addWidget(top_splitter)
        main_splitter.addWidget(toolbar)
        main_splitter.addWidget(timeline_group)
        # 上下1:1布局
        main_splitter.setStretchFactor(0, 1) # 上半部分 50%
        main_splitter.setStretchFactor(2, 1) # 时间轴 50%
        
        self.layout.addWidget(main_splitter)

        # 绑定窗口拖拽逻辑 (借用标题栏)
        self.title_bar.mousePressEvent = self.win_mousePress
        self.title_bar.mouseMoveEvent = self.win_mouseMove
        self.title_bar.mouseReleaseEvent = self.win_mouseRelease
        
        # 窗口大小调整逻辑初始化
        self.drag_pos = None
        self.resize_margin = 8
        self.resize_direction = None
        
        # 安装事件过滤器以捕获鼠标事件
        self.root.installEventFilter(self)
        
        # 窗口动画相关
        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setDuration(200)  # 200毫秒动画
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)  # 平滑缓动

    # --- 工具方法 ---
    def create_panel(self, title):
        frame = QFrame()
        frame.setStyleSheet(f"background: {style.Theme.BG_PANEL.name()};")
        l = QVBoxLayout(frame)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)
        
        header = QLabel(f"  {title}")
        header.setFixedHeight(24)
        header.setStyleSheet(f"background: {style.Theme.BG_HEADER.name()}; color: #aaa; font-weight: bold; font-size: 11px; border-bottom: 1px solid black;")
        l.addWidget(header)
        return frame

    def create_thumb(self, text):
        pix = QPixmap(100, 56)
        pix.fill(QColor("#111"))
        p = QPainter(pix)
        p.setPen(style.Theme.ACCENT)
        p.drawText(pix.rect(), Qt.AlignCenter, text.split('.')[0])
        p.end()
        return pix

    # --- 窗口动画方法 ---
    def toggle_maximized_with_animation(self):
        """带动画的最大化/还原切换"""
        if self.isMaximized():
            # 获取还原后的位置和大小（任务栏上方）
            available_geometry = QApplication.primaryScreen().availableGeometry()
            normal_width = min(1280, available_geometry.width() - 100)
            normal_height = min(800, available_geometry.height() - 100)
            normal_x = available_geometry.x() + (available_geometry.width() - normal_width) // 2
            normal_y = available_geometry.y() + (available_geometry.height() - normal_height) // 2
            
            target_geometry = QRect(normal_x, normal_y, normal_width, normal_height)
            
            # 设置动画
            self.animation.setStartValue(self.geometry())
            self.animation.setEndValue(target_geometry)
            self.animation.finished.connect(lambda: self.showNormal())
            self.animation.start()
        else:
            # 最大化到全屏（考虑任务栏）
            screen_geometry = QApplication.primaryScreen().availableGeometry()
            
            self.animation.setStartValue(self.geometry())
            self.animation.setEndValue(screen_geometry)
            self.animation.finished.connect(lambda: self.showMaximized())
            self.animation.start()

    # --- 窗口移动逻辑 ---
    def win_mousePress(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def win_mouseMove(self, event):
        if self.drag_pos:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def win_mouseRelease(self, event):
        self.drag_pos = None
        
    # --- 窗口大小调整逻辑 ---
    def eventFilter(self, obj, event):
        if obj == self.root:
            if event.type() == event.Type.MouseButtonPress:
                return self.mousePressEvent(event)
            elif event.type() == event.Type.MouseMove:
                return self.mouseMoveEvent(event)
            elif event.type() == event.Type.MouseButtonRelease:
                return self.mouseReleaseEvent(event)
            elif event.type() == event.Type.Enter:
                # 鼠标进入窗口时设置光标
                pos = self.mapFromGlobal(QCursor.pos())
                rect = self.root.rect()
                direction = self.get_resize_direction(pos, rect)
                cursor = self.get_cursor_for_direction(direction)
                self.root.setCursor(cursor)
                return True
        return super().eventFilter(obj, event)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.position().toPoint()
            rect = self.root.rect()
            
            # 检查鼠标是否在边缘区域
            self.resize_direction = self.get_resize_direction(pos, rect)
            if self.resize_direction:
                self.drag_pos = event.globalPosition().toPoint()
                self.old_geometry = self.geometry()
                return True
            else:
                self.resize_direction = None
                
        return super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        rect = self.root.rect()
        
        # 设置鼠标光标
        if not self.resize_direction:
            direction = self.get_resize_direction(pos, rect)
            cursor = self.get_cursor_for_direction(direction)
            self.root.setCursor(cursor)
        else:
            # 执行大小调整
            self.perform_resize(event.globalPosition().toPoint())
            
        # 确保光标正确更新
        QApplication.processEvents()
        return super().mouseMoveEvent(event)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.resize_direction = None
            self.drag_pos = None
            self.root.unsetCursor()
            
        return super().mouseReleaseEvent(event)
    
    def get_resize_direction(self, pos, rect):
        margin = self.resize_margin
        
        # 检查各个边缘
        left = pos.x() <= margin
        right = pos.x() >= rect.width() - margin
        top = pos.y() <= margin
        bottom = pos.y() >= rect.height() - margin
        
        # 确定方向
        if top and left:
            return "top_left"
        elif top and right:
            return "top_right"
        elif bottom and left:
            return "bottom_left"
        elif bottom and right:
            return "bottom_right"
        elif left:
            return "left"
        elif right:
            return "right"
        elif top:
            return "top"
        elif bottom:
            return "bottom"
        else:
            return None
    
    def get_cursor_for_direction(self, direction):
        if direction == "left" or direction == "right":
            return QCursor(Qt.SizeHorCursor)
        elif direction == "top" or direction == "bottom":
            return QCursor(Qt.SizeVerCursor)
        elif direction == "top_left" or direction == "bottom_right":
            return QCursor(Qt.SizeFDiagCursor)
        elif direction == "top_right" or direction == "bottom_left":
            return QCursor(Qt.SizeBDiagCursor)
        else:
            return QCursor(Qt.ArrowCursor)
    
    def perform_resize(self, global_pos):
        if not self.resize_direction or not hasattr(self, 'old_geometry'):
            return
            
        delta = global_pos - self.drag_pos
        old = self.old_geometry
        
        # 根据方向计算新几何
        new_geometry = QRect(old)
        
        if "left" in self.resize_direction:
            new_geometry.setLeft(old.left() + delta.x())
            if new_geometry.width() < self.minimumWidth():
                new_geometry.setLeft(old.right() - self.minimumWidth())
                
        if "right" in self.resize_direction:
            new_geometry.setRight(old.right() + delta.x())
            if new_geometry.width() < self.minimumWidth():
                new_geometry.setRight(old.left() + self.minimumWidth())
                
        if "top" in self.resize_direction:
            new_geometry.setTop(old.top() + delta.y())
            if new_geometry.height() < self.minimumHeight():
                new_geometry.setTop(old.bottom() - self.minimumHeight())
                
        if "bottom" in self.resize_direction:
            new_geometry.setBottom(old.bottom() + delta.y())
            if new_geometry.height() < self.minimumHeight():
                new_geometry.setBottom(old.top() + self.minimumHeight())
        
        # 设置新大小
        self.setGeometry(new_geometry)

def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 12))  # 使用更大的字体大小以提升可读性
    
    # 全局高级UI样式
    app.setStyleSheet("""
        /* 滚动条 */
        QScrollBar:vertical { width: 10px; background: #0d0d0d; }
        QScrollBar::handle:vertical { background: #444444; border-radius: 5px; min-height: 20px; }
        QScrollBar:horizontal { height: 10px; background: #0d0d0d; }
        QScrollBar::handle:horizontal { background: #444444; border-radius: 5px; min-width: 20px; }
        QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }
        
        /* 按钮 */
        QPushButton {
            background-color: #252525;
            color: #cccccc;
            border: 1px solid #333333;
            border-radius: 4px;
            padding: 6px 12px;
            font-size: 12px;
        }
        QPushButton:hover {
            background-color: #404040;
            border-color: #444444;
        }
        QPushButton:pressed {
            background-color: #1a1a1a;
        }
        
        /* 标签 */
        QLabel {
            color: #cccccc;
            font-size: 12px;
        }
        
        /* 输入框 */
        QLineEdit, QTextEdit {
            background-color: #1a1a1a;
            color: #ffffff;
            border: 1px solid #333333;
            border-radius: 4px;
            padding: 4px 8px;
            selection-background-color: #e38a44;
        }
        
        /* 分割器 */
        QSplitter::handle {
            background-color: #333333;
        }
        
        /* 工具栏 */
        QToolBar {
            background-color: #252525;
            border: none;
        }
        
        /* 菜单 */
        QMenu {
            background-color: #1a1a1a;
            color: #cccccc;
            border: 1px solid #333333;
        }
        QMenu::item:selected {
            background-color: #404040;
        }
    """)
    
    window = NeuroDavinciPro()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()