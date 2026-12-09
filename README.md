# CRYSTAL CHRISTMAS

> GitHub 仓库名：`snowglobe-christmas-tree`

一个可交互的 3D 水晶球圣诞页面：轻触水晶球三次，流星撞碎球壳，粒子重组成圣诞树；可切换冰蓝／粉红主题、燃放烟花，并在歌词触发时收到一封圣诞贺卡。

## 文件说明

| 文件 | 作用 |
|---|---|
| `crystal_christmas.py` | 唯一源码模板，所有视觉与逻辑改动都在这里 |
| `crystal_christmas.html` | 生成好的成品页面，可直接双击打开或部署到 GitHub Pages |
| `three.r147.min.js` | Three.js 本地库，生成 HTML 时内嵌；缺失时页面会回退到 CDN |
| `hand-fireworks-runtime.js` | 本地手势识别运行时（含模型），用于摄像头手势烟花；不上传时该功能自动降级 |
| `requirements.txt` | Python 依赖说明（只用标准库，无 pip 依赖） |
| `THIRD_PARTY_NOTICES.md` | 第三方组件与素材说明 |

音乐文件**不包含在本仓库中**。两段音乐在生成时会被内嵌进 HTML；如果你拿到的是没有音乐的仓库，请用下面的后台方式提供自己的音乐。

## 快速开始

直接打开 `crystal_christmas.html` 即可浏览。手势烟花需要浏览器摄像头权限；用本地 HTTP 服务打开体验更稳定：

```bash
python -m http.server 8000
# 浏览器访问 http://localhost:8000/crystal_christmas.html
```

## 在后台传音乐文件（命令行）

音乐不是在页面上传的，而是在**生成 HTML 时由 Python 脚本读进去并内嵌**。所以换音乐的正确姿势是：准备好自己的音频文件 → 在命令行把它传给脚本 → 重新生成 HTML → 用新生成的 HTML 发布。

### 一步到位的例子

假设你把自己的两段音乐放在脚本旁边（`crystal_christmas.py` 所在目录）：

```bash
python crystal_christmas.py \
  --opening-audio "my_opening.mp3" --opening-start 0 \
  --finale-audio "my_finale.mp3"   --finale-start 30 \
  --no-open
```

执行后脚本会覆盖生成 `crystal_christmas.html`，里面已经内嵌了这两段音乐。双击新生成的 HTML 即可听到。

### 参数说明

| 参数 | 含义 | 默认值 |
|---|---|---|
| `--opening-audio 文件` | 水晶球观赏阶段循环播放的音乐 | `《圣诞快乐，劳伦斯先生》_爱给网_aigei_com.mp3` |
| `--opening-start 秒数` | 开场音乐从文件的第几秒开始播放 | `0` |
| `--finale-audio 文件` | 打碎水晶球后播放的终曲 | `Christmas+List-Anson+Seabra.mp3` |
| `--finale-start 秒数` | 终曲从文件的第几秒开始播放 | `44` |
| `--output 文件名` | 输出的 HTML 文件名 | `crystal_christmas.html` |
| `--title 标题` | 页面标题 | `CRYSTAL CHRISTMAS` |
| `--no-open` | 生成后不自动打开浏览器 | 不传会自动打开 |

说明：

- **文件路径**：可以写绝对路径，也可以写相对 `crystal_christmas.py` 所在目录的路径；带空格的路径要用引号包起来。
- **开始时间**：这两个秒数会写进生成的页面，页面加载／切歌时自动跳到该位置。比如终曲想从副歌开始，就把 `--finale-start` 设成副歌的秒数。
- **音频格式**：用浏览器支持的格式（mp3 最稳）。脚本只做 Base64 内嵌，不转码。
- **只换一首**：两个参数都是可选的，只传一个就只替换那一段，另一段沿用默认。
- **文件找不到**：脚本会打印提示并生成没有该段音乐的 HTML（页面仍可打开），请检查文件名和路径后重新生成。
- **不用装任何东西**：脚本只用 Python 标准库，不需要 `pip install`；Three.js 和手势识别库是随项目附带的 JS 文件。

### 换终曲时的歌词

左侧的中英文歌词时间轴是按原曲《Christmas List》逐句对准的。换成别的终曲后，歌词时间点就不再匹配。处理方式二选一：

- 接受歌词与声音不同步；
- 自己改 `crystal_christmas.py` 里的 `lyricCues` 数组（每项是 `[秒数, 歌词序号]`）和 `audio_source_start` 基准，再重新生成。

## 重新生成（使用默认音乐）

```bash
python crystal_christmas.py --no-open
```

脚本会把 Three.js 和两段音乐内嵌到 HTML 中，所以生成的 HTML 体积较大（约 18 MB）。

## 上传 GitHub 的建议

- 不要提交 `.workbuddy/`（工作记忆）和未使用的 `christmas-audio.mp3`。
- 两首 MP3 是受版权保护的素材；公开仓库请确认授权，或换成自己的音乐。
- 如果只发布成品，可以不上传 MP3 源文件，但建议保留 `crystal_christmas.py` 和 `three.r147.min.js` 以便再生成。
- 仓库根目录建议只放这个项目，避免把父目录里其他工程的改动一起提交。

## 许可

项目自身代码按你选择的许可发布。`three.r147.min.js` 与 `hand-fireworks-runtime.js` 的第三方许可见 `THIRD_PARTY_NOTICES.md`。
