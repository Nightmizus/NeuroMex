import os
from PySide6.QtGui import QPixmap, QImage, QColor, QPainter, QFont
from PySide6.QtCore import Qt
import subprocess
import tempfile

class ThumbnailGenerator:
    """视频缩略图生成器"""
    
    @staticmethod
    def generate_thumbnail(video_path, target_width=110, target_height=62):
        """生成视频缩略图"""
        try:
            # 使用ffmpeg提取第一帧
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                temp_path = temp_file.name
                
            # 构建ffmpeg命令
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-ss', '00:00:00.1',  # 从第0.1秒开始
                '-vframes', '1',       # 只提取一帧
                '-vf', f'scale={target_width}:{target_height}:force_original_aspect_ratio=decrease',
                '-y',                  # 覆盖输出文件
                temp_path
            ]
            
            # 执行命令
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0 and os.path.exists(temp_path):
                # 加载生成的缩略图
                pixmap = QPixmap(temp_path)
                
                # 清理临时文件
                try:
                    os.remove(temp_path)
                except:
                    pass
                    
                return pixmap
            else:
                # 如果ffmpeg失败，返回默认图标
                return ThumbnailGenerator.get_default_icon(video_path)
                
        except Exception as e:
            print(f"Thumbnail generation error: {e}")
            return ThumbnailGenerator.get_default_icon(video_path)
    
    @staticmethod
    def get_default_icon(file_path):
        """获取默认图标"""
        ext = os.path.splitext(file_path)[1].lower()
        
        # 创建默认图标
        pixmap = QPixmap(110, 62)
        pixmap.fill(QColor("#222"))
        
        # 绘制图标
        from PySide6.QtGui import QPainter, QFont
        painter = QPainter(pixmap)
        painter.setPen(QColor("#ccc"))
        painter.setFont(QFont("Arial", 24))
        
        if ext in ['.mp3', '.wav', '.aac']:
            icon = "🎵"
        elif ext in ['.mp4', '.avi', '.mov', '.mkv', '.flv']:
            icon = "📹"
        else:
            icon = "📁"
            
        painter.drawText(pixmap.rect(), Qt.AlignCenter, icon)
        painter.end()
        
        return pixmap
    
    @staticmethod
    def is_video_file(file_path):
        """检查是否为视频文件"""
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']
        return os.path.splitext(file_path)[1].lower() in video_extensions
    
    @staticmethod
    def is_audio_file(file_path):
        """检查是否为音频文件"""
        audio_extensions = ['.mp3', '.wav', '.aac', '.flac', '.m4a', '.ogg']
        return os.path.splitext(file_path)[1].lower() in audio_extensions