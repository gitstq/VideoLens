# -*- coding: utf-8 -*-
"""
videolens.core.analyzer - 视频分析器

综合视频分析模块，提供视频综合分析、摘要生成和时间轴数据获取功能。
整合元数据提取、OCR文本提取和场景变化检测，生成结构化的分析结果。
"""

import os
import tempfile
from typing import Any, Dict, List, Optional

from videolens.core.extractor import VideoExtractor
from videolens.core.ocr import OCRExtractor


class VideoAnalyzer:
    """
    视频分析器

    整合 VideoExtractor 和 OCRExtractor，提供综合的视频分析功能。
    包括元数据分析、OCR文本提取、场景变化检测和摘要生成。

    Attributes:
        extractor: 视频元数据提取器实例
        ocr: OCR 文本提取器实例
    """

    def __init__(
        self,
        ffprobe_path: str = "ffprobe",
        ffmpeg_path: str = "ffmpeg",
        ocr_lang: str = "chi_sim+eng"
    ) -> None:
        """
        初始化 VideoAnalyzer

        Args:
            ffprobe_path: ffprobe 可执行文件路径
            ffmpeg_path: ffmpeg 可执行文件路径
            ocr_lang: OCR 识别语言
        """
        self.extractor = VideoExtractor(
            ffprobe_path=ffprobe_path,
            ffmpeg_path=ffmpeg_path
        )
        self.ocr = OCRExtractor(lang=ocr_lang)

    def analyze(self, video_path: str) -> Dict[str, Any]:
        """
        综合分析视频

        对视频进行完整的分析，包括元数据提取、场景变化检测和OCR文本提取。

        Args:
            video_path: 视频文件路径

        Returns:
            dict: 综合分析结果，包含:
                - metadata: 视频元数据字典
                - scene_changes: 场景变化列表
                - ocr_results: OCR提取结果列表
                - file_hash: 文件SHA256哈希值
                - analysis_time: 分析耗时（秒）
        """
        import time
        import hashlib

        start_time = time.time()

        # 1. 提取元数据
        metadata = self.extractor.extract_metadata(video_path)

        # 2. 检测场景变化
        try:
            scene_changes = self.extractor.detect_scene_changes(video_path)
        except Exception:
            scene_changes = []

        # 3. OCR 文本提取（使用临时目录提取帧）
        ocr_results: List[Dict[str, str]] = []
        if self.ocr.available:
            try:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    # 提取关键帧
                    frames = self.extractor.extract_key_frames(
                        video_path, tmp_dir, max_frames=20
                    )
                    if frames:
                        ocr_results = self.ocr.extract_text_from_frames(tmp_dir)
            except Exception:
                ocr_results = []

        # 4. 计算文件哈希
        file_hash = self._compute_file_hash(video_path)

        # 5. 汇总OCR文本
        ocr_text = "\n".join(
            r["text"] for r in ocr_results if r.get("text")
        )

        elapsed_time = time.time() - start_time

        return {
            "metadata": metadata,
            "scene_changes": scene_changes,
            "ocr_results": ocr_results,
            "file_hash": file_hash,
            "analysis_time": round(elapsed_time, 2),
            "ocr_text": ocr_text,
        }

    def generate_summary(self, video_path: str) -> str:
        """
        生成视频摘要文本

        基于视频元数据、场景变化和OCR文本，生成结构化的视频摘要。

        Args:
            video_path: 视频文件路径

        Returns:
            str: 视频摘要文本
        """
        # 执行综合分析
        analysis = self.analyze(video_path)
        metadata = analysis["metadata"]
        scene_changes = analysis["scene_changes"]
        ocr_text = analysis["ocr_text"]

        # 构建摘要文本
        lines: List[str] = []

        # 基本信息
        filename = os.path.basename(video_path)
        lines.append(f"[视频摘要] {filename}")
        lines.append("=" * 50)

        # 时长信息
        duration = metadata.get("duration", 0)
        minutes = int(duration) // 60
        seconds = int(duration) % 60
        lines.append(f"时长: {minutes:02d}:{seconds:02d} ({duration:.1f}秒)")

        # 分辨率
        lines.append(f"分辨率: {metadata.get('resolution', 'unknown')}")
        lines.append(f"编码: {metadata.get('codec', 'unknown')}")
        lines.append(f"帧率: {metadata.get('fps', 0)} fps")
        lines.append(f"文件大小: {metadata.get('size_mb', 0)} MB")

        # 场景变化信息
        if scene_changes:
            lines.append("")
            lines.append(f"场景变化: 检测到 {len(scene_changes)} 个场景切换")
            lines.append("-" * 30)
            # 显示前10个场景变化点
            for i, scene in enumerate(scene_changes[:10]):
                time_min = int(scene["time"]) // 60
                time_sec = int(scene["time"]) % 60
                score = scene.get("score", 0)
                lines.append(
                    f"  场景 {i + 1}: {time_min:02d}:{time_sec:02d} "
                    f"(变化强度: {score:.2f})"
                )
            if len(scene_changes) > 10:
                lines.append(f"  ... 还有 {len(scene_changes) - 10} 个场景变化")
        else:
            lines.append("")
            lines.append("场景变化: 未检测到明显的场景切换")

        # OCR 文本信息
        if ocr_text:
            lines.append("")
            lines.append("识别到的文本内容:")
            lines.append("-" * 30)
            # 限制显示文本长度
            max_text_len = 500
            if len(ocr_text) > max_text_len:
                lines.append(ocr_text[:max_text_len] + "...")
            else:
                lines.append(ocr_text)
        else:
            lines.append("")
            lines.append("文本内容: 未识别到文本（可能需要安装 OCR 支持）")

        # 分析耗时
        lines.append("")
        lines.append(f"分析耗时: {analysis['analysis_time']}秒")

        return "\n".join(lines)

    def get_timeline(self, video_path: str) -> List[Dict[str, Any]]:
        """
        获取视频时间轴数据

        基于场景变化和OCR结果，生成视频时间轴数据。

        Args:
            video_path: 视频文件路径

        Returns:
            list[dict]: 时间轴数据列表，每个元素包含:
                - time: 时间点（秒）
                - time_str: 格式化的时间字符串 (MM:SS)
                - type: 事件类型 ('scene_change', 'text', 'start', 'end')
                - description: 事件描述
                - score: 变化分数（仅场景变化类型）
        """
        # 获取元数据
        metadata = self.extractor.extract_metadata(video_path)
        duration = metadata.get("duration", 0)

        timeline: List[Dict[str, Any]] = []

        # 添加视频起始点
        timeline.append({
            "time": 0.0,
            "time_str": "00:00",
            "type": "start",
            "description": f"视频开始 ({metadata.get('resolution', 'unknown')}, "
                          f"{metadata.get('codec', 'unknown')})",
            "score": 0.0,
        })

        # 检测场景变化
        try:
            scene_changes = self.extractor.detect_scene_changes(video_path)
        except Exception:
            scene_changes = []

        # 添加场景变化事件
        for scene in scene_changes:
            time_val = scene["time"]
            time_min = int(time_val) // 60
            time_sec = int(time_val) % 60
            timeline.append({
                "time": time_val,
                "time_str": f"{time_min:02d}:{time_sec:02d}",
                "type": "scene_change",
                "description": f"场景切换 (强度: {scene.get('score', 0):.2f})",
                "score": scene.get("score", 0),
            })

        # OCR 文本事件
        if self.ocr.available:
            try:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    frames = self.extractor.extract_key_frames(
                        video_path, tmp_dir, max_frames=20
                    )
                    if frames:
                        ocr_results = self.ocr.extract_text_from_frames(tmp_dir)
                        for result in ocr_results:
                            if result.get("text"):
                                timeline.append({
                                    "time": 0.0,
                                    "time_str": result.get("frame_time", "00:00"),
                                    "type": "text",
                                    "description": f"文本: {result['text'][:50]}",
                                    "score": 0.0,
                                })
            except Exception:
                pass

        # 添加视频结束点
        end_min = int(duration) // 60
        end_sec = int(duration) % 60
        timeline.append({
            "time": duration,
            "time_str": f"{end_min:02d}:{end_sec:02d}",
            "type": "end",
            "description": "视频结束",
            "score": 0.0,
        })

        # 按时间排序
        timeline.sort(key=lambda x: x["time"])

        return timeline

    @staticmethod
    def _compute_file_hash(filepath: str, chunk_size: int = 8192) -> str:
        """
        计算文件的 SHA256 哈希值

        Args:
            filepath: 文件路径
            chunk_size: 读取块大小（字节），默认8192

        Returns:
            str: 文件的 SHA256 哈希值（十六进制字符串）
        """
        import hashlib

        sha256 = hashlib.sha256()
        try:
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    sha256.update(chunk)
            return sha256.hexdigest()
        except (IOError, OSError):
            return ""
