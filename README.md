# 🎯 Real-Time Emotion & Credibility Analyzer

实时分析视频/直播/播客中人物的情绪、微表情和可信度。自动转写字幕，每句话标注情绪状态。

## 功能

- **🖥️ 屏幕区域选择** — 快捷键呼出截图式框选，GPU加速捕获（DXcam）
- **😊 实时情绪分析** — 7种情绪检测 + 面部追踪平滑
- **🔍 可信度评分** — 多维度分析：情绪一致性、微表情矛盾、表情-文本匹配
- **📝 中文实时字幕** — Whisper medium GPU转写，准确率高
- **🎨 深色主题UI** — 透明悬浮面板，逐字字幕动画

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+Shift+Space` | 呼出/关闭区域选择器 |
| `Ctrl+Shift+Q` | 退出程序 |
| `ESC` | 取消区域选择 |

## 安装（Windows）

### 方式1：一键安装
```bat
setup.bat
```

### 方式2：手动安装
```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 运行
```bat
run.bat
```

## 架构

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│ Screen      │────▶│ Face         │────▶│ Emotion        │
│ Capture     │     │ Detection    │     │ Analysis       │
│ (DXcam GPU) │     │ (YuNet 5ms)  │     │ (ONNX/Heuristic)│
└─────────────┘     └──────────────┘     └───────┬────────┘
                                                  │
┌─────────────┐     ┌──────────────┐     ┌───────▼────────┐
│ Audio       │────▶│ Whisper      │     │ Credibility    │
│ Capture     │     │ medium GPU   │     │ Engine         │
│ (WASAPI)    │     │ (中文准确)    │     │ (multimodal)   │
└─────────────┘     └──────┬───────┘     └───────┬────────┘
                           │                     │
                    ┌──────▼─────────────────────▼───────┐
                    │      PyQt5 Overlay UI              │
                    │  ┌──────────┐ ┌──────────┐ ┌─────┐│
                    │  │ Emotions │ │ Credible │ │Subs ││
                    │  │ Bars     │ │ Gauge    │ │Lines││
                    │  └──────────┘ └──────────┘ └─────┘│
                    └────────────────────────────────────┘
```

## 技术栈

| 组件 | 技术 | 性能 |
|------|------|------|
| 屏幕捕获 | DXcam (GPU) | ~239 FPS |
| 人脸检测 | YuNet (OpenCV) | ~5ms/帧 |
| 情绪分析 | ONNX + Heuristic | <1ms/帧 |
| 语音转写 | Whisper medium (CUDA) | 实时 |
| 音频捕获 | pyaudiowpatch (WASAPI Loopback) | 系统音频 |
| UI覆盖层 | PyQt5 | 透明悬浮窗 |
| 全局热键 | pynput | 无需管理员 |

## 项目结构

```
emotion-detector/
├── main.py              # 主程序入口
├── config.py            # 配置参数
├── screencap.py         # 屏幕捕获 (DXcam/mss)
├── face_detect.py       # 人脸检测 (YuNet/DNN)
├── emotion.py           # 情绪分析
├── audio.py             # 音频捕获+转写
├── subtitle_manager.py  # 字幕管理
├── subtitle_line.py     # 字幕渲染组件
├── credibility.py       # 可信度引擎
├── overlay.py           # PyQt5 UI覆盖层
├── hotkeys.py           # 全局热键
├── models/              # 模型文件
├── setup.bat            # 一键安装
├── run.bat              # 一键启动
└── requirements.txt     # Python依赖
```

## License

MIT
