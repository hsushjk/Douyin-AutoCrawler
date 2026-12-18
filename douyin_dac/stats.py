#!/usr/bin/env python3
import os
from . import downloader
from .store import DownloadStore
from .ui import Colors, clear_screen, print_banner, print_title


def _count_folder(dirpath):
    videos = 0
    danmaku = 0
    size = 0
    try:
        with os.scandir(dirpath) as it:
            for entry in it:
                try:
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    size += entry.stat(follow_symlinks=False).st_size
                except OSError:
                    continue
                low = entry.name.lower()
                if low.endswith('.mp4'):
                    videos += 1
                elif low.endswith('.ass'):
                    danmaku += 1
    except OSError:
        pass
    return videos, danmaku, size


def show(config):
    c = Colors
    clear_screen()
    print_banner()
    print_title("统 计 信 息")
    root = config.get('download_dir', 'douyin_downloads')
    if not os.path.isabs(root):
        root = os.path.join(os.getcwd(), root)
    total_files = 0
    total_size = 0
    total_videos = 0
    total_danmaku = 0
    folders = []
    root_videos = root_danmaku = 0
    root_size = 0
    if os.path.isdir(root):
        try:
            entries = list(os.scandir(root))
        except OSError:
            entries = []
        for entry in entries:
            full = entry.path
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_file:
                try:
                    root_size += entry.stat(follow_symlinks=False).st_size
                except OSError:
                    pass
                total_files += 1
                low = entry.name.lower()
                if low.endswith('.mp4'):
                    root_videos += 1
                    total_videos += 1
                elif low.endswith('.ass'):
                    root_danmaku += 1
                    total_danmaku += 1
            elif is_dir:
                v, d, sz = _count_folder(full)
                folders.append((entry.name, v, d, sz))
                total_videos += v
                total_danmaku += d
                total_files += v + d
        total_size = root_size + sum(f[3] for f in folders)
    store = DownloadStore()
    versions = downloader.get_versions(config)
    print(f"\n{c.BRIGHT_BLUE}基本配置:{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}下载目录:{c.RESET} {c.BRIGHT_GREEN}{root}{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}当前渠道:{c.RESET} {c.BRIGHT_GREEN}{config.describe_selection()}{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}已下载记录:{c.RESET} {c.BRIGHT_GREEN}{store.count} 个视频{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}本地视频文件:{c.RESET} {c.BRIGHT_GREEN}{total_videos} 个{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}本地弹幕文件:{c.RESET} {c.BRIGHT_GREEN}{total_danmaku} 个{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}占用空间:{c.RESET} {c.BRIGHT_GREEN}{total_size / 1024 / 1024:.1f} MB{c.RESET}")
    print(f"\n{c.BRIGHT_BLUE}分类统计:{c.RESET}")
    if root_videos or root_danmaku:
        print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}根目录:{c.RESET} 视频 {c.BRIGHT_GREEN}{root_videos}{c.RESET} 个 / 弹幕 {c.BRIGHT_GREEN}{root_danmaku}{c.RESET} 个")
    if folders:
        rows = sorted(folders, key=lambda x: x[1] + x[2], reverse=True)
        for name, v, d, sz in rows:
            print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}{name}:{c.RESET} 视频 {c.BRIGHT_GREEN}{v}{c.RESET} 个 / 弹幕 {c.BRIGHT_GREEN}{d}{c.RESET} 个 / {sz / 1024 / 1024:.1f} MB")
    if not folders and not root_videos and not root_danmaku:
        print(f"  {c.DIM}（下载目录为空）{c.RESET}")
    print(f"\n{c.BRIGHT_BLUE}工具版本:{c.RESET}")
    print(f"  {c.BRIGHT_WHITE}•{c.RESET} {c.BRIGHT_BLUE}yt-dlp:{c.RESET} {c.BRIGHT_GREEN}{versions.get('yt-dlp', '未知')}{c.RESET}")
    print(f"{c.CYAN}{'=' * 60}{c.RESET}")
