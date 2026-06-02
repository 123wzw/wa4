# Live2D 模型目录

将您的Live2D模型文件放置在此目录下。

## 模型结构

建议的模型目录结构：
```
live2d/models/
└── your-model-name/
    ├── model.model3.json
    ├── model.model3 (二进制文件)
    ├── physics.json
    ├── pose.json
    ├── expressions/
    │   ├── happy.exp.json
    │   ├── sad.exp.json
    │   └── surprised.exp.json
    └── textures/
        └── texture_00.png
```

## 支持的格式
- Cubism 3.0 (.model3.json)
- Cubism 4.0 (.model3.json)

## 表情映射
在 [app.js](file:///d:/桌面/wabiaozhu/wa/wa4/frontend/app.js) 中的 `Live2DModelController` 类定义了情绪到表情的映射：
- `positive` → `happy` 表情
- `negative` → `sad` 表情
- `surprise` → `surprised` 表情

## 集成到项目

要集成真实的Live2D模型，需要：
1. 安装 PixiJS 和 Live2D SDK
2. 在 index.html 中添加 Live2D canvas
3. 实现模型加载和渲染循环
4. 将情绪分析结果映射到模型参数