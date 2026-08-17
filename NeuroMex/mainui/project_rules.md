# Project Rules for NeuroResolve

## 1. 核心架构 (Architecture)
- **UI 框架**: 必须使用 PySide6。
- **模块化**: 严禁将逻辑写回 main.py。
    - 节点逻辑 -> nodes.py
    - 时间轴逻辑 -> timeline.py
    - 通用 UI 组件 -> components.py
    - 样式/颜色 -> style.py
- **启动**: 只能通过 main.py 启动应用。

## 2. 视觉规范 (Design System)
- **颜色**: 禁止在代码中硬编码 Hex 颜色（如 "#121212"）。
    - 必须使用 `style.Theme.BG_ROOT`，`style.Theme.ACCENT` 等变量。
- **字体**: 默认使用 Segoe UI，字号 9pt。
- **风格**: 保持 "DaVinci Resolve" 风格的扁平化、暗色系设计。

## 3. 编码规范 (Coding Standards)
- **类型提示**: 尽量使用 Type Hinting (e.g., `def func(x: int) -> None:`)。
- **PyQt/PySide**: 
    - 尽量使用 `QGraphicsView` 处理复杂交互（如节点、时间轴轨道）。
    - 尽量使用 `qss` (stylesheets) 处理简单背景和边框。