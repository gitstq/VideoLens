# -*- coding: utf-8 -*-
"""
tests.test_extractor - 视频元数据提取器单元测试

测试 VideoExtractor 类的文件格式识别和元数据解析功能。
使用 unittest.mock 模拟 ffprobe 输出，无需真实视频文件。
"""

import json
import os
import subprocess
import unittest
from unittest.mock import MagicMock, patch

from videolens.core.extractor import (
    FFprobeNotFoundError,
    VideoExtractor,
    VideoFormatError,
    SUPPORTED_FORMATS,
)


class TestSupportedFormats(unittest.TestCase):
    """测试支持的视频格式识别"""

    def test_mp4_format(self) -> None:
        """测试 MP4 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.mp4"))
        self.assertTrue(VideoExtractor.is_supported_format("test.MP4"))
        self.assertTrue(VideoExtractor.is_supported_format("/path/to/video.mp4"))

    def test_mkv_format(self) -> None:
        """测试 MKV 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.mkv"))
        self.assertTrue(VideoExtractor.is_supported_format("test.MKV"))

    def test_avi_format(self) -> None:
        """测试 AVI 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.avi"))

    def test_webm_format(self) -> None:
        """测试 WebM 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.webm"))

    def test_mov_format(self) -> None:
        """测试 MOV 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.mov"))

    def test_flv_format(self) -> None:
        """测试 FLV 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.flv"))

    def test_wmv_format(self) -> None:
        """测试 WMV 格式识别"""
        self.assertTrue(VideoExtractor.is_supported_format("test.wmv"))

    def test_unsupported_format(self) -> None:
        """测试不支持的格式"""
        self.assertFalse(VideoExtractor.is_supported_format("test.txt"))
        self.assertFalse(VideoExtractor.is_supported_format("test.mp3"))
        self.assertFalse(VideoExtractor.is_supported_format("test.pdf"))
        self.assertFalse(VideoExtractor.is_supported_format("test"))
        self.assertFalse(VideoExtractor.is_supported_format("test.mp4.txt"))

    def test_all_supported_formats(self) -> None:
        """测试所有支持的格式都在集合中"""
        expected = {".mp4", ".mkv", ".avi", ".webm", ".mov", ".flv", ".wmv"}
        self.assertEqual(SUPPORTED_FORMATS, expected)


class TestVideoExtractorInit(unittest.TestCase):
    """测试 VideoExtractor 初始化"""

    @patch("subprocess.run")
    def test_init_with_default_paths(self, mock_run: MagicMock) -> None:
        """测试使用默认路径初始化"""
        mock_run.return_value = MagicMock(returncode=0)
        extractor = VideoExtractor()
        self.assertEqual(extractor.ffprobe_path, "ffprobe")
        self.assertEqual(extractor.ffmpeg_path, "ffmpeg")

    @patch("subprocess.run")
    def test_init_with_custom_paths(self, mock_run: MagicMock) -> None:
        """测试使用自定义路径初始化"""
        mock_run.return_value = MagicMock(returncode=0)
        extractor = VideoExtractor(
            ffprobe_path="/usr/local/bin/ffprobe",
            ffmpeg_path="/usr/local/bin/ffmpeg"
        )
        self.assertEqual(extractor.ffprobe_path, "/usr/local/bin/ffprobe")
        self.assertEqual(extractor.ffmpeg_path, "/usr/local/bin/ffmpeg")

    @patch("subprocess.run", side_effect=FileNotFoundError)
    def test_init_ffprobe_not_found(self, mock_run: MagicMock) -> None:
        """测试 ffprobe 未找到时抛出异常"""
        with self.assertRaises(FFprobeNotFoundError):
            VideoExtractor()

    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="ffprobe", timeout=10))
    def test_init_ffprobe_timeout(self, mock_run: MagicMock) -> None:
        """测试 ffprobe 超时时抛出异常"""
        with self.assertRaises(FFprobeNotFoundError):
            VideoExtractor()


