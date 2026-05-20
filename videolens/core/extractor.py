# -*- coding: utf-8 -*-
"""
videolens.core.extractor - 视频元数据提取器

使用 ffprobe/ffmpeg 从视频文件中提取元数据、帧和场景变化信息。
支持 MP4、MKV、AVI、WebM、MOV、FLV、WMV 等多种视频格式。
"""

import json
import os
import subprocess
from typing import Any, Dict, List, Optional

from PIL import Image


class VideoLensError(Exception):
    """VideoLens 基础异常类"""
    pass


class FFprobeNotFoundError(VideoLensError):
    """ffprobe 未找到异常"""
    pass


class VideoFormatError(VideoLensError):
    """视频格式不支持异常"""
    pass


class MetadataExtractionError(VideoLensError):
    """元数据提取失败异常"""
    pass


class FrameExtractionError(VideoLensError):
    """帧提取失败异常"""
    pass


# 支持的视频格式列表
SUPPORTED_FORMATS: set = {
    ".mp4", ".mkv", ".avi", ".webm", ".mov", ".flv", ".wmv"
}


class VideoExtractor:
    """
    视频元数据提取器

    通过调用 ffprobe 和 ffmpeg 命令行工具，提取视频的元数据信息、
    按时间间隔提取帧，以及检测视频中的场景变化。

    Attributes:
        ffprobe_path: ffprobe 可执行文件路径
        ffmpeg_path: ffmpeg 可执行文件路径
    """

    def __init__(
        self,
        ffprobe_path: str = "ffprobe",
        ffmpeg_path: str = "ffmpeg"
    ) -> None:
        """
        初始化 VideoExtractor

        Args:
            ffprobe_path: ffprobe 可执行文件路径，默认为 'ffprobe'
            ffmpeg_path: ffmpeg 可执行文件路径，默认为 'ffmpeg'
        """
        self.ffprobe_path = ffprobe_path
        self.ffmpeg_path = ffmpeg_path
        self._check_ffprobe()

    def _check_ffprobe(self) -> None:
        """检查 ffprobe 是否可用"""
        try:
            subprocess.run(
                [self.ffprobe_path, "-version"],
                capture_output=True,
                check=True,
                timeout=10
            )
        except FileNotFoundError:
            raise FFprobeNotFoundError(
                "未找到 ffprobe，请确保系统已安装 ffmpeg。"
                "安装方法: sudo apt install ffmpeg (Ubuntu/Debian) "
                "或 brew install ffmpeg (macOS)"
            )
        except subprocess.TimeoutExpired:
            raise FFprobeNotFoundError("ffprobe 执行超时，请检查安装是否正常。")

    @staticmethod
    def is_supported_format(filepath: str) -> bool:
        """
        检查文件是否为支持的视频格式

        Args:
            filepath: 文件路径

        Returns:
            bool: 是否为支持的视频格式
        """
        ext = os.path.splitext(filepath)[1].lower()
        return ext in SUPPORTED_FORMATS

    def extract_metadata(self, video_path: str) -> Dict[str, Any]:
        """
        使用 ffprobe 提取视频元数据

        提取的信息包括：时长、分辨率、编码格式、帧率、文件大小、
        比特率、总帧数等。

        Args:
            video_path: 视频文件路径

        Returns:
            dict: 包含视频元数据的字典，键包括:
                - duration: 时长（秒）
                - width: 视频宽度
                - height: 视频高度
                - resolution: 分辨率字符串 (如 "1920x1080")
                - codec: 视频编码格式
                - fps: 帧率
                - size: 文件大小（字节）
                - size_mb: 文件大小（MB）
                - bitrate: 比特率
                - frame_count: 总帧数
                - audio_codec: 音频编码格式
                - audio_sample_rate: 音频采样率
                - format_name: 容器格式

        Raises:
            FileNotFoundError: 视频文件不存在
            VideoFormatError: 视频格式不支持
            MetadataExtractionError: 元数据提取失败
        """
        # 验证文件存在
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        # 验证格式支持
        if not self.is_supported_format(video_path):
            raise VideoFormatError(
                f"不支持的视频格式: {os.path.splitext(video_path)[1]}。"
                f"支持的格式: {', '.join(sorted(SUPPORTED_FORMATS))}"
            )

        # 使用 ffprobe 提取格式信息
        try:
            # 获取文件大小
            file_size = os.path.getsize(video_path)

            # 获取格式信息（JSON格式）
            format_cmd = [
                self.ffprobe_path,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                video_path
            ]
            result = subprocess.run(
                format_cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=30
            )
            probe_data = json.loads(result.stdout)
        except subprocess.TimeoutExpired:
            raise MetadataExtractionError(f"提取元数据超时: {video_path}")
        except json.JSONDecodeError as e:
            raise MetadataExtractionError(f"解析 ffprobe 输出失败: {e}")
        except subprocess.CalledProcessError as e:
            raise MetadataExtractionError(
                f"ffprobe 执行失败 (返回码 {e.returncode}): {e.stderr}"
            )

        # 解析格式信息
        format_info = probe_data.get("format", {})
        streams = probe_data.get("streams", [])

        # 查找视频流
        video_stream: Optional[Dict[str, Any]] = None
        audio_stream: Optional[Dict[str, Any]] = None
        for stream in streams:
            codec_type = stream.get("codec_type", "")
            if codec_type == "video" and video_stream is None:
                video_stream = stream
            elif codec_type == "audio" and audio_stream is None:
                audio_stream = stream

        if video_stream is None:
            raise MetadataExtractionError(f"未找到视频流: {video_path}")

        # 解析时长
        duration_str = format_info.get("duration", "0")
        try:
            duration = float(duration_str)
        except (ValueError, TypeError):
            duration = 0.0

        # 解析分辨率
        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))
        resolution = f"{width}x{height}"

        # 解析编码格式
        codec = video_stream.get("codec_name", "unknown")

        # 解析帧率
        fps_str = video_stream.get("r_frame_rate", "0/1")
        try:
            num, den = fps_str.split("/")
            fps = round(float(num) / float(den), 2)
        except (ValueError, ZeroDivisionError):
            fps = 0.0

        # 解析比特率
        bitrate_str = format_info.get("bit_rate", "0")
        try:
            bitrate = int(bitrate_str)
        except (ValueError, TypeError):
            bitrate = 0

        # 解析总帧数（优先使用 nb_frames，否则通过时长*帧率估算）
        nb_frames_str = video_stream.get("nb_frames", "")
        try:
            frame_count = int(nb_frames_str) if nb_frames_str else int(duration * fps)
        except (ValueError, TypeError):
            frame_count = 0

        # 解析音频信息
        audio_codec = "unknown"
        audio_sample_rate = "unknown"
        if audio_stream:
            audio_codec = audio_stream.get("codec_name", "unknown")
            audio_sample_rate = audio_stream.get("sample_rate", "unknown")

        # 容器格式
        format_name = format_info.get("format_name", "unknown")

        return {
            "duration": duration,
            "width": width,
            "height": height,
            "resolution": resolution,
            "codec": codec,
            "fps": fps,
            "size": file_size,
            "size_mb": round(file_size / (1024 * 1024), 2),
            "bitrate": bitrate,
            "frame_count": frame_count,
            "audio_codec": audio_codec,
            "audio_sample_rate": audio_sample_rate,
            "format_name": format_name,
        }

    def extract_frames(
        self,
        video_path: str,
        output_dir: str,
        interval: float = 5.0
    ) -> List[str]:
        """
        按时间间隔从视频中提取帧

        使用 ffmpeg 按照指定的时间间隔提取视频帧，保存为 JPEG 图片。

        Args:
            video_path: 视频文件路径
            output_dir: 输出目录路径
            interval: 提取间隔（秒），默认为5秒

        Returns:
            list[str]: 提取的帧图片文件路径列表

        Raises:
            FileNotFoundError: 视频文件不存在
            FrameExtractionError: 帧提取失败
        """
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)

        # 获取视频时长以确定提取数量
        try:
            metadata = self.extract_metadata(video_path)
            duration = metadata["duration"]
        except VideoLensError:
            duration = 0.0

        # 如果间隔大于视频时长，至少提取一帧
        if duration > 0 and interval > duration:
            interval = max(duration / 2, 1.0)

        # 构建 ffmpeg 命令
        output_pattern = os.path.join(output_dir, "frame_%04d.jpg")
        cmd = [
            self.ffmpeg_path,
            "-i", video_path,
            "-vf", f"fps=1/{interval}",
            "-q:v", "2",  # 高质量JPEG
            "-y",  # 覆盖已有文件
            output_pattern
        ]

        try:
            subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5分钟超时
            )
        except subprocess.TimeoutExpired:
            raise FrameExtractionError(f"帧提取超时: {video_path}")
        except subprocess.CalledProcessError as e:
            raise FrameExtractionError(
                f"ffmpeg 帧提取失败 (返回码 {e.returncode}): {e.stderr}"
            )

        # 收集提取的帧文件
        frames: List[str] = []
        if os.path.isdir(output_dir):
            for fname in sorted(os.listdir(output_dir)):
                if fname.startswith("frame_") and fname.endswith(".jpg"):
                    frames.append(os.path.join(output_dir, fname))

        return frames

    def detect_scene_changes(
        self,
        video_path: str,
        threshold: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        检测视频中的场景变化

        使用 ffmpeg 的场景检测过滤器来识别视频中的场景切换点。
        场景变化检测基于帧间差异，当差异超过阈值时标记为场景变化。

        Args:
            video_path: 视频文件路径
            threshold: 场景变化检测阈值 (0.0-1.0)，值越小越敏感，默认0.3

        Returns:
            list[dict]: 场景变化列表，每个元素包含:
                - time: 场景变化时间点（秒）
                - score: 变化分数

        Raises:
            FileNotFoundError: 视频文件不存在
            MetadataExtractionError: 场景检测失败
        """
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        # 限制阈值范围
        threshold = max(0.01, min(1.0, threshold))

        # 构建 ffmpeg 场景检测命令
        cmd = [
            self.ffmpeg_path,
            "-i", video_path,
            "-filter:v", f"select='gt(scene,{threshold})',showinfo",
            "-f", "null",
            "-"
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=600  # 10分钟超时
            )
        except subprocess.TimeoutExpired:
            raise MetadataExtractionError(f"场景检测超时: {video_path}")
        except subprocess.CalledProcessError as e:
            # ffmpeg 场景检测可能返回非零退出码但仍产生有效输出
            stderr_output = e.stderr if e.stderr else ""

        # 解析 showinfo 过滤器的输出
        scenes: List[Dict[str, Any]] = []
        stderr_output = result.stderr if 'result' in dir() else stderr_output

        import re
        # showinfo 输出格式: [showinfo @ ...] n:... pts:... pts_time:... ...
        pattern = r"pts_time:(\d+\.?\d*).*?scene:(\d+\.?\d*)"
        matches = re.findall(pattern, stderr_output)

        for pts_time, scene_score in matches:
            scenes.append({
                "time": float(pts_time),
                "score": float(scene_score),
            })

        return scenes

    def extract_key_frames(
        self,
        video_path: str,
        output_dir: str,
        threshold: float = 0.3,
        max_frames: int = 50
    ) -> List[str]:
        """
        基于场景变化提取关键帧

        先检测场景变化，然后在每个场景变化点附近提取一帧关键帧。
        如果场景变化数量超过 max_frames，则均匀采样。

        Args:
            video_path: 视频文件路径
            output_dir: 输出目录路径
            threshold: 场景变化检测阈值，默认0.3
            max_frames: 最大关键帧数量，默认50

        Returns:
            list[str]: 提取的关键帧文件路径列表
        """
        # 检测场景变化
        scenes = self.detect_scene_changes(video_path, threshold)

        os.makedirs(output_dir, exist_ok=True)

        if not scenes:
            # 没有检测到场景变化，按固定间隔提取
            return self.extract_frames(video_path, output_dir, interval=5.0)

        # 如果场景变化过多，进行均匀采样
        if len(scenes) > max_frames:
            step = len(scenes) // max_frames
            scenes = scenes[::step]

        # 在每个场景变化点提取帧
        frames: List[str] = []
        for idx, scene in enumerate(scenes):
            time_point = scene["time"]
            output_path = os.path.join(
                output_dir, f"keyframe_{idx + 1:04d}.jpg"
            )
            cmd = [
                self.ffmpeg_path,
                "-ss", str(time_point),
                "-i", video_path,
                "-vframes", "1",
                "-q:v", "2",
                "-y",
                output_path
            ]

            try:
                subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=30
                )
                if os.path.isfile(output_path):
                    frames.append(output_path)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                # 跳过提取失败的帧
                continue

        return frames
