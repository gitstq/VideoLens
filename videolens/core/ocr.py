# -*- coding: utf-8 -*-
"""
videolens.core.ocr - OCR文本提取器

使用 pytesseract 从视频帧图片中提取文本信息。
pytesseract 为可选依赖，未安装时优雅降级返回空结果。
"""

import os
import warnings
from typing import Dict, List, Optional

# 尝试导入 pytesseract，如果未安装则优雅降级
try:
    import pytesseract
    from PIL import Image

    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    Image = None  # type: ignore[assignment, misc]


class OCRExtractor:
    """
    OCR 文本提取器

    使用 Tesseract OCR 引擎从图片中提取文本信息。
    支持单张图片提取和批量帧目录提取。

    Attributes:
        lang: OCR 识别语言，默认为中文+英文 ('chi_sim+eng')
        tesseract_cmd: tesseract 可执行文件路径
    """

    def __init__(
        self,
        lang: str = "chi_sim+eng",
        tesseract_cmd: Optional[str] = None
    ) -> None:
        """
        初始化 OCRExtractor

        Args:
            lang: OCR 识别语言，默认 'chi_sim+eng'（简体中文+英文）。
                  可设置为 'eng'（仅英文）、'chi_sim'（仅简体中文）等。
            tesseract_cmd: tesseract 可执行文件路径，默认自动检测
        """
        if not TESSERACT_AVAILABLE:
            warnings.warn(
                "pytesseract 未安装，OCR 功能将不可用。"
                "安装方法: pip install pytesseract，并确保系统已安装 tesseract-ocr。"
                "安装方法: sudo apt install tesseract-ocr tesseract-ocr-chi-sim (Ubuntu/Debian)",
                UserWarning,
                stacklevel=2
            )

        self.lang = lang
        self._available = TESSERACT_AVAILABLE

        # 设置 tesseract 可执行文件路径
        if tesseract_cmd and TESSERACT_AVAILABLE:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    @property
    def available(self) -> bool:
        """
        检查 OCR 功能是否可用

        Returns:
            bool: pytesseract 是否已安装
        """
        return self._available

    def extract_text_from_image(self, image_path: str) -> str:
        """
        从单张图片中提取文本

        使用 pytesseract 对指定图片进行 OCR 文字识别。

        Args:
            image_path: 图片文件路径

        Returns:
            str: 提取的文本内容。如果 OCR 不可用或提取失败，返回空字符串。

        Raises:
            FileNotFoundError: 图片文件不存在
        """
        # 检查 OCR 是否可用
        if not self._available:
            return ""

        # 验证文件存在
        if not os.path.isfile(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        try:
            # 打开图片并进行 OCR 识别
            image = Image.open(image_path)  # type: ignore[operator]
            # 转换为 RGB 模式（处理 RGBA 等模式）
            if image.mode != "RGB":
                image = image.convert("RGB")

            text = pytesseract.image_to_string(image, lang=self.lang)

            # 清理提取的文本
            cleaned_text = self._clean_text(text)
            return cleaned_text

        except Exception as e:
            warnings.warn(
                f"OCR 提取失败 ({image_path}): {e}",
                UserWarning,
                stacklevel=2
            )
            return ""

    def extract_text_from_frames(
        self,
        frames_dir: str
    ) -> List[Dict[str, str]]:
        """
        批量提取帧目录中的文本

        遍历指定目录中的所有图片文件，对每张图片进行 OCR 文字识别。

        Args:
            frames_dir: 帧图片所在目录路径

        Returns:
            list[dict]: 提取结果列表，每个元素包含:
                - filename: 图片文件名
                - filepath: 图片完整路径
                - text: 提取的文本内容
                - frame_time: 从文件名中推断的帧时间（秒），无法推断则为空字符串
        """
        results: List[Dict[str, str]] = []

        # 检查 OCR 是否可用
        if not self._available:
            return results

        # 检查目录存在
        if not os.path.isdir(frames_dir):
            warnings.warn(
                f"帧目录不存在: {frames_dir}",
                UserWarning,
                stacklevel=2
            )
            return results

        # 支持的图片扩展名
        image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}

        # 遍历目录中的图片文件
        for filename in sorted(os.listdir(frames_dir)):
            ext = os.path.splitext(filename)[1].lower()
            if ext not in image_extensions:
                continue

            filepath = os.path.join(frames_dir, filename)

            # 提取文本
            text = self.extract_text_from_image(filepath)

            # 从文件名推断帧时间
            frame_time = self._infer_frame_time(filename)

            results.append({
                "filename": filename,
                "filepath": filepath,
                "text": text,
                "frame_time": frame_time,
            })

        return results

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        清理 OCR 提取的文本

        去除多余的空白字符、空行等。

        Args:
            text: 原始 OCR 文本

        Returns:
            str: 清理后的文本
        """
        if not text:
            return ""

        # 将连续空白替换为单个空格
        lines: List[str] = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                lines.append(stripped)

        return "\n".join(lines)

    @staticmethod
    def _infer_frame_time(filename: str) -> str:
        """
        从帧文件名推断时间点

        支持的文件名格式:
        - frame_0001.jpg (基于序号，假设每帧5秒)
        - keyframe_0001.jpg (基于序号，假设每帧5秒)
        - frame_0030.jpg -> 150秒 (30 * 5)

        Args:
            filename: 帧图片文件名

        Returns:
            str: 推断的时间字符串，格式为 "MM:SS"
        """
        import re

        # 尝试匹配帧序号
        match = re.search(r"(\d+)", filename)
        if match:
            frame_num = int(match.group(1))
            # 假设每帧代表5秒
            total_seconds = frame_num * 5
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f"{minutes:02d}:{seconds:02d}"

        return ""
