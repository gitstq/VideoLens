"""
VideoLens - 轻量级本地视频智能搜索与摘要分析引擎

VideoLens is a lightweight local video intelligent search and summary analysis engine.
It provides video metadata extraction, keyframe extraction, OCR text extraction,
video summarization, full-text search, batch directory scanning, and timeline visualization.

Usage:
    video-lens index <path> [--recursive] [--db PATH]
    video-lens search <query> [--db PATH] [--format text/json]
    video-lens info <video_path>
    video-lens summary <video_path> [--output PATH]
    video-lens frames <video_path> [--output-dir PATH] [--interval SECONDS]
    video-lens timeline <video_path>
    video-lens list [--db PATH]
    video-lens clean [--db PATH]
"""

__version__ = "1.0.0"
__author__ = "VideoLens Contributors"
