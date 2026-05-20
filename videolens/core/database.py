# -*- coding: utf-8 -*-
"""
videolens.core.database - SQLite 数据库管理

提供视频索引的本地 SQLite 数据库管理功能，包括数据库初始化、
视频记录的增删查改和全文搜索。
"""

import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional


class DatabaseError(Exception):
    """数据库操作异常基类"""
    pass


class VideoDatabase:
    """
    视频索引数据库管理器

    使用 SQLite 存储视频文件的索引信息，支持全文搜索和批量操作。

    Attributes:
        db_path: 数据库文件路径
    """

    def __init__(self, db_path: str = "video_lens.db") -> None:
        """
        初始化 VideoDatabase

        Args:
            db_path: 数据库文件路径，默认为当前目录下的 'video_lens.db'
        """
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self._connect()
        self.init_db()

    def _connect(self) -> None:
        """建立数据库连接"""
        try:
            # 确保数据库目录存在
            db_dir = os.path.dirname(self.db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)

            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # 启用字典式访问
        except sqlite3.Error as e:
            raise DatabaseError(f"数据库连接失败: {e}")

    def close(self) -> None:
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def __enter__(self) -> "VideoDatabase":
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """上下文管理器退出"""
        self.close()

    def init_db(self) -> None:
        """
        初始化数据库表结构

        创建 videos 表，包含视频的元数据、OCR文本和摘要信息。
        同时创建全文搜索虚拟表和索引。
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()

        # 创建主表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL,
                filename TEXT NOT NULL,
                duration REAL DEFAULT 0,
                width INTEGER DEFAULT 0,
                height INTEGER DEFAULT 0,
                resolution TEXT DEFAULT '',
                codec TEXT DEFAULT '',
                fps REAL DEFAULT 0,
                size INTEGER DEFAULT 0,
                size_mb REAL DEFAULT 0,
                frame_count INTEGER DEFAULT 0,
                format_name TEXT DEFAULT '',
                audio_codec TEXT DEFAULT '',
                audio_sample_rate TEXT DEFAULT '',
                file_hash TEXT DEFAULT '',
                summary_text TEXT DEFAULT '',
                ocr_text TEXT DEFAULT '',
                scene_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建全文搜索虚拟表（使用 FTS5）
        try:
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS videos_fts
                USING fts5(
                    filename,
                    path,
                    summary_text,
                    ocr_text,
                    codec,
                    format_name,
                    content=videos,
                    content_rowid=id
                )
            """)
        except sqlite3.Error:
            # FTS5 可能不可用，回退到普通 LIKE 搜索
            pass

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_videos_path
            ON videos(path)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_videos_filename
            ON videos(filename)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_videos_file_hash
            ON videos(file_hash)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_videos_created_at
            ON videos(created_at)
        """)

        self.conn.commit()

    def insert_video(self, video_data: Dict[str, Any]) -> int:
        """
        插入视频记录

        将视频分析结果插入数据库。如果文件路径已存在，则更新记录。

        Args:
            video_data: 视频数据字典，应包含以下键:
                - path: 文件路径（必需）
                - filename: 文件名（必需）
                - duration, width, height, resolution, codec, fps,
                  size, size_mb, frame_count, format_name,
                  audio_codec, audio_sample_rate, file_hash,
                  summary_text, ocr_text, scene_count

        Returns:
            int: 插入或更新的视频记录ID
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        # 检查是否已存在（通过路径或文件哈希）
        existing = self._find_by_path(video_data.get("path", ""))
        if existing:
            # 更新已有记录
            return self._update_video(existing["id"], video_data)

        cursor = self.conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            cursor.execute("""
                INSERT INTO videos (
                    path, filename, duration, width, height, resolution,
                    codec, fps, size, size_mb, frame_count, format_name,
                    audio_codec, audio_sample_rate, file_hash,
                    summary_text, ocr_text, scene_count,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                video_data.get("path", ""),
                video_data.get("filename", ""),
                video_data.get("duration", 0),
                video_data.get("width", 0),
                video_data.get("height", 0),
                video_data.get("resolution", ""),
                video_data.get("codec", ""),
                video_data.get("fps", 0),
                video_data.get("size", 0),
                video_data.get("size_mb", 0),
                video_data.get("frame_count", 0),
                video_data.get("format_name", ""),
                video_data.get("audio_codec", ""),
                video_data.get("audio_sample_rate", ""),
                video_data.get("file_hash", ""),
                video_data.get("summary_text", ""),
                video_data.get("ocr_text", ""),
                video_data.get("scene_count", 0),
                now,
                now,
            ))

            video_id = cursor.lastrowid
            self.conn.commit()
            return video_id  # type: ignore[return-value]

        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"插入视频记录失败: {e}")

    def _update_video(self, video_id: int, video_data: Dict[str, Any]) -> int:
        """
        更新已有的视频记录

        Args:
            video_id: 视频记录ID
            video_data: 更新的视频数据字典

        Returns:
            int: 更新的视频记录ID
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            cursor.execute("""
                UPDATE videos SET
                    path = ?, filename = ?, duration = ?, width = ?,
                    height = ?, resolution = ?, codec = ?, fps = ?,
                    size = ?, size_mb = ?, frame_count = ?, format_name = ?,
                    audio_codec = ?, audio_sample_rate = ?, file_hash = ?,
                    summary_text = ?, ocr_text = ?, scene_count = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                video_data.get("path", ""),
                video_data.get("filename", ""),
                video_data.get("duration", 0),
                video_data.get("width", 0),
                video_data.get("height", 0),
                video_data.get("resolution", ""),
                video_data.get("codec", ""),
                video_data.get("fps", 0),
                video_data.get("size", 0),
                video_data.get("size_mb", 0),
                video_data.get("frame_count", 0),
                video_data.get("format_name", ""),
                video_data.get("audio_codec", ""),
                video_data.get("audio_sample_rate", ""),
                video_data.get("file_hash", ""),
                video_data.get("summary_text", ""),
                video_data.get("ocr_text", ""),
                video_data.get("scene_count", 0),
                now,
                video_id,
            ))

            self.conn.commit()
            return video_id

        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"更新视频记录失败: {e}")

    def _find_by_path(self, path: str) -> Optional[Dict[str, Any]]:
        """
        通过文件路径查找视频记录

        Args:
            path: 文件路径

        Returns:
            Optional[dict]: 视频记录字典，未找到返回 None
        """
        if not self.conn:
            return None

        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM videos WHERE path = ?", (path,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except sqlite3.Error:
            return None

    def search_videos(self, query: str) -> List[Dict[str, Any]]:
        """
        全文搜索视频

        在视频文件名、路径、摘要文本和OCR文本中搜索关键词。

        Args:
            query: 搜索关键词

        Returns:
            list[dict]: 匹配的视频记录列表
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        search_pattern = f"%{query}%"

        try:
            # 首先尝试 FTS5 全文搜索
            cursor.execute("""
                SELECT v.* FROM videos v
                JOIN videos_fts fts ON v.id = fts.rowid
                WHERE videos_fts MATCH ?
                ORDER BY rank
            """, (query,))
            results = [dict(row) for row in cursor.fetchall()]

            if results:
                return results

            # FTS5 搜索无结果，回退到 LIKE 搜索
            cursor.execute("""
                SELECT * FROM videos
                WHERE filename LIKE ?
                   OR path LIKE ?
                   OR summary_text LIKE ?
                   OR ocr_text LIKE ?
                   OR codec LIKE ?
                   OR format_name LIKE ?
                ORDER BY updated_at DESC
            """, (
                search_pattern, search_pattern, search_pattern,
                search_pattern, search_pattern, search_pattern
            ))
            return [dict(row) for row in cursor.fetchall()]

        except sqlite3.Error:
            # 如果 FTS5 出错，直接使用 LIKE 搜索
            try:
                cursor.execute("""
                    SELECT * FROM videos
                    WHERE filename LIKE ?
                       OR path LIKE ?
                       OR summary_text LIKE ?
                       OR ocr_text LIKE ?
                    ORDER BY updated_at DESC
                """, (
                    search_pattern, search_pattern,
                    search_pattern, search_pattern
                ))
                return [dict(row) for row in cursor.fetchall()]
            except sqlite3.Error as e:
                raise DatabaseError(f"搜索失败: {e}")

    def list_videos(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """
        列出所有已索引的视频

        Args:
            limit: 返回结果数量限制，默认100
            offset: 结果偏移量，默认0

        Returns:
            list[dict]: 视频记录列表
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("""
                SELECT * FROM videos
                ORDER BY updated_at DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise DatabaseError(f"列出视频失败: {e}")

    def get_video(self, video_id: int) -> Optional[Dict[str, Any]]:
        """
        获取单个视频详情

        Args:
            video_id: 视频记录ID

        Returns:
            Optional[dict]: 视频记录字典，未找到返回 None
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM videos WHERE id = ?", (video_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except sqlite3.Error as e:
            raise DatabaseError(f"获取视频详情失败: {e}")

    def delete_video(self, video_id: int) -> bool:
        """
        删除视频记录

        Args:
            video_id: 视频记录ID

        Returns:
            bool: 是否删除成功
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("DELETE FROM videos WHERE id = ?", (video_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"删除视频记录失败: {e}")

    def delete_by_path(self, path: str) -> bool:
        """
        通过文件路径删除视频记录

        Args:
            path: 文件路径

        Returns:
            bool: 是否删除成功
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("DELETE FROM videos WHERE path = ?", (path,))
            self.conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"删除视频记录失败: {e}")

    def clean_all(self) -> int:
        """
        清理所有索引数据

        删除所有视频记录，重置数据库。

        Returns:
            int: 删除的记录数量
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) as cnt FROM videos")
            count = cursor.fetchone()["cnt"]  # type: ignore[index]

            cursor.execute("DELETE FROM videos")
            # 重建 FTS 索引
            try:
                cursor.execute("INSERT INTO videos_fts(videos_fts) VALUES('rebuild')")
            except sqlite3.Error:
                pass

            self.conn.commit()
            return count
        except sqlite3.Error as e:
            self.conn.rollback()
            raise DatabaseError(f"清理数据库失败: {e}")

    def count(self) -> int:
        """
        获取已索引视频总数

        Returns:
            int: 视频记录总数
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) as cnt FROM videos")
            result = cursor.fetchone()
            return result["cnt"] if result else 0  # type: ignore[index]
        except sqlite3.Error:
            return 0

    def vacuum(self) -> None:
        """
        压缩数据库

        回收数据库中已删除数据占用的空间。
        """
        if not self.conn:
            raise DatabaseError("数据库连接未建立")

        try:
            cursor = self.conn.cursor()
            cursor.execute("VACUUM")
            self.conn.commit()
        except sqlite3.Error as e:
            raise DatabaseError(f"数据库压缩失败: {e}")
