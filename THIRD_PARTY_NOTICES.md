# 第三方组件与素材说明

## Three.js r147

- 文件：`three.r147.min.js`
- 用途：WebGL 3D 水晶球渲染
- 许可：MIT License
- 项目：https://threejs.org/

## MediaPipe Tasks Vision + Gesture Recognizer

- 文件：`hand-fireworks-runtime.js`（随附未修改的运行时与模型资源）
- 用途：摄像头手势识别，触发烟花
- 许可：Apache License 2.0（文件头部保留完整声明）
- 项目：https://github.com/google-ai-edge/mediapipe
- 模型：https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task

## 音乐

本仓库**不包含独立的音乐源文件**。使用者可通过 `crystal_christmas.py` 的命令行参数（`--opening-audio` / `--finale-audio` 等）提供自己的音频文件，生成时会被内嵌进 HTML。若你重新生成时使用了受版权保护的曲目，请自行确认发布权限。

内置歌词文本由使用者提供，仅用于本项目展示。