class TestExtractMetadata(unittest.TestCase):
    """测试元数据提取功能"""

    def _get_mock_probe_data(self) -> dict:
        """获取模拟的 ffprobe 输出数据"""
        return {
            "streams": [
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1920,
                    "height": 1080,
                    "r_frame_rate": "30/1",
                    "nb_frames": "9000",
                },
                {
                    "codec_type": "audio",
                    "codec_name": "aac",
                    "sample_rate": "48000",
                }
            ],
            "format": {
                "duration": "300.5",
                "bit_rate": "5000000",
                "format_name": "mp4",
            }
        }

    @patch("os.path.isfile", return_value=True)
    @patch("os.path.getsize", return_value=187500000)
    @patch("subprocess.run")
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_metadata_success(
        self,
        mock_check: MagicMock,
        mock_run: MagicMock,
        mock_getsize: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试成功提取元数据"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(self._get_mock_probe_data())
        )

        extractor = VideoExtractor()
        metadata = extractor.extract_metadata("/fake/video.mp4")

        # 验证基本字段
        self.assertEqual(metadata["duration"], 300.5)
        self.assertEqual(metadata["width"], 1920)
        self.assertEqual(metadata["height"], 1080)
        self.assertEqual(metadata["resolution"], "1920x1080")
        self.assertEqual(metadata["codec"], "h264")
        self.assertEqual(metadata["fps"], 30.0)
        self.assertEqual(metadata["frame_count"], 9000)
        self.assertEqual(metadata["audio_codec"], "aac")
        self.assertEqual(metadata["audio_sample_rate"], "48000")
        self.assertEqual(metadata["format_name"], "mp4")
        self.assertEqual(metadata["size"], 187500000)
        self.assertAlmostEqual(metadata["size_mb"], 178.81, places=2)

    @patch("os.path.isfile", return_value=False)
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_metadata_file_not_found(
        self,
        mock_check: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试文件不存在时抛出异常"""
        extractor = VideoExtractor()
        with self.assertRaises(FileNotFoundError):
            extractor.extract_metadata("/nonexistent/video.mp4")

    @patch("os.path.isfile", return_value=True)
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_metadata_unsupported_format(
        self,
        mock_check: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试不支持格式时抛出异常"""
        extractor = VideoExtractor()
        with self.assertRaises(VideoFormatError):
            extractor.extract_metadata("/fake/video.txt")

    @patch("os.path.isfile", return_value=True)
    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="ffprobe", timeout=30))
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_metadata_timeout(
        self,
        mock_check: MagicMock,
        mock_run: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试 ffprobe 超时时抛出异常"""
        extractor = VideoExtractor()
        with self.assertRaises(Exception):
            extractor.extract_metadata("/fake/video.mp4")

    @patch("os.path.isfile", return_value=True)
    @patch("os.path.getsize", return_value=1000)
    @patch("subprocess.run")
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_metadata_no_video_stream(
        self,
        mock_check: MagicMock,
        mock_run: MagicMock,
        mock_getsize: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试没有视频流时抛出异常"""
        probe_data = {
            "streams": [
                {
                    "codec_type": "audio",
                    "codec_name": "aac",
                }
            ],
            "format": {
                "duration": "300.0",
                "bit_rate": "128000",
                "format_name": "mp3",
            }
        }
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(probe_data)
        )

        extractor = VideoExtractor()
        with self.assertRaises(Exception):
            extractor.extract_metadata("/fake/audio.mp3")


class TestExtractFrames(unittest.TestCase):
    """测试帧提取功能"""

    @patch("os.path.isfile", return_value=False)
    @patch.object(VideoExtractor, "_check_ffprobe")
    def test_extract_frames_file_not_found(
        self,
        mock_check: MagicMock,
        mock_isfile: MagicMock
    ) -> None:
        """测试文件不存在时抛出异常"""
        extractor = VideoExtractor()
        with self.assertRaises(FileNotFoundError):
            extractor.extract_frames("/nonexistent/video.mp4", "/tmp/frames")


if __name__ == "__main__":
    unittest.main()
