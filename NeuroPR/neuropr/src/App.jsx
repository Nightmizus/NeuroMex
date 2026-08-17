import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactFlow, { Background, applyNodeChanges, applyEdgeChanges, addEdge } from 'reactflow';
import 'reactflow/dist/style.css';

// 重置样式，确保没有外部样式影响
import './index.css';

const initialNodes = [
  {
    id: '1',
    type: 'input',
    data: { label: '📂 素材箱输入' },
    position: { x: 50, y: 100 },
    draggable: true,
    style: {
      width: '80px',
      height: '60px',
      fontSize: '9px',
      padding: '4px',
      borderRadius: '8px',
      textAlign: 'center',
      color: '#fff',
      backgroundColor: '#333',
      border: '1px solid #555',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    },
    sourcePosition: 'right',
    targetPosition: 'left',
    sourceHandle: 'a',
    targetHandle: 'b',
  },
  {
    id: '2',
    data: { label: '⚡ AI 智能剪辑' },
    position: { x: 200, y: 100 },
    draggable: true,
    style: {
      width: '80px',
      height: '60px',
      fontSize: '9px',
      padding: '4px',
      borderRadius: '8px',
      textAlign: 'center',
      color: '#fff',
      backgroundColor: '#004466',
      border: '1px solid #00d8ff',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    },
    sourcePosition: 'right',
    targetPosition: 'left',
    // 确保默认节点也显示连接点
    type: 'default',
    sourceHandle: 'c',
    targetHandle: 'd',
  },
  {
    id: '3',
    type: 'output',
    data: { label: '🎬 输出序列' },
    position: { x: 350, y: 100 },
    draggable: true,
    style: {
      width: '80px',
      height: '60px',
      fontSize: '9px',
      padding: '4px',
      borderRadius: '8px',
      textAlign: 'center',
      color: '#fff',
      backgroundColor: '#333',
      border: '1px solid #555',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    },
    sourcePosition: 'right',
    targetPosition: 'left',
    sourceHandle: 'e',
    targetHandle: 'f',
  },
];

const initialEdges = [
  // 默认不连接任何线，让用户手动连接
];

