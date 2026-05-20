<div align="center">

# 🔍 VideoLens

**轻量级本地视频智能搜索与摘要分析引擎**
**Lightweight Local Video Intelligent Search & Summary Engine**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-1.0.0-orange.svg)](https://github.com/gitstq/VideoLens)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()

[简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)

---

<p>
<img src="https://img.shields.io/badge/视频格式-MP4/MKV/AVI/WebM/MOV/FLV/WMV-blueviolet" alt="Formats">
<img src="https://img.shields.io/badge/GPU依赖-零依赖✅-success" alt="No GPU">
<img src="https://img.shields.io/badge/数据库-SQLite-ff69b4" alt="SQLite">
<img src="https://img.shields.io/badge/全文搜索-FTS5-9cf" alt="FTS5">
</p>

</div>

---

## 简体中文

### 🎉 项目介绍

VideoLens 是一款**纯Python实现**的本地视频智能搜索与摘要分析引擎。它可以帮助你快速索引、搜索和分析本地视频文件，无需任何GPU依赖，完全在CPU上运行。

**灵感来源**：在管理大量本地视频文件时，我们经常需要快速找到某个视频中的特定内容，但传统文件管理器只能按文件名搜索。VideoLens 通过提取视频元数据、关键帧和OCR文本，构建本地搜索索引，让你能够像搜索文档一样搜索视频内容。

**解决的痛点**：
- ❌ 视频文件多，找特定内容困难
- ❌ 传统搜索只能按文件名，无法搜索视频内容
- ❌ 现有工具依赖GPU或云端API，部署复杂
- ❌ 缺乏轻量级的本地视频内容搜索方案

### ✨ 核心特性

- 🎬 **多格式支持** — 支持 MP4、MKV、AVI、WebM、MOV、FLV、WMV 等7种主流视频格式
- 🔍 **智能元数据提取** — 自动提取视频时长、分辨率、编码格式、帧率、文件大小等详细信息
- 🖼️ **关键帧提取** — 基于场景变化检测，智能提取视频关键帧
- 📝 **OCR文本识别** — 可选集成Tesseract OCR，从视频帧中提取文字内容
- 📊 **时间轴可视化** — 在终端中直观展示视频时间轴和场景分布
- 🗄️ **本地索引数据库** — 使用SQLite + FTS5构建本地全文搜索索引
- 📁 **批量目录扫描** — 递归扫描指定目录，自动发现和索引所有视频文件
- 🔑 **关键词高亮搜索** — 搜索结果中关键词高亮显示，快速定位目标内容
- 🚀 **零GPU依赖** — 纯CPU运行，无需昂贵的GPU硬件
- 💻 **美观终端界面** — 使用Rich库打造现代化终端交互体验

### 🚀 快速开始

#### 环境要求

- **Python** >= 3.8
- **FFmpeg** >= 4.0（系统需安装ffprobe和ffmpeg）
- **操作系统**：Windows / macOS / Linux

#### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/gitstq/VideoLens.git
cd VideoLens

# 2. 安装Python依赖
pip install -r requirements.txt

# 3. （可选）安装为命令行工具
pip install -e .

# 4. 验证安装
video-lens --help
```

#### 安装FFmpeg

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (使用Chocolatey)
choco install ffmpeg
```

### 📖 详细使用指南

#### 索引视频文件

```bash
# 索引单个目录（递归扫描）
video-lens index /path/to/videos --recursive

# 索引单个目录（仅当前层级）
video-lens index /path/to/videos

# 指定数据库路径
video-lens index /path/to/videos --db /custom/path/videos.db
```

#### 搜索视频

```bash
# 关键词搜索
video-lens search "会议记录"

# JSON格式输出
video-lens search "教程" --format json

# 指定数据库搜索
video-lens search "演示" --db /custom/path/videos.db
```

#### 查看视频信息

```bash
# 显示视频详细信息
video-lens info /path/to/video.mp4
```

#### 生成视频摘要

```bash
# 生成摘要并输出到文件
video-lens summary /path/to/video.mp4 --output summary.txt
```

#### 提取关键帧

```bash
# 每5秒提取一帧（默认）
video-lens frames /path/to/video.mp4 --output-dir ./frames

# 每10秒提取一帧
video-lens frames /path/to/video.mp4 --interval 10 --output-dir ./frames
```

#### 时间轴可视化

```bash
# 显示视频时间轴
video-lens timeline /path/to/video.mp4
```

#### 管理索引

```bash
# 列出所有已索引视频
video-lens list

# 清理索引数据库
video-lens clean
```

### 💡 设计思路与迭代规划

#### 设计理念

VideoLens 的核心理念是**让视频搜索像文档搜索一样简单**。我们选择了以下技术栈：

- **Python** — 开发效率高，生态丰富，跨平台兼容性好
- **FFmpeg** — 业界标准的视频处理工具，功能强大且稳定
- **SQLite + FTS5** — 零配置的本地数据库，内置全文搜索能力
- **Rich** — 现代化终端UI库，提供美观的输出体验
- **Click** — 优雅的CLI框架，自动生成帮助文档

#### 后续迭代计划

- [ ] 🎯 集成语音识别（Whisper），提取视频中的语音内容
- [ ] 🎯 支持视频内容标签自动分类
- [ ] 🎯 添加Web UI界面
- [ ] 🎯 支持视频缩略图网格预览
- [ ] 🎯 添加视频相似度检测（重复视频发现）
- [ ] 🎯 支持更多视频格式的元数据提取

### 📦 打包与部署指南

本项目为Python CLI工具，无需打包为可执行文件。

```bash
# 安装为可编辑模式（开发推荐）
pip install -e .

# 或直接运行
python -m videolens.cli <command>
```

### 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'feat: 添加某功能'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交Pull Request

**提交规范**：遵循 Angular Commit Convention
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 繁體中文

### 🎉 專案介紹

VideoLens 是一款**純Python實現**的本地影片智慧搜尋與摘要分析引擎。它可以幫助你快速索引、搜尋和分析本地影片檔案，無需任何GPU依賴，完全在CPU上運行。

**靈感來源**：在管理大量本地影片檔案時，我們經常需要快速找到某個影片中的特定內容，但傳統檔案管理器只能按檔案名稱搜尋。VideoLens 透過提取影片元資料、關鍵幀和OCR文字，建構本地搜尋索引，讓你能夠像搜尋文件一樣搜尋影片內容。

**解決的痛點**：
- ❌ 影片檔案多，找特定內容困難
- ❌ 傳統搜尋只能按檔案名稱，無法搜尋影片內容
- ❌ 現有工具依賴GPU或雲端API，部署複雜
- ❌ 缺乏輕量級的本地影片內容搜尋方案

### ✨ 核心特性

- 🎬 **多格式支援** — 支援 MP4、MKV、AVI、WebM、MOV、FLV、WMV 等7種主流影片格式
- 🔍 **智慧元資料提取** — 自動提取影片時長、解析度、編碼格式、幀率、檔案大小等詳細資訊
- 🖼️ **關鍵幀提取** — 基於場景變化偵測，智慧提取影片關鍵幀
- 📝 **OCR文字辨識** — 可選整合Tesseract OCR，從影片幀中提取文字內容
- 📊 **時間軸視覺化** — 在終端中直觀展示影片時間軸和場景分佈
- 🗄️ **本地索引資料庫** — 使用SQLite + FTS5建構本地全文搜尋索引
- 📁 **批次目錄掃描** — 遞迴掃描指定目錄，自動發現和索引所有影片檔案
- 🔑 **關鍵字高亮搜尋** — 搜尋結果中關鍵字高亮顯示，快速定位目標內容
- 🚀 **零GPU依賴** — 純CPU運行，無需昂貴的GPU硬體
- 💻 **美觀終端介面** — 使用Rich庫打造現代化終端互動體驗

### 🚀 快速開始

#### 環境要求

- **Python** >= 3.8
- **FFmpeg** >= 4.0（系統需安裝ffprobe和ffmpeg）
- **作業系統**：Windows / macOS / Linux

#### 安裝步驟

```bash
# 1. 複製倉庫
git clone https://github.com/gitstq/VideoLens.git
cd VideoLens

# 2. 安裝Python依賴
pip install -r requirements.txt

# 3. （可選）安裝為命令列工具
pip install -e .

# 4. 驗證安裝
video-lens --help
```

#### 安裝FFmpeg

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (使用Chocolatey)
choco install ffmpeg
```

### 📖 詳細使用指南

#### 索引影片檔案

```bash
# 索引單個目錄（遞迴掃描）
video-lens index /path/to/videos --recursive

# 索引單個目錄（僅當前層級）
video-lens index /path/to/videos

# 指定資料庫路徑
video-lens index /path/to/videos --db /custom/path/videos.db
```

#### 搜尋影片

```bash
# 關鍵字搜尋
video-lens search "會議記錄"

# JSON格式輸出
video-lens search "教學" --format json

# 指定資料庫搜尋
video-lens search "演示" --db /custom/path/videos.db
```

#### 查看影片資訊

```bash
# 顯示影片詳細資訊
video-lens info /path/to/video.mp4
```

#### 生成影片摘要

```bash
# 生成摘要並輸出到檔案
video-lens summary /path/to/video.mp4 --output summary.txt
```

#### 提取關鍵幀

```bash
# 每5秒提取一幀（預設）
video-lens frames /path/to/video.mp4 --output-dir ./frames

# 每10秒提取一幀
video-lens frames /path/to/video.mp4 --interval 10 --output-dir ./frames
```

#### 時間軸視覺化

```bash
# 顯示影片時間軸
video-lens timeline /path/to/video.mp4
```

#### 管理索引

```bash
# 列出所有已索引影片
video-lens list

# 清理索引資料庫
video-lens clean
```

### 💡 設計思路與迭代規劃

#### 設計理念

VideoLens 的核心理念是**讓影片搜尋像文件搜尋一樣簡單**。我們選擇了以下技術棧：

- **Python** — 開發效率高，生態豐富，跨平台相容性好
- **FFmpeg** — 業界標準的影片處理工具，功能強大且穩定
- **SQLite + FTS5** — 零配置的本地資料庫，內建全文搜尋能力
- **Rich** — 現代化終端UI庫，提供美觀的輸出體驗
- **Click** — 優雅的CLI框架，自動生成說明文件

#### 後續迭代計劃

- [ ] 🎯 整合語音辨識（Whisper），提取影片中的語音內容
- [ ] 🎯 支援影片內容標籤自動分類
- [ ] 🎯 新增Web UI介面
- [ ] 🎯 支援影片縮圖網格預覽
- [ ] 🎯 新增影片相似度偵測（重複影片發現）
- [ ] 🎯 支援更多影片格式的元資料提取

### 📦 打包與部署指南

本專案為Python CLI工具，無需打包為可執行檔案。

```bash
# 安裝為可編輯模式（開發推薦）
pip install -e .

# 或直接運行
python -m videolens.cli <command>
```

### 🤝 貢獻指南

歡迎貢獻程式碼！請遵循以下步驟：

1. Fork 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交變更：`git commit -m 'feat: 新增某功能'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交Pull Request

**提交規範**：遵循 Angular Commit Convention
- `feat:` 新增功能
- `fix:` 修復問題
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具相關

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

### 🎉 About

VideoLens is a **pure Python** local video intelligent search and summary analysis engine. It helps you quickly index, search, and analyze local video files without any GPU dependency, running entirely on CPU.

**Inspiration**: When managing large collections of local video files, we often need to quickly find specific content within a video, but traditional file managers can only search by filename. VideoLens extracts video metadata, keyframes, and OCR text to build a local search index, enabling you to search video content just like searching documents.

**Pain points solved**:
- ❌ Too many video files, hard to find specific content
- ❌ Traditional search only works on filenames, not video content
- ❌ Existing tools require GPU or cloud APIs, complex to deploy
- ❌ Lack of lightweight local video content search solutions

### ✨ Key Features

- 🎬 **Multi-format Support** — Supports 7 major video formats: MP4, MKV, AVI, WebM, MOV, FLV, WMV
- 🔍 **Smart Metadata Extraction** — Automatically extracts video duration, resolution, codec, frame rate, file size and more
- 🖼️ **Keyframe Extraction** — Intelligently extracts video keyframes based on scene change detection
- 📝 **OCR Text Recognition** — Optional Tesseract OCR integration to extract text from video frames
- 📊 **Timeline Visualization** — Intuitive timeline and scene distribution display in terminal
- 🗄️ **Local Index Database** — SQLite + FTS5 powered local full-text search index
- 📁 **Batch Directory Scanning** — Recursively scans directories to discover and index all video files
- 🔑 **Keyword Highlight Search** — Highlights keywords in search results for quick target location
- 🚀 **Zero GPU Dependency** — Runs entirely on CPU, no expensive GPU hardware needed
- 💻 **Beautiful Terminal UI** — Modern terminal interaction experience powered by Rich

### 🚀 Quick Start

#### Prerequisites

- **Python** >= 3.8
- **FFmpeg** >= 4.0 (ffprobe and ffmpeg must be installed on your system)
- **OS**: Windows / macOS / Linux

#### Installation

```bash
# 1. Clone the repository
git clone https://github.com/gitstq/VideoLens.git
cd VideoLens

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. (Optional) Install as a CLI tool
pip install -e .

# 4. Verify installation
video-lens --help
```

#### Install FFmpeg

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (using Chocolatey)
choco install ffmpeg
```

### 📖 Usage Guide

#### Index Video Files

```bash
# Index a directory (recursive scan)
video-lens index /path/to/videos --recursive

# Index a directory (current level only)
video-lens index /path/to/videos

# Specify custom database path
video-lens index /path/to/videos --db /custom/path/videos.db
```

#### Search Videos

```bash
# Keyword search
video-lens search "meeting notes"

# JSON format output
video-lens search "tutorial" --format json

# Search with custom database
video-lens search "demo" --db /custom/path/videos.db
```

#### View Video Info

```bash
# Display detailed video information
video-lens info /path/to/video.mp4
```

#### Generate Video Summary

```bash
# Generate summary and save to file
video-lens summary /path/to/video.mp4 --output summary.txt
```

#### Extract Keyframes

```bash
# Extract one frame every 5 seconds (default)
video-lens frames /path/to/video.mp4 --output-dir ./frames

# Extract one frame every 10 seconds
video-lens frames /path/to/video.mp4 --interval 10 --output-dir ./frames
```

#### Timeline Visualization

```bash
# Display video timeline
video-lens timeline /path/to/video.mp4
```

#### Manage Index

```bash
# List all indexed videos
video-lens list

# Clean index database
video-lens clean
```

### 💡 Design Philosophy & Roadmap

#### Design Philosophy

VideoLens's core philosophy is **making video search as easy as document search**. We chose the following tech stack:

- **Python** — High development efficiency, rich ecosystem, excellent cross-platform compatibility
- **FFmpeg** — Industry-standard video processing tool, powerful and stable
- **SQLite + FTS5** — Zero-configuration local database with built-in full-text search
- **Rich** — Modern terminal UI library for beautiful output experience
- **Click** — Elegant CLI framework with auto-generated help documentation

#### Roadmap

- [ ] 🎯 Integrate speech recognition (Whisper) for extracting audio content from videos
- [ ] 🎯 Automatic video content tagging and classification
- [ ] 🎯 Add Web UI interface
- [ ] 🎯 Video thumbnail grid preview
- [ ] 🎯 Video similarity detection (duplicate video discovery)
- [ ] 🎯 Support metadata extraction for more video formats

### 📦 Packaging & Deployment

This project is a Python CLI tool, no executable packaging needed.

```bash
# Install in editable mode (recommended for development)
pip install -e .

# Or run directly
python -m videolens.cli <command>
```

### 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'feat: add some feature'`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a Pull Request

**Commit Convention**: Follow Angular Commit Convention
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling related

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

**Made with ❤️ by [gitstq](https://github.com/gitstq)**

**⭐ If you find this project helpful, please give it a star! ⭐**

</div>
