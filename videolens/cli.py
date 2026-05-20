# -*- coding: utf-8 -*-
"""
videolens.cli - CLI 命令行入口

使用 click 库提供命令行界面，支持视频索引、搜索、信息查看、
摘要生成、关键帧提取、时间轴可视化等功能。
"""

import json
import os
import sys
from typing import Optional

import click

from videolens import __version__
from videolens.core.analyzer import VideoAnalyzer
from videolens.core.database import DatabaseError, VideoDatabase
from videolens.core.extractor import (
    FFprobeNotFoundError,
    FrameExtractionError,
    MetadataExtractionError,
    VideoExtractor,
    VideoFormatError,
    VideoLensError,
)
from videolens.core.scanner import DirectoryScanner, ScanError
from videolens.utils.display import (
    console,
    print_error,
    print_info,
    print_progress,
    print_search_results,
    print_success,
    print_timeline,
    print_video_info,
    print_video_list,
    print_warning,
)


# 默认数据库路径
DEFAULT_DB_PATH = "video_lens.db"


@click.group()
@click.version_option(version=__version__, prog_name="video-lens")
def main() -> None:
    """
    VideoLens - 轻量级本地视频智能搜索与摘要分析引擎

    使用 ffprobe/ffmpeg 进行视频分析，SQLite 存储索引，
    支持多格式视频的元数据提取、OCR文本识别和全文搜索。
    """
    pass


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--recursive", "-r",
    is_flag=True,
    default=True,
    help="递归扫描子目录（默认开启）"
)
@click.option(
    "--no-recursive",
    is_flag=True,
    default=False,
    help="不递归扫描子目录"
)
@click.option(
    "--db", "-d",
    default=DEFAULT_DB_PATH,
    help=f"数据库文件路径（默认: {DEFAULT_DB_PATH}）"
)
@click.option(
    "--min-size",
    default=1.0,
    type=float,
    help="最小文件大小（MB），默认1MB"
)
def index(
    path: str,
    recursive: bool,
    no_recursive: bool,
    db: str,
    min_size: float
) -> None:
    """
    索引视频文件

    扫描指定目录中的视频文件，提取元数据并建立索引。

    PATH: 要扫描的目录或视频文件路径
    """
    recursive = recursive and not no_recursive

    console.print(f"\n[bold cyan]VideoLens 视频索引[/bold cyan]")
    console.print(f"  目标路径: {path}")
    console.print(f"  递归扫描: {'是' if recursive else '否'}")
    console.print(f"  最小大小: {min_size} MB")
    console.print(f"  数据库: {db}")
    console.print()

    try:
        # 初始化扫描器
        scanner = DirectoryScanner()

        # 如果是文件，直接索引
        if os.path.isfile(path):
            video_files = [os.path.abspath(path)]
        else:
            # 扫描目录
            print_info("正在扫描目录...")
            video_files = scanner.scan(path, recursive=recursive)
            # 过滤小文件
            video_files = scanner.filter_by_size(video_files, min_size_mb=min_size)

        if not video_files:
            print_warning("未找到符合条件的视频文件")
            return

        print_info(f"找到 {len(video_files)} 个视频文件，开始索引...")

        # 初始化分析器和数据库
        analyzer = VideoAnalyzer()
        database = VideoDatabase(db_path=db)

        success_count = 0
        error_count = 0

        for idx, video_path in enumerate(video_files, 1):
            print_progress(idx, len(video_files), os.path.basename(video_path))

            try:
                # 综合分析
                analysis = analyzer.analyze(video_path)
                metadata = analysis["metadata"]

                # 构建数据库记录
                video_data = {
                    "path": os.path.abspath(video_path),
                    "filename": os.path.basename(video_path),
                    "duration": metadata.get("duration", 0),
                    "width": metadata.get("width", 0),
                    "height": metadata.get("height", 0),
                    "resolution": metadata.get("resolution", ""),
                    "codec": metadata.get("codec", ""),
                    "fps": metadata.get("fps", 0),
                    "size": metadata.get("size", 0),
                    "size_mb": metadata.get("size_mb", 0),
                    "frame_count": metadata.get("frame_count", 0),
                    "format_name": metadata.get("format_name", ""),
                    "audio_codec": metadata.get("audio_codec", ""),
                    "audio_sample_rate": metadata.get("audio_sample_rate", ""),
                    "file_hash": analysis.get("file_hash", ""),
                    "summary_text": "",
                    "ocr_text": analysis.get("ocr_text", ""),
                    "scene_count": len(analysis.get("scene_changes", [])),
                }

                # 插入数据库
                database.insert_video(video_data)
                success_count += 1

            except VideoLensError as e:
                error_count += 1
                console.print(f"\n  [dim]跳过 {os.path.basename(video_path)}: {e}[/dim]")
            except Exception as e:
                error_count += 1
                console.print(f"\n  [dim]跳过 {os.path.basename(video_path)}: {e}[/dim]")

        database.close()

        # 显示结果
        console.print()
        print_success(
            f"索引完成! 成功: {success_count}, 失败: {error_count}, "
            f"总计: {len(video_files)}"
        )

    except ScanError as e:
        print_error(f"扫描失败: {e}")
        sys.exit(1)
    except DatabaseError as e:
        print_error(f"数据库错误: {e}")
        sys.exit(1)
    except FFprobeNotFoundError as e:
        print_error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n\n[yellow]用户中断操作[/yellow]")
        sys.exit(130)


@main.command()
@click.argument("query")
@click.option(
    "--db", "-d",
    default=DEFAULT_DB_PATH,
    help=f"数据库文件路径（默认: {DEFAULT_DB_PATH}）"
)
@click.option(
    "--format", "-f",
    "output_format",
    type=click.Choice(["text", "json"], case_sensitive=False),
    default="text",
    help="输出格式（默认: text）"
)
def search(query: str, db: str, output_format: str) -> None:
    """
    搜索已索引的视频

    在已索引的视频数据库中搜索关键词。

    QUERY: 搜索关键词
    """
    try:
        database = VideoDatabase(db_path=db)
        results = database.search_videos(query)
        database.close()

        if output_format == "json":
            # JSON 格式输出
            output = json.dumps(results, ensure_ascii=False, indent=2)
            click.echo(output)
        else:
            # 文本格式输出（带高亮）
            print_search_results(results, query=query)

    except DatabaseError as e:
        print_error(f"数据库错误: {e}")
        sys.exit(1)


@main.command()
@click.argument("video_path", type=click.Path(exists=True))
def info(video_path: str) -> None:
    """
    显示视频详细信息

    提取并显示指定视频的完整元数据信息。

    VIDEO_PATH: 视频文件路径
    """
    try:
        extractor = VideoExtractor()
        metadata = extractor.extract_metadata(video_path)

        # 添加路径信息
        metadata["path"] = os.path.abspath(video_path)
        metadata["filename"] = os.path.basename(video_path)

        print_video_info(metadata)

    except FFprobeNotFoundError as e:
        print_error(str(e))
        sys.exit(1)
    except VideoFormatError as e:
        print_error(str(e))
        sys.exit(1)
    except MetadataExtractionError as e:
        print_error(f"元数据提取失败: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print_error(f"文件不存在: {video_path}")
        sys.exit(1)


@main.command()
@click.argument("video_path", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    type=click.Path(),
    default=None,
    help="摘要输出文件路径（不指定则输出到终端）"
)
def summary(video_path: str, output: Optional[str]) -> None:
    """
    生成视频摘要

    基于视频元数据、场景变化和OCR文本，生成视频摘要。

    VIDEO_PATH: 视频文件路径
    """
    try:
        print_info("正在分析视频并生成摘要...")

        analyzer = VideoAnalyzer()
        summary_text = analyzer.generate_summary(video_path)

        if output:
            # 写入文件
            output_path = os.path.abspath(output)
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(summary_text)
            print_success(f"摘要已保存到: {output_path}")
        else:
            # 输出到终端
            console.print()
            console.print(summary_text)
            console.print()

    except FFprobeNotFoundError as e:
        print_error(str(e))
        sys.exit(1)
    except VideoLensError as e:
        print_error(f"分析失败: {e}")
        sys.exit(1)


@main.command()
@click.argument("video_path", type=click.Path(exists=True))
@click.option(
    "--output-dir", "-o",
    type=click.Path(),
    default="frames_output",
    help="帧输出目录（默认: frames_output）"
)
@click.option(
    "--interval", "-i",
    type=float,
    default=5.0,
    help="提取间隔（秒），默认5秒"
)
@click.option(
    "--scene", "-s",
    is_flag=True,
    default=False,
    help="基于场景变化提取关键帧（替代固定间隔）"
)
def frames(
    video_path: str,
    output_dir: str,
    interval: float,
    scene: bool
) -> None:
    """
    提取视频关键帧

    从视频中按固定间隔或基于场景变化提取关键帧。

    VIDEO_PATH: 视频文件路径
    """
    try:
        extractor = VideoExtractor()
        output_dir = os.path.abspath(output_dir)

        if scene:
            print_info("正在基于场景变化提取关键帧...")
            extracted_frames = extractor.extract_key_frames(
                video_path, output_dir, max_frames=50
            )
        else:
            print_info(f"正在按 {interval} 秒间隔提取帧...")
            extracted_frames = extractor.extract_frames(
                video_path, output_dir, interval=interval
            )

        if extracted_frames:
            print_success(
                f"提取完成! 共提取 {len(extracted_frames)} 帧，"
                f"保存到: {output_dir}"
            )
            # 显示提取的帧列表
            console.print("\n[bold]提取的帧文件:[/bold]")
            for frame_path in extracted_frames[:20]:
                console.print(f"  - {os.path.basename(frame_path)}")
            if len(extracted_frames) > 20:
                console.print(f"  ... 还有 {len(extracted_frames) - 20} 帧")
            console.print()
        else:
            print_warning("未提取到任何帧")

    except FFprobeNotFoundError as e:
        print_error(str(e))
        sys.exit(1)
    except FrameExtractionError as e:
        print_error(f"帧提取失败: {e}")
        sys.exit(1)
    except VideoLensError as e:
        print_error(str(e))
        sys.exit(1)


@main.command()
@click.argument("video_path", type=click.Path(exists=True))
def timeline(video_path: str) -> None:
    """
    显示视频时间轴可视化

    在终端中以文本形式展示视频的时间轴，标记场景变化和文本事件。

    VIDEO_PATH: 视频文件路径
    """
    try:
        print_info("正在分析视频时间轴...")

        analyzer = VideoAnalyzer()
        timeline_data = analyzer.get_timeline(video_path)

        # 获取视频总时长
        metadata = analyzer.extractor.extract_metadata(video_path)
        duration = metadata.get("duration", 0)

        print_timeline(timeline_data, total_duration=duration)

    except FFprobeNotFoundError as e:
        print_error(str(e))
        sys.exit(1)
    except VideoLensError as e:
        print_error(f"分析失败: {e}")
        sys.exit(1)


@main.command("list")
@click.option(
    "--db", "-d",
    default=DEFAULT_DB_PATH,
    help=f"数据库文件路径（默认: {DEFAULT_DB_PATH}）"
)
@click.option(
    "--limit", "-l",
    default=50,
    type=int,
    help="显示数量限制（默认: 50）"
)
def list_cmd(db: str, limit: int) -> None:
    """
    列出所有已索引的视频

    显示数据库中所有已索引的视频文件列表。
    """
    try:
        database = VideoDatabase(db_path=db)
        videos = database.list_videos(limit=limit)
        total = database.count()
        database.close()

        print_video_list(videos)

        if total > limit:
            console.print(f"  [dim]共 {total} 个视频，当前显示 {limit} 个[/dim]")
            console.print()

    except DatabaseError as e:
        print_error(f"数据库错误: {e}")
        sys.exit(1)


@main.command()
@click.option(
    "--db", "-d",
    default=DEFAULT_DB_PATH,
    help=f"数据库文件路径（默认: {DEFAULT_DB_PATH}）"
)
@click.option(
    "--force", "-f",
    is_flag=True,
    default=False,
    help="跳过确认，直接清理"
)
def clean(db: str, force: bool) -> None:
    """
    清理索引数据库

    删除数据库中所有已索引的视频记录。
    """
    if not force:
        # 确认操作
        try:
            database = VideoDatabase(db_path=db)
            count = database.count()
            database.close()

            if count == 0:
                print_info("数据库中没有需要清理的记录")
                return

            confirm = click.confirm(
                f"确定要清理 {count} 条视频索引记录吗？此操作不可撤销。",
                default=False
            )
            if not confirm:
                print_info("操作已取消")
                return
        except DatabaseError:
            pass

    try:
        database = VideoDatabase(db_path=db)
        deleted_count = database.clean_all()
        database.close()
        print_success(f"已清理 {deleted_count} 条索引记录")
    except DatabaseError as e:
        print_error(f"清理失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