export default function App() {
  // 状态管理
  const [isExpanded, setIsExpanded] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [time, setTime] = useState(30);
  const [isAutoMode, setIsAutoMode] = useState(true);
  const [nodes, setNodes] = useState(initialNodes);
  const [edges, setEdges] = useState(initialEdges);
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const textareaRef = useRef(null);

  // 处理节点变化
  const onNodesChange = useCallback(
    (changes) => {
      // 处理节点拖动时的自动吸附
      const updatedChanges = changes.map(change => {
        if (change.type === 'position' && change.position) {
          const nodeId = change.id;
          const node = nodes.find(n => n.id === nodeId);
          if (!node) return change;
          
          // 检查节点是否有连线
          const hasConnections = edges.some(edge => edge.source === nodeId || edge.target === nodeId);
          
          // 如果有连线，不进行吸附处理
          if (hasConnections) {
            return change;
          }
          
          const { x, y } = change.position;
          const nodeWidth = parseInt(node.style.width) || 80;
          const nodeHeight = parseInt(node.style.height) || 60;
          
          // 检查与其他节点的对齐情况
          let newX = x;
          let newY = y;
          
          // 吸附阈值（像素）- 设置为较大的值，更容易触发吸附
          const snapThreshold = 15;
          
          // 检查与其他节点的对齐
          nodes.forEach(otherNode => {
            if (otherNode.id === nodeId) return;
            
            const otherX = otherNode.position.x;
            const otherY = otherNode.position.y;
            const otherWidth = parseInt(otherNode.style.width) || 80;
            const otherHeight = parseInt(otherNode.style.height) || 60;
            
            // 检查水平方向是否有重叠
            const horizontalOverlap = (x < otherX + otherWidth) && (x + nodeWidth > otherX);
            
            // 只有在水平方向有重叠时才进行垂直对齐
            if (horizontalOverlap) {
              // 检查上边缘对齐到其他节点的下边缘
              if (Math.abs(y - (otherY + otherHeight)) < snapThreshold) {
                newY = otherY + otherHeight;
              }
              
              // 检查下边缘对齐到其他节点的上边缘
              if (Math.abs((y + nodeHeight) - otherY) < snapThreshold) {
                newY = otherY - nodeHeight;
              }
              
              // 检查垂直居中对齐
              if (Math.abs((y + nodeHeight/2) - (otherY + otherHeight/2)) < snapThreshold) {
                newY = otherY + otherHeight/2 - nodeHeight/2;
              }
            }
            
            // 移除水平方向的自动吸附，只保留垂直方向
            // 这样节点可以在水平方向自由移动
          });
          
          return { ...change, position: { x: newX, y: newY } };
        }
        return change;
      });
      
      setNodes((nds) => applyNodeChanges(updatedChanges, nds));
    },
    [nodes, edges]
  );

  // 处理边变化
  const onEdgesChange = useCallback(
    (changes) => {
      setEdges((eds) => applyEdgeChanges(changes, eds));
    },
    []
  );

  // 处理新连接
  const onConnect = useCallback(
    (connection) => {
      // 检查源节点是否已经有输出连接
      const sourceHasConnection = edges.some(edge => edge.source === connection.source);
      // 检查目标节点是否已经有输入连接
      const targetHasConnection = edges.some(edge => edge.target === connection.target);
      
      let newEdges = [...edges];
      
      // 如果源节点已有连接，删除之前的连接
      if (sourceHasConnection) {
        newEdges = newEdges.filter(edge => edge.source !== connection.source);
      }
      
      // 如果目标节点已有连接，删除之前的连接
      if (targetHasConnection) {
        newEdges = newEdges.filter(edge => edge.target !== connection.target);
      }
      
      // 添加新连接
      newEdges = addEdge({
        ...connection,
        type: 'bezier', // 使用贝塞尔曲线
        style: { stroke: '#777', strokeWidth: 2 },
        animated: true,
      }, newEdges);
      
      setEdges(newEdges);
    },
    [edges]
  );

  // 自动调整文本框高度
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [prompt, isExpanded]);

  // 时间滑块处理
  const handleTimeChange = (e) => {
    setTime(parseInt(e.target.value));
  };

  // 执行生成按钮点击
  const handleExecute = () => {
    console.log('执行生成:', { prompt, time, isAutoMode });
    // 这里可以添加实际的生成逻辑
  };

  return (
    <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column', background: '#1e1e1e', position: 'relative' }}>
      {/* --- 左上角菜单 --- */}
      <div style={{ 
        position: 'fixed', 
        top: '10px', 
        left: '10px', 
        zIndex: 2000, // 高于卡片
      }}>
        {/* 菜单按钮 */}
        <button
          onClick={() => setIsMenuOpen(!isMenuOpen)}
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '50%',
            border: 'none',
            background: 'rgba(255, 255, 255, 0.2)',
            color: '#fff',
            fontSize: '18px',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transition: 'all 0.3s ease',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.3)',
          }}
        >
          ☰
        </button>
        
        {/* 展开菜单 */}
        {isMenuOpen && (
          <div style={{
            position: 'absolute',
            top: '46px',
            left: '0',
            background: 'rgba(50, 50, 50, 0.95)',
            backdropFilter: 'blur(15px) saturate(180%)',
            WebkitBackdropFilter: 'blur(15px) saturate(180%)',
            borderRadius: '8px',
            border: '1px solid rgba(255, 255, 255, 0.18)',
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.37)',
            padding: '10px',
            minWidth: '150px',
            zIndex: 2000,
          }}>
            {/* 调试按钮 */}
            <button
              onClick={() => console.log('调试按钮点击')}
              style={{
                width: '100%',
                padding: '8px 12px',
                marginBottom: '8px',
                borderRadius: '4px',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                textAlign: 'left',
              }}
            >
              调试
            </button>
            
            {/* 四个功能按钮 */}
            <button
              onClick={() => console.log('roughsubmit 点击')}
              style={{
                width: '100%',
                padding: '8px 12px',
                marginBottom: '8px',
                borderRadius: '4px',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                textAlign: 'left',
              }}
            >
              roughsubmit
            </button>
            
            <button
              onClick={() => console.log('roughretrieve 点击')}
              style={{
                width: '100%',
                padding: '8px 12px',
                marginBottom: '8px',
                borderRadius: '4px',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                textAlign: 'left',
              }}
            >
              roughretrieve
            </button>
            
            <button
              onClick={() => console.log('finalsubmit 点击')}
              style={{
                width: '100%',
                padding: '8px 12px',
                marginBottom: '8px',
                borderRadius: '4px',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                textAlign: 'left',
              }}
            >
              finalsubmit
            </button>
            
            <button
              onClick={() => console.log('finalretrieve 点击')}
              style={{
                width: '100%',
                padding: '8px 12px',
                borderRadius: '4px',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                textAlign: 'left',
              }}
            >
              finalretrieve
            </button>
          </div>
        )}
      </div>
      
      {/* --- 上部分：极简节点图 --- */}
      <div style={{ 
        width: '100%', 
        height: '100%', 
        position: 'relative',
        display: isAutoMode ? 'block' : 'none',
        transition: 'all 0.3s ease'
      }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          fitView
          attributionPosition="bottom-right"
          zoomOnScroll={false}
          panOnScroll={true}
          nodesConnectable={true}
          nodesDraggable={true}
          elementsSelectable={true}
          selectNodesOnDrag={true}
          connectionMode="loose"
        >
          <Background color="#333" gap={20} size={1} />
        </ReactFlow>
      </div>
      
      {/* --- 悬浮胶囊形输入区 --- */}
      <div style={{ 
        position: 'fixed', 
        bottom: '10px', 
        left: '10px', 
        right: '10px',
        width: 'calc(100% - 20px)',
        maxWidth: 'calc(100% - 20px)',
        minHeight: '60px',
        background: isAutoMode ? 
          'rgba(80, 20, 150, 0.5)' : 
          'rgba(10, 80, 200, 0.5)',
        backdropFilter: 'blur(15px) saturate(180%)',
        WebkitBackdropFilter: 'blur(15px) saturate(180%)',
        borderRadius: '30px',
        border: '1px solid rgba(255, 255, 255, 0.18)',
        boxShadow: '0 8px 32px rgba(0, 0, 0, 0.37)',
        display: 'flex',
        flexDirection: 'column',
        padding: '10px 15px',
        transition: 'all 0.4s ease',
        zIndex: 1000,
      }}>
          {/* 输入区域 */}
          <div style={{ 
            display: 'flex', 
            alignItems: 'flex-end', 
            gap: '10px',
            marginBottom: '10px',
          }}>
            {/* 展开/收回按钮 */}
            <button
              onClick={() => setIsExpanded(!isExpanded)}
              style={{
                width: '36px',
                height: '36px',
                borderRadius: '50%',
                border: 'none',
                background: 'rgba(255, 255, 255, 0.1)',
                color: '#fff',
                fontSize: '16px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'all 0.2s ease',
                marginRight: '5px',
              }}
            >
              {isExpanded ? '▼' : '▲'}
            </button>
            
            {/* 文本输入区 */}
            <textarea
              ref={textareaRef}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="请输入AI指令..."
              style={{
                flex: 1,
                minHeight: isExpanded ? '120px' : '36px',
                maxHeight: isExpanded ? '300px' : '36px',
                background: 'transparent',
                border: 'none',
                color: '#fff',
                fontSize: '14px',
                resize: 'none',
                outline: 'none',
                overflow: isExpanded ? 'auto' : 'hidden',
                padding: '8px 10px',
                borderRadius: '18px',
                transition: 'all 0.3s ease',
                lineHeight: '1.5',
              }}
            />
          </div>
          
          {/* 底部控制区 */}
          <div style={{ 
            display: 'flex', 
            justifyContent: 'space-between', 
            alignItems: 'center',
            gap: '10px',
          }}>
            {/* 辅助/自动模式开关 */}
            <div style={{ 
              display: 'flex', 
              alignItems: 'center', 
              gap: '8px',
              fontSize: '12px',
              color: '#ccc',
            }}>
              <span>辅助</span>
              <label style={{
                position: 'relative',
                display: 'inline-block',
                width: '40px',
                height: '20px',
              }}>
                <input
                  type="checkbox"
                  checked={isAutoMode}
                  onChange={(e) => setIsAutoMode(e.target.checked)}
                  style={{
                    opacity: 0,
                    width: 0,
                    height: 0,
                  }}
                />
                <span style={{
                  position: 'absolute',
                  cursor: 'pointer',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  background: isAutoMode ? 'rgba(138, 43, 226, 0.3)' : 'rgba(30, 144, 255, 0.3)',
                  transition: '.4s',
                  borderRadius: '20px',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}></span>
                <span style={{
                  position: 'absolute',
                  content: "",
                  height: '14px',
                  width: '14px',
                  left: '3px',
                  bottom: '3px',
                  background: '#fff',
                  transition: '.4s',
                  borderRadius: '50%',
                  transform: isAutoMode ? 'translateX(20px)' : 'translateX(0)',
                }}></span>
              </label>
              <span>自动</span>
            </div>
            
            {/* 时间控制区 - 仅在自动模式下显示 */}
            {isAutoMode && (
              <div style={{ 
                display: 'flex', 
                alignItems: 'center', 
                gap: '10px',
                fontSize: '12px',
                color: '#ccc',
              }}>
                {/* 时间滑块 */}
                <input
                  type="range"
                  min="0"
                  max="600"
                  step="10"
                  value={time}
                  onChange={handleTimeChange}
                  style={{
                    width: '100px',
                    height: '4px',
                    background: 'rgba(255, 255, 255, 0.2)',
                    borderRadius: '2px',
                    outline: 'none',
                    appearance: 'none',
                  }}
                />
                
                {/* 时间显示 */}
                <div style={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '5px',
                }}>
                  <span>时间：</span>
                  <input
                    type="number"
                    value={time}
                    onChange={(e) => setTime(parseInt(e.target.value) || 0)}
                    min="0"
                    max="600"
                    step="10"
                    className="no-spinner"
                    style={{
                      width: '50px',
                      height: '32px',
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      borderRadius: '16px',
                      color: '#fff',
                      fontSize: '14px',
                      textAlign: 'center',
                      outline: 'none',
                    }}
                  />
                  <span>秒</span>
                </div>
              </div>
            )}
            
            {/* 执行生成按钮 */}
            <button
              onClick={handleExecute}
              style={{
                width: '36px',
                height: '36px',
                borderRadius: '50%',
                border: 'none',
                background: '#ffffff',
                color: '#1e1e1e',
                fontSize: '16px',
                cursor: 'pointer',
                transition: 'all 0.3s ease',
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.2)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              ➤
            </button>
          </div>
        </div>
    </div>
  );
}