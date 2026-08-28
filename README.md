# 抖音黑白漫画剧情号 · 一键出片工具

> 把你用 ImageGen 生成的「日漫黑白线稿」漫画图，一键合成成 **抖音剧情短视频**。

零依赖（仅标准库 + ffmpeg），网页端拖图填字就能出片，也能用命令行批量跑。支持 **9:16 竖版（抖音主流）** 与 **4:3 横版** 两种比例。

---

## ✨ 特性

- **网页端可视化出片**：上传线稿图 → 填每镜时长/字幕 → 点生成 → 网页直接预览+下载
- **双比例导出**：`9:16 竖版（抖音主流）` 与 `4:3 横版` 一键切换
- **命令行版**：`build_sample.py` 一行命令出整条样片
- **丝滑微动效**：内置我们验证过的「超采样 + lanczos 降采样 + 时间域混合（运动模糊）」组合，**彻底消除黑白线稿 zoompan 抖动**（逐帧 MAD 方差从 27.6 降到 0.18）
- **CI 自动测试**：每次 push/PR 自动 `py_compile` + 端到端出片 + 平滑度校验（见 `.github/workflows/ci.yml`）
- **中文字幕烧入**：粗黑描边白字，自动规避 Windows 中文/冒号路径坑
- **便携**：ffmpeg 自动探测，clone 到任意机器直接跑

---

## 📁 目录结构

```
douyin_manga/
├── README.md
├── .gitignore
├── LICENSE
├── webapp/
│   ├── app.py          # 网页出片服务端（stdlib http.server，零依赖）
│   └── index.html      # 前端页面（浅色主题）
├── cli/
│   ├── build_sample.py # 命令行出片脚本
│   ├── verify_smooth.py# 逐帧抖动质检（量化 MAD 方差）
│   └── smoke_test.py   # 零依赖端到端烟雾测试（CI 与本地验证用）
├── .github/
│   └── workflows/ci.yml# 自动 py_compile + 出片 + 平滑度校验
├── assets/
│   └── frames/         # 11 张示例黑白漫画线稿（demo 输入）
└── docs/
    └── sample_01_script.md  # 样片文案 + 11 镜分镜 + ImageGen prompt
```

---

## 🔧 依赖

- **Python 3.8+**（仅用标准库，无需 `pip install`）
- **ffmpeg**（必须已在 `PATH` 中，本项目靠 `shutil.which("ffmpeg")` 自动探测；找不到会回退到 Windows 的 `WinGet/Links/ffmpeg.exe`，无则报错）

### 安装 ffmpeg（按系统）

| 系统 | 命令 |
|---|---|
| **Windows** | `winget install ffmpeg` 或 `choco install ffmpeg`（也可从 [ffmpeg.org](https://ffmpeg.org/download.html) 下载解压，把 `bin/` 加进 PATH） |
| **macOS** | `brew install ffmpeg` |
| **Ubuntu / Debian** | `sudo apt-get update && sudo apt-get install -y ffmpeg` |
| **Fedora** | `sudo dnf install ffmpeg` |
| **Arch** | `sudo pacman -S ffmpeg` |

验证安装：

```bash
ffmpeg -version   # 能看到版本号即 OK
```

> 提示：本项目**不需要** `pip install` 任何包、不需要 `requirements.txt`（纯标准库）。唯一外部依赖就是系统 `ffmpeg`。

---

## 🚀 快速开始

### 方式一：网页端（推荐）

```bash
cd webapp
python app.py
# 打开 http://localhost:8777
```

1. 点「加载示例样片」可一键载入内置 11 镜 demo
2. 自定义：上传线稿图 → 填每镜时长 + 字幕 → 选「比例 / 推镜幅度 / 帧率」
3. 点「生成视频」→ 看进度 → 网页预览 + 下载

> 竖版出片建议：ImageGen 出图时直接要 **9:16 比例** 的线稿（如 `vertical composition, 9:16`），否则竖版会从横图中裁切中间竖条。

### 方式二：命令行

```bash
cd cli
python build_sample.py
# 产出 -> ../output/sample_01_final.mp4
```

---

## 🎨 黑白漫画线稿出图 Prompt（喂给 ImageGen）

```text
black and white manga style, clean comic line art, no shading,
no gradient, monochrome ink lines, minimalist japanese manga
aesthetic, simple flat background, expressive emotional face,
no color, no watermark
```

关键点：**纯线稿、无阴影、无渐变、无色彩**，靠线条与留白叙事。

---

## 🛡️ 防抖配方（本工具核心技术）

黑白高对比线稿对 `zoompan` 的逐帧双线性重采样极其敏感，会产生肉眼可见的「网格游移」抖动。

**已验证的终杀组合**（见 `webapp/app.py` 的 `build_filter`）：

```text
scale=2560:1920:force_original_aspect_ratio=increase,crop=2560:1920,
zoompan=z='min(zoom+INC,ZOOM)':d=FRAMES:fps=60:x=...:y=...:s=1920x1440,
scale=960:720:flags=lanczos,
tblend=all_mode=average
```

三步压制抖动：

1. **超采样**：先把图放大到 2560×1920 大画布，给 zoompan 充足像素源
2. **lanczos 高质量降采样**：1920→960 用 lanczos，远少于双线性的振铃
3. **时间域混合 `tblend=all_mode=average`**：每帧与上一帧平均 = 运动模糊，既吃掉重采样尖刺、又给出剪辑软件那种顺滑感（**最关键的一环**）

| 方案 | 逐帧 MAD 方差 | 状态 |
|---|---|---|
| 原生 zoompan（旧） | 27.6 | 肉眼可见抖 |
| 超采样 + lanczos | 2.81 | 好 10 倍，仍微喘 |
| **终杀组合** | **0.18** | ✅ 丝滑 |

用 `cli/verify_smooth.py <片段.mp4>` 可量化任意片段的平滑度（零依赖，ffmpeg 导灰度高帧逐帧算 MAD）。

---

## 📝 示例样片

`assets/frames/` 是 11 张黑白漫画线稿，`docs/sample_01_script.md` 是其文案、分镜与 ImageGen prompt。
主题：**反内耗 / 拒绝自我感动式努力**，时长约 85 秒。

---

## 🤖 自动测试（CI）

仓库已配置 GitHub Actions（`.github/workflows/ci.yml`），每次 `push` 到 `main` 或开 `PR` 时自动：

1. 在 Ubuntu 上安装 ffmpeg
2. `python -m py_compile` 校验全部脚本语法
3. 跑 `cli/smoke_test.py`：启动网页服务 → 加载示例 → 渲染 9:16 竖版 → 校验视频体积 + 首镜平滑度
4. 把生成的 `final.mp4` 作为 artifact 上传，方便直接下载查看

本地想自己跑一遍测试：

```bash
python cli/smoke_test.py
```

（确保本机已装 ffmpeg 且 `ffmpeg -version` 可用）

---

## 📄 License

[MIT](LICENSE) © kbd-1-A
