from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLabel, QListWidget, QListWidgetItem, QFileDialog,
                               QGridLayout, QScrollArea, QFrame, QApplication)
from PySide6.QtCore import Qt, QSize, QMimeData, QUrl, QPoint, Signal
from PySide6.QtGui import QIcon, QPixmap, QDrag, QPainter, QColor, QPen, QBrush, QImage
import os
import style
from thumbnail_generator import ThumbnailGenerator

class MediaPoolWidget(QWidget):
    file_dropped = Signal(str)  # 文件拖入信号
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.media_files = []  # 存储媒体文件路径
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 顶部工具栏
        toolbar = QFrame()
        toolbar.setFixedHeight(30)
        toolbar.setStyleSheet(f"background: {style.Theme.BG_PANEL.name()}; border-bottom: 1px solid #333;")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(5, 0, 5, 0)
        
        # 导入按钮
        import_btn = QPushButton("📁 Import")
        import_btn.setStyleSheet("""
            QPushButton {
                background: #2a2a2a;
                color: #ccc;
                border: 1px solid #444;
                padding: 3px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background: #333;
                border-color: #555;
            }
        """)
        import_btn.clicked.connect(self.import_media)
        toolbar_layout.addWidget(import_btn)
        toolbar_layout.addStretch()
        
        # 文件计数
        self.file_count_label = QLabel("0 files")
        self.file_count_label.setStyleSheet("color: #888; font-size: 11px;")
        toolbar_layout.addWidget(self.file_count_label)
        
        layout.addWidget(toolbar)
        
        # 媒体网格区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet(f"""
            QScrollArea {{
                background: {style.Theme.BG_DARKER.name()};
                border: none;
            }}
            QScrollBar:vertical {{
                width: 8px;
                background: #1a1a1a;
            }}
            QScrollBar::handle:vertical {{
                background: #444;
                border-radius: 4px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: #555;
            }}
        """)
        
        # 网格容器
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(10)
        self.grid_layout.setContentsMargins(10, 10, 10, 10)
        self.grid_layout.setAlignment(Qt.AlignLeft | Qt.AlignTop)  # 从左上开始排列
        
        scroll_area.setWidget(self.grid_widget)
        layout.addWidget(scroll_area)
        
        # 设置拖放
        self.setAcceptDrops(True)
        
    def import_media(self):
        """导入媒体文件"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Import Media Files",
            "",
            "Video Files (*.mp4 *.avi *.mov *.mkv *.flv);;Audio Files (*.mp3 *.wav *.aac);;All Files (*.*)"
        )
        
        for file_path in files:
            if file_path not in self.media_files:
                self.add_media_file(file_path)
                
    def add_media_file(self, file_path):
        """添加媒体文件到网格"""
        self.media_files.append(file_path)
        
        # 创建媒体项
        media_item = MediaItem(file_path, self)
        media_item.item_clicked.connect(self.on_item_clicked)
        
        # 计算网格位置 - 改为横向排列
        items_per_row = 4  # 每行4个元素
        index = len(self.media_files) - 1
        row = index // items_per_row
        col = index % items_per_row
        
        self.grid_layout.addWidget(media_item, row, col)
        self.update_file_count()
        
    def on_item_clicked(self, file_path):
        """媒体项被点击"""
        print(f"Media item clicked: {file_path}")
        
    def update_file_count(self):
        """更新文件计数"""
        self.file_count_label.setText(f"{len(self.media_files)} files")
        
    def dragEnterEvent(self, event):
        """拖入事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
            
    def dragMoveEvent(self, event):
        """拖放移动事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
            
    def dropEvent(self, event):
        """放下事件"""
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        for file_path in files:
            if os.path.isfile(file_path):
                # 检查文件类型
                ext = os.path.splitext(file_path)[1].lower()
                if ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.mp3', '.wav', '.aac']:
                    if file_path not in self.media_files:
                        self.add_media_file(file_path)
                        
        event.acceptProposedAction()

class MediaItem(QFrame):
    item_clicked = Signal(str)  # 项目点击信号
    item_drag_started = Signal(str)  # 拖拽开始信号
    
    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.setup_ui()
        
    def setup_ui(self):
        self.setFixedSize(120, 90)
        self.setStyleSheet("""
            MediaItem {
                background: #2a2a2a;
                border: 1px solid #444;
                border-radius: 4px;
            }
            MediaItem:hover {
                background: #333;
                border-color: #666;
            }
            MediaItem:selected {
                border-color: #5a8cba;
                background: #2a3a4a;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(2)
        
        # 缩略图区域
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(110, 62)
        self.thumb_label.setStyleSheet("background: #111; border-radius: 2px;")
        self.thumb_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.thumb_label)
        
        # 文件名标签
        name_label = QLabel(self.file_name)
        name_label.setStyleSheet("color: #ccc; font-size: 9px;")
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(True)
        layout.addWidget(name_label)
        
        # 生成缩略图
        self.generate_thumbnail()
        
    def generate_thumbnail(self):
        """生成视频缩略图"""
        try:
            # 使用缩略图生成器
            pixmap = ThumbnailGenerator.generate_thumbnail(self.file_path)
            
            if pixmap and not pixmap.isNull():
                self.thumb_label.setPixmap(pixmap)
            else:
                # 如果生成失败，使用默认图标
                self.use_default_icon()
                
        except Exception as e:
            print(f"Error generating thumbnail for {self.file_path}: {e}")
            self.use_default_icon()
            
    def use_default_icon(self):
        """使用默认图标"""
        ext = os.path.splitext(self.file_path)[1].lower()
        
        if ext in ['.mp3', '.wav', '.aac']:
            icon = "🎵"
        elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv']:
            icon = "📹"
        else:
            icon = "📁"
            
        self.thumb_label.setText(icon)
        font = self.thumb_label.font()
        font.setPointSize(24)
        self.thumb_label.setFont(font)
            
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self.drag_start_position = event.pos()
            
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 开始拖拽"""
        if not (event.buttons() & Qt.LeftButton):
            return
            
        if (event.pos() - self.drag_start_position).manhattanLength() < QApplication.startDragDistance():
            return
            
        # 开始拖拽
        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setText(self.file_path)
        drag.setMimeData(mime_data)
        
        # 创建拖拽图像
        pixmap = QPixmap(self.size())
        self.render(pixmap)
        drag.setPixmap(pixmap)
        drag.setHotSpot(event.pos())
        
        self.item_drag_started.emit(self.file_path)
        drag.exec_(Qt.CopyAction)
        
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.item_clicked.emit(self.file_path)