# Live2D 情绪分析桌面应用

一个基于 Electron + FastAPI 的实时弹幕情绪分析桌面应用，内置 BERT 模型进行文本情绪分类，并驱动 Live2D 模型做出相应表情动作。

## ✨ 功能特性

- **实时情绪分析**: 基于 DistilBERT 的三分类（积极/消极/惊讶）情绪识别
- **低延迟 WebSocket**: 30ms 以内的端到端延迟优化
- **Live2D 驱动**: 情绪到表情动作的实时映射
- **桌面应用**: 跨平台 Electron 封装
- **可视化界面**: 实时显示分析结果、置信度、延迟信息

## 🏗️ 项目结构

```
wa4/
├── package.json              # 前端依赖配置
├── start.bat                 # Windows 启动脚本 (批处理)
├── start.ps1                 # Windows 启动脚本 (PowerShell)
├── README.md                 # 项目文档
├── .gitignore                # Git 忽略配置
│
├── frontend/                 # Electron 前端
│   ├── main.js               # Electron 主进程
│   ├── preload.js            # 预加载脚本
│   ├── index.html            # 应用界面
│   └── app.js                # 前端逻辑 & WebSocket
│
├── backend/                  # FastAPI 后端
│   ├── requirements.txt      # Python 依赖
│   ├── main.py               # FastAPI 服务
│   └── emotion_analyzer.py   # BERT 情绪分析模型
│
└── live2d/
    └── models/               # Live2D 模型存放目录
```

## 🚀 快速开始

### 环境要求

- **Node.js**: >= 16.0.0
- **Python**: >= 3.8
- **内存**: >= 4GB (BERT 模型加载需要)

### 方式一：使用启动脚本（推荐）

**Windows 用户**:
```bash
# 双击运行
start.bat

# 或在 PowerShell 中运行
.\start.ps1
```

### 方式二：手动启动

#### 1. 安装依赖

```bash
# 安装前端依赖
npm install

# 安装后端依赖
cd backend
pip install -r requirements.txt
cd ..
```

#### 2. 启动应用

```bash
# 同时启动后端和前端
npm start

# 或分别启动
# 终端 1: 启动后端
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8765

# 终端 2: 启动 Electron
npm run electron
```

## ⚙️ 配置说明

### 后端配置 (`backend/main.py`)

```python
# WebSocket 端口
PORT = 8765

# CORS 配置 (默认允许所有来源)
allow_origins = ["*"]
```

### 前端配置 (`frontend/app.js`)

```javascript
// WebSocket 地址
this.wsUrl = 'ws://localhost:8765/ws';

// 重连配置
this.maxReconnectAttempts = 10;
this.reconnectDelay = 1000; // ms
```

### 情绪分析模型配置 (`backend/emotion_analyzer.py`)

```python
# 使用的预训练模型
model_name = 'distilbert-base-uncased-finetuned-sst-2-english'

# 推理设备 (默认 CPU)
device = torch.device('cpu')  # 可改为 'cuda' 如有 GPU
```

## 📡 API 接口

### WebSocket 接口

**地址**: `ws://localhost:8765/ws`

**请求格式**:
```json
{
  "text": "弹幕内容"
}
```

**响应格式**:
```json
{
  "emotion": "positive",
  "confidence": 0.92,
  "processing_time": 15.5,
  "original_text": "弹幕内容",
  "timestamp": 1234567890.123
}
```

### HTTP 接口

#### 健康检查
```http
GET /health
```

#### 情绪分析 (POST)
```http
POST /analyze
Content-Type: application/json

{
  "text": "弹幕内容"
}
```

## 🎭 情绪映射表

| 情绪类别 | Live2D 表情 | 动画效果 |
|---------|------------|----------|
| positive | happy | 开心眨眼 + 弹跳 |
| negative | sad | 难过表情 + 摇头 |
| surprise | surprised | 惊讶张嘴 + 放大 |

## 📊 延迟优化

为实现 **30ms 内** 的低延迟，采用以下优化策略：

1. **模型优化**:
   - 使用轻量级 DistilBERT (比 BERT 小 40%)
   - 推理时禁用梯度计算 (`torch.no_grad()`)
   - 短文本截断 (max_length=64)

2. **通信优化**:
   - WebSocket 长连接，避免握手开销
   - 本地回环通信，最小化网络延迟
   - JSON 轻量化数据格式

3. **前端优化**:
   - requestAnimationFrame 动画调度
   - 事件防抖/节流处理
   - CSS3 硬件加速动画

## 🎨 集成真实 Live2D 模型

当前版本使用 Emoji 动画作为占位。要集成真实的 Live2D 模型：

1. 将模型文件放入 `live2d/models/` 目录
2. 安装 Live2D SDK 和 PixiJS:
   ```bash
   npm install pixi.js @pixi/live2d
   ```
3. 在 `frontend/app.js` 的 `Live2DModelController` 类中实现模型加载和渲染

## 🔍 测试验证

### 健康检查
```bash
curl http://localhost:8765/health
```

### 情绪分析测试
```bash
curl -X POST http://localhost:8765/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "太棒了！真好看！"}'
```

## 📝 常见问题

**Q: 模型加载很慢？**
- 首次启动会下载预训练模型 (~250MB)，请耐心等待
- 后续启动会使用本地缓存

**Q: WebSocket 连接失败？**
- 确认后端服务已启动
- 检查端口 8765 是否被占用
- 查看控制台错误信息

**Q: 延迟超过 30ms？**
- 首次推理可能较慢（模型预热）
- CPU 性能会影响推理速度
- 可尝试使用 GPU 加速

## 🛠️ 开发调试

```bash
# 仅启动后端进行 API 测试
cd backend
python -m uvicorn main:app --reload

# 访问 API 文档
# http://localhost:8765/docs

# 仅启动 Electron 前端
npm run electron
```

## 📄 许可证

MIT License