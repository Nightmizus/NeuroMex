from PySide6.QtGui import QColor, QFont

# ==================== 1. 达芬奇专业视觉系统 (Pro Design System) ====================
class Theme:
    # 基础色 - 优化为更现代深色主题
    BG_ROOT       = QColor("#0d0d0d") # 根背景 - 更深的黑色
    BG_PANEL      = QColor("#1a1a1a") # 面板背景 - 柔和灰色
    BG_HEADER     = QColor("#252525") # 顶部/工具栏 - 平滑灰色
    BG_DARKER     = QColor("#111111") # 深坑（如列表背景）
    
    # 边框与分割 - 更柔和的边框
    BORDER_MAIN   = QColor("#333333") # 主分割线 - 替换纯黑
    BORDER_LIGHT  = QColor("#444444") # 模块内分割 - 更亮
    
    # 交互色
    ACCENT        = QColor("#e38a44") # 达芬奇橙 - 保持品牌色
    ACCENT_HOVER  = QColor("#f5a662") # 更亮的橙色悬停
    SELECTION     = QColor("#c0392b") # 选中后的红色 - 更鲜艳
    LINK_COLOR    = QColor("#999999") # 节点连线颜色 - 更亮
    
    # Windows 控件色
    BTN_CLOSE_HOVER = QColor("#ff3b30") # 更亮的关闭按钮悬停色
    BTN_HOVER       = QColor("#404040") # 更柔和的悬停背景
    
    # 字体系统
    FONT_MAIN     = "Segoe UI"
    FONT_MONO     = "Consolas"  # 新增等宽字体
    
    # 字体大小
    FONT_SIZE_SMALL = 10
    FONT_SIZE_NORMAL = 12
    FONT_SIZE_LARGE = 14
    FONT_SIZE_TITLE = 16
    
    # 阴影效果颜色
    SHADOW_COLOR  = QColor(0, 0, 0, 150)  # 半透明黑色阴影