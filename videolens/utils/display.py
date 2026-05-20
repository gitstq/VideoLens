# -*- coding: utf-8 -*-
"""
videolens.utils.display - 显示工具模块

使用 rich 库美化终端输出，提供视频信息格式化显示、
时间轴可视化、搜索结果展示和关键词高亮功能。
"""

import math
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box

# 创建全局 Console 实例
console = Console()


def print_video_info(metadata: Dict[str, Any]) -> None:
    """
    格式化显示视频详细信息

    使用 rich 库以表格形式展示视频的元数据信息。

    Args:
        metadata: 视频元数据字典，包含 duration, resolution, codec, fps,
                  size, size_mb, bitrate, frame_count, audio_codec,
                  audio_sample_rate, format_name 等字段
    """
    # 构建信息表格
    table = Table(
        title="[bold cyan]视频详细信息[/bold cyan]",
        box=box.ROUNDED,
        show_header=False,
        title_justify="left",
        padding=(0, 2),
    )

    table.add_column("属性", style="bold yellow", width=16)
    table.add_column("值", style="white")

    # 添加基本信息行
    duration = metadata.get("duration", 0)
    minutes = int(duration) // 60
    seconds = int(duration) % 60

    info_rows = [
        ("文件路径", metadata.get("path", "N/A")),
        ("文件名", metadata.get("filename", "N/A")),
        ("时长", f"{minutes:02d}:{seconds:02d} ({duration:.1f}秒)"),
        ("分辨率", f"{metadata.get('resolution', 'N/A')} "
                  f"({metadata.get('width', 0)}x{metadata.get('height', 0)})"),
        ("视频编码", metadata.get("codec", "N/A")),
        ("帧率", f"{metadata.get('fps', 0)} fps"),
        ("总帧数", f"{metadata.get('frame_count', 0):,}"),
        ("文件大小", f"{metadata.get('size_mb', 0):.2f} MB "
                  f"({metadata.get('size', 0):,} 字节)"),
        ("比特率", f"{metadata.get('bitrate', 0):,} bps"),
        ("容器格式", metadata.get("format_name", "N/A")),
        ("音频编码", metadata.get("audio_codec", "N/A")),
        ("音频采样率", metadata.get("audio_sample_rate", "N/A")),
    ]

    for label, value in info_rows:
        table.add_row(label, str(value))

    console.print()
    console.print(table)
    console.print()


def print_timeline(timeline_data: List[Dict[str, Any]], total_duration: float = 0) -> None:
    """
    时间轴可视化（终端文本可视化）

    在终端中以文本形式展示视频的时间轴，标记场景变化和文本事件。

    Args:
        timeline_data: 时间轴数据列表，每个元素包含:
            - time: 时间点（秒）
            - time_str: 格式化的时间字符串
            - type: 事件类型 ('scene_change', 'text', 'start', 'end')
            - description: 事件描述
            - score: 变化分数
        total_duration: 视频总时长（秒），用于计算比例
    """
    if not timeline_data:
        console.print("[yellow]没有时间轴数据[/yellow]")
        return

    # 确定总时长
    if total_duration <= 0:
        total_duration = max(item.get("time", 0) for item in timeline_data)

    if total_duration <= 0:
        console.print("[yellow]视频时长为0[/yellow]")
        return

    # 时间轴宽度（字符数）
    timeline_width = 60

    console.print()
    console.print(Panel(
        "[bold cyan]视频时间轴[/bold cyan]",
        box=box.ROUNDED
    ))

    # 时间刻度
    console.print()
    console.print("  [dim]" + "-" * timeline_width + "[/dim]")
    console.print("  [dim]0:00" + " " * (timeline_width - 20) + f"{_format_seconds(total_duration)}[/dim]")
    console.print("  [dim]" + "-" * timeline_width + "[/dim]")
    console.print()

    # 事件类型对应的符号和颜色
    event_styles = {
        "start": ("[", "[bold green]"),
        "end": ("]", "[bold red]"),
        "scene_change": ("|", "[bold yellow]"),
        "text": ("T", "[bold blue]"),
    }

    # 绘制每个事件
    for item in timeline_data:
        event_type = item.get("type", "scene_change")
        time_val = item.get("time", 0)
        description = item.get("description", "")
        time_str = item.get("time_str", _format_seconds(time_val))

        # 计算在时间轴上的位置
        position = int((time_val / total_duration) * (timeline_width - 1))
        position = max(0, min(position, timeline_width - 1))

        # 获取事件样式
        symbol, color = event_styles.get(event_type, ("*", "[white]"))

        # 构建时间轴行
        bar = " " * position + color + symbol + "[/color]" + " " * (timeline_width - position - 1)

        # 显示事件信息
        console.print(f"  {bar}  {time_str}  {color}{description}[/color]")

    console.print()

    # 图例
    legend_table = Table(box=None, show_header=False, padding=(0, 1))
    legend_table.add_column("符号", width=4)
    legend_table.add_column("说明")

    legend_table.add_row("[bold green][[/bold green]", "视频开始")
    legend_table.add_row("[bold red]][/bold red]", "视频结束")
    legend_table.add_row("[bold yellow]|[/bold yellow]", "场景切换")
    legend_table.add_row("[bold blue]T[/bold blue]", "文本识别")

    console.print("  图例:")
    console.print(legend_table)
    console.print()


def print_search_results(
    results: List[Dict[str, Any]],
    query: str = "",
    max_display: int = 20
) -> None:
    """
    搜索结果展示

    使用 rich 表格展示搜索结果，支持关键词高亮。

    Args:
        results: 搜索结果列表，每个元素为视频记录字典
        query: 搜索关键词，用于高亮显示
        max_display: 最大显示数量，默认20
    """
    if not results:
        console.print()
        console.print(f"[yellow]没有找到匹配 '{query}' 的视频[/yellow]")
        console.print()
        return

    # 限制显示数量
    display_results = results[:max_display]

    console.print()
    console.print(Panel(
        f"[bold cyan]搜索结果[/bold cyan] "
        f"(共 {len(results)} 条，显示前 {len(display_results)} 条)"
        + (f" - 关键词: [bold red]{query}[/bold red]" if query else ""),
        box=box.ROUNDED
    ))

    # 构建结果表格
    table = Table(
        box=box.SIMPLE,
        show_header=True,
        header_style="bold cyan",
        padding=(0, 1),
    )

    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("文件名", style="white", min_width=20)
    table.add_column("时长", width=10, justify="center")
    table.add_column("分辨率", width=12, justify="center")
    table.add_column("大小", width=10, justify="right")
    table.add_column("编码", width=8, justify="center")
    table.add_column("索引时间", width=16, justify="center")

    for video in display_results:
        video_id = video.get("id", "")
        filename = video.get("filename", "N/A")

        # 高亮文件名中的关键词
        if query:
            filename = _highlight_text(filename, query)

        duration = video.get("duration", 0)
        duration_str = _format_seconds(duration)

        resolution = video.get("resolution", "N/A")
        size_mb = video.get("size_mb", 0)
        size_str = f"{size_mb:.1f} MB"
        codec = video.get("codec", "N/A")
        created_at = video.get("created_at", "N/A")

        table.add_row(
            str(video_id),
            filename,
            duration_str,
            resolution,
            size_str,
            codec,
            str(created_at),
        )

    console.print()
    console.print(table)
    console.print()

    if len(results) > max_display:
        console.print(
            f"  [dim]还有 {len(results) - max_display} 条结果未显示[/dim]"
        )
        console.print()


def print_video_list(videos: List[Dict[str, Any]]) -> None:
    """
    列出所有已索引视频

    Args:
        videos: 视频记录列表
    """
    if not videos:
        console.print()
        console.print("[yellow]数据库中没有已索引的视频[/yellow]")
        console.print()
        return

    console.print()
    console.print(Panel(
        f"[bold cyan]已索引视频列表[/bold cyan] (共 {len(videos)} 个)",
        box=box.ROUNDED
    ))

    table = Table(
        box=box.SIMPLE,
        show_header=True,
        header_style="bold cyan",
        padding=(0, 1),
    )

    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("文件名", style="white", min_width=25)
    table.add_column("时长", width=10, justify="center")
    table.add_column("分辨率", width=12, justify="center")
    table.add_column("大小", width=10, justify="right")
    table.add_column("编码", width=8, justify="center")

    for video in videos:
        video_id = video.get("id", "")
        filename = video.get("filename", "N/A")
        duration = video.get("duration", 0)
        duration_str = _format_seconds(duration)
        resolution = video.get("resolution", "N/A")
        size_mb = video.get("size_mb", 0)
        size_str = f"{size_mb:.1f} MB"
        codec = video.get("codec", "N/A")

        table.add_row(
            str(video_id),
            filename,
            duration_str,
            resolution,
            size_str,
            codec,
        )

    console.print()
    console.print(table)
    console.print()


def highlight_keywords(text: str, keywords: List[str]) -> str:
    """
    关键词高亮

    在文本中高亮显示指定的关键词列表。

    Args:
        text: 原始文本
        keywords: 要高亮的关键词列表

    Returns:
        str: 带有 rich 标记的高亮文本
    """
    if not text or not keywords:
        return text

    result = text
    for keyword in keywords:
        if keyword:
            result = _highlight_text(result, keyword)

    return result


def print_progress(current: int, total: int, description: str = "") -> None:
    """
    打印进度信息

    Args:
        current: 当前进度
        total: 总数
        description: 进度描述
    """
    if total <= 0:
        return

    percentage = (current / total) * 100
    bar_width = 30
    filled = int(bar_width * current / total)
    bar = "[green]" + "=" * filled + "[/green]" + "-" * (bar_width - filled)

    desc = f" {description}" if description else ""
    console.print(
        f"\r  [{bar}] {percentage:5.1f}% ({current}/{total}){desc}",
        end="",
    )

    # 完成时换行
    if current >= total:
        console.print()


def print_error(message: str) -> None:
    """
    打印错误信息

    Args:
        message: 错误信息
    """
    console.print(f"\n[bold red]错误:[/bold red] {message}\n")


def print_warning(message: str) -> None:
    """
    打印警告信息

    Args:
        message: 警告信息
    """
    console.print(f"\n[bold yellow]警告:[/bold yellow] {message}\n")


def print_success(message: str) -> None:
    """
    打印成功信息

    Args:
        message: 成功信息
    """
    console.print(f"\n[bold green]成功:[/bold green] {message}\n")


def print_info(message: str) -> None:
    """
    打印信息

    Args:
        message: 信息文本
    """
    console.print(f"[cyan]{message}[/cyan]")


def _highlight_text(text: str, keyword: str) -> str:
    """
    在文本中高亮指定关键词（使用 rich 标记）

    Args:
        text: 原始文本
        keyword: 要高亮的关键词

    Returns:
        str: 带有高亮标记的文本
    """
    if not keyword or not text:
        return text

    # 不区分大小写替换
    import re
    pattern = re.compile(
        re.escape(keyword),
        re.IGNORECASE
    )
    return pattern.sub(
        lambda m: f"[bold red]{m.group()}[/bold red]",
        text
    )


def _format_seconds(seconds: float) -> str:
    """
    将秒数格式化为 MM:SS 或 HH:MM:SS 格式

    Args:
        seconds: 秒数

    Returns:
        str: 格式化的时间字符串
    """
    if seconds <= 0:
        return "00:00"

    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"
