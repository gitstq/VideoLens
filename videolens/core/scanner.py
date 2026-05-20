# -*- coding: utf-8 -*-
"""
videolens.core.scanner - 目录扫描器

提供视频文件的目录扫描功能，包括递归扫描、文件哈希计算和大小过滤。
"""

import hashlib
import os
from typing import List

from videolens.core.extractor import SUPPORTED_FORMATS, VideoLensError


class ScanError(VideoLensError):
    """扫描异常"""
    pass


class DirectoryScanner:
    """
    目录扫描器

    扫描指定目录中的视频文件，支持递归扫描、文件哈希计算和大小过滤。

    Attributes:
        supported_formats: 支持的视频格式集合
    """

    def __init__(
        self,
        custom_formats: List[str] | None = None
    ) -> None:
        """
        初始化 DirectoryScanner

        Args:
            custom_formats: 自定义支持的视频格式列表，为 None 则使用默认格式
        """
        self.supported_formats: set = set(custom_formats) if custom_formats else SUPPORTED_FORMATS

    def scan(
        self,
        directory: str,
        recursive: bool = True
    ) -> List[str]:
        """
        扫描目录中的视频文件

        遍历指定目录，查找所有支持格式的视频文件。

        Args:
            directory: 要扫描的目录路径
            recursive: 是否递归扫描子目录，默认为 True

        Returns:
            list[str]: 找到的视频文件路径列表（绝对路径）

        Raises:
            FileNotFoundError: 目录不存在
            NotADirectoryError: 路径不是目录
            ScanError: 扫描过程中发生错误
        """
        # 验证目录
        if not os.path.exists(directory):
            raise FileNotFoundError(f"目录不存在: {directory}")
        if not os.path.isdir(directory):
            raise NotADirectoryError(f"路径不是目录: {directory}")

        video_files: List[str] = []

        try:
            if recursive:
                # 递归扫描
                for root, _dirs, files in os.walk(directory):
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        if self._is_video_file(filepath):
                            video_files.append(os.path.abspath(filepath))
            else:
                # 仅扫描当前目录
                for filename in os.listdir(directory):
                    filepath = os.path.join(directory, filename)
                    if os.path.isfile(filepath) and self._is_video_file(filepath):
                        video_files.append(os.path.abspath(filepath))
        except PermissionError as e:
            raise ScanError(f"权限不足，无法访问目录: {e}")
        except OSError as e:
            raise ScanError(f"扫描目录时发生错误: {e}")

        # 按文件名排序
        video_files.sort()

        return video_files

    def _is_video_file(self, filepath: str) -> bool:
        """
        检查文件是否为支持的视频格式

        Args:
            filepath: 文件路径

        Returns:
            bool: 是否为支持的视频文件
        """
        ext = os.path.splitext(filepath)[1].lower()
        return ext in self.supported_formats

    @staticmethod
    def get_file_hash(filepath: str, chunk_size: int = 8192) -> str:
        """
        计算文件的 SHA256 哈希值

        使用分块读取方式计算大文件的哈希值，避免内存占用过大。

        Args:
            filepath: 文件路径
            chunk_size: 读取块大小（字节），默认8192

        Returns:
            str: 文件的 SHA256 哈希值（十六进制字符串）
        """
        sha256 = hashlib.sha256()

        try:
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    sha256.update(chunk)
            return sha256.hexdigest()
        except (IOError, OSError) as e:
            raise ScanError(f"计算文件哈希失败 ({filepath}): {e}")

    @staticmethod
    def filter_by_size(
        files: List[str],
        min_size_mb: float = 1.0
    ) -> List[str]:
        """
        按文件大小过滤视频文件

        过滤掉小于指定大小的文件，避免索引无意义的碎片文件。

        Args:
            files: 文件路径列表
            min_size_mb: 最小文件大小（MB），默认为 1.0 MB

        Returns:
            list[str]: 过滤后的文件路径列表
        """
        min_size_bytes = min_size_mb * 1024 * 1024
        filtered: List[str] = []

        for filepath in files:
            try:
                file_size = os.path.getsize(filepath)
                if file_size >= min_size_bytes:
                    filtered.append(filepath)
            except OSError:
                # 跳过无法获取大小的文件
                continue

        return filtered

    @staticmethod
    def get_directory_info(directory: str) -> dict:
        """
        获取目录基本信息

        Args:
            directory: 目录路径

        Returns:
            dict: 目录信息，包含:
                - path: 目录路径
                - total_files: 目录中文件总数
                - total_size_mb: 目录中文件总大小（MB）
        """
        total_files = 0
        total_size = 0

        try:
            for root, _dirs, files in os.walk(directory):
                for filename in files:
                    filepath = os.path.join(root, filename)
                    try:
                        total_size += os.path.getsize(filepath)
                        total_files += 1
                    except OSError:
                        continue
        except PermissionError:
            pass

        return {
            "path": directory,
            "total_files": total_files,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
        }
