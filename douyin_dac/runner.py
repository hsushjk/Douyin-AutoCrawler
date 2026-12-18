#!/usr/bin/env python3
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from . import discovery, downloader, danmaku
from .cookies import ensure_cookie_path
from .store import DownloadStore
from .ui import Colors
_PRINT_LOCK = threading.Lock()


def _log(*args):
    with _PRINT_LOCK:
        print(*args, flush=True)


def _resolve_root(config):
    root = config.get('download_dir', 'douyin_downloads')
    if not os.path.isabs(root):
        root = os.path.join(os.getcwd(), root)
    return root


def _scan_dir(path, totals):
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        _scan_dir(entry.path, totals)
                        continue
                    if entry.name.endswith(('.part', '.ytdl')):
                        continue
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    size = entry.stat(follow_symlinks=False).st_size
                except OSError:
                    continue
                totals['files'] += 1
                totals['size'] += size
                if entry.name.lower().endswith('.mp4'):
                    totals['videos'] += 1
                    totals['vsize'] += size
    except OSError:
        pass


_SCAN_TTL = 30.0
_SCAN_CACHE = {'root': None, 'time': 0.0, 'stats': None}
_SCAN_LOCK = threading.Lock()
_LIVE = {'root': None, 'stats': None}
_LIVE_LOCK = threading.Lock()


def scan_stats(config, force=False):
    root = _resolve_root(config)
    now = time.time()
    with _SCAN_LOCK:
        cached = _SCAN_CACHE
        if not force and cached['stats'] is not None and cached['root'] == root and now - cached['time'] < _SCAN_TTL:
            return dict(cached['stats'])
        totals = {'files': 0, 'size': 0, 'videos': 0, 'vsize': 0}
        _scan_dir(root, totals)
        _SCAN_CACHE.update({'root': root, 'time': now, 'stats': totals})
        return dict(totals)


def refresh_stats(config):
    stats = scan_stats(config, force=True)
    with _LIVE_LOCK:
        _LIVE['root'] = _resolve_root(config)
        _LIVE['stats'] = stats
    return dict(stats)


def record_added(config, path, is_video):
    if not path:
        return
    root = _resolve_root(config)
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    with _LIVE_LOCK:
        if _LIVE['stats'] is None or _LIVE['root'] != root:
            return
        stats = _LIVE['stats']
        stats['files'] += 1
        stats['size'] += size
        if is_video:
            stats['videos'] += 1
            stats['vsize'] += size


def _current_stats(config):
    root = _resolve_root(config)
    with _LIVE_LOCK:
        if _LIVE['stats'] is not None and _LIVE['root'] == root:
            return dict(_LIVE['stats'])
    return scan_stats(config)


def _category_dir(base, category, config):
    name = category.get('folder') or category.get('name', 'other').replace('精选·', '')
    safe = ''.join(c for c in name if c not in '\\/:*?"<>|').strip() or 'other'
    return os.path.join(base, safe)


def _limits_reached(config, started_at, completed_rounds=0):
    max_rounds = int(config.get('max_rounds', 0) or 0)
    if max_rounds > 0 and completed_rounds >= max_rounds:
        return f'已达到下载回合数上限 {max_rounds} 轮'
    max_hours = float(config.get('max_hours', 0) or 0)
    if max_hours > 0 and time.time() - started_at >= max_hours * 3600:
        return f'已达到运行时长上限 {max_hours:g} 小时'
    max_gb = float(config.get('max_total_gb', 0) or 0)
    if max_gb > 0:
        stats = _current_stats(config)
        if stats['vsize'] >= max_gb * 1024 ** 3:
            return f'已下载视频总量达到上限 {max_gb:g} GB（当前 {stats["vsize"] / 1024 ** 3:.2f} GB）'
    return None


def _download_one(video, dest, index, total, config, ytdlp, cookie_path, store, started_at, completed_rounds):
    stop = _limits_reached(config, started_at, completed_rounds)
    if stop:
        _log(f"    {Colors.YELLOW}[停止] {stop}{Colors.RESET}")
        return False, stop
    title = video.get('title') or video['id']
    author = video.get('author') or '未知'
    dur = video.get('duration') or 0
    q = video.get('quality_tier') or video.get('height')
    qinfo = f" | {q}p" if q else ''
    _log(f"  [{index}/{total}] {author}{qinfo} | {dur}s | {title}")
    ok, msg = downloader.download(video, dest, config, ytdlp, cookie_path)
    if ok:
        store.add(video['id'])
        saved = video.get('saved_path') or downloader.video_path(video, dest)
        record_added(config, saved, True)
        _log(f"    {Colors.GREEN}[成功] {msg}{Colors.RESET}")
        if config.get('download_danmaku', False):
            dok, dmsg = danmaku.save_danmaku(video, saved, config, cookie_path)
            if dok:
                record_added(config, os.path.splitext(saved)[0] + '.ass', False)
                _log(f"    {Colors.GREEN}[弹幕] {dmsg}{Colors.RESET}")
            else:
                _log(f"    {Colors.YELLOW}[弹幕] 未保存：{dmsg}{Colors.RESET}")
    else:
        _log(f"    {Colors.RED}[失败] {msg}{Colors.RESET}")
    return ok, msg


def _print_round_stats(config, round_no, success_total, failed_total, store, started_at):
    c = Colors
    stats = _current_stats(config)
    total_files, total_size = stats['files'], stats['size']
    vcount, vsize = stats['videos'], stats['vsize']
    print(f"\n{c.CYAN}{'-' * 60}{c.RESET}")
    print(f"{c.BOLD}第 {round_no} 轮统计{c.RESET}")
    print(f"  {c.BRIGHT_BLUE}本轮成功:{c.RESET} {c.BRIGHT_GREEN}{success_total}{c.RESET}  {c.BRIGHT_BLUE}失败:{c.RESET} {c.BRIGHT_RED}{failed_total}{c.RESET}")
    print(f"  {c.BRIGHT_BLUE}累计去重记录:{c.RESET} {c.BRIGHT_GREEN}{store.count}{c.RESET}")
    print(f"  {c.BRIGHT_BLUE}本地文件:{c.RESET} {c.BRIGHT_GREEN}{total_files} 个 / {total_size / 1024 / 1024:.1f} MB{c.RESET}")
    print(f"  {c.BRIGHT_BLUE}视频文件:{c.RESET} {c.BRIGHT_GREEN}{vcount} 个 / {vsize / 1024 ** 3:.2f} GB{c.RESET}")
    elapsed = time.time() - started_at
    max_hours = float(config.get('max_hours', 0) or 0)
    if max_hours > 0:
        print(f"  {c.BRIGHT_BLUE}已运行:{c.RESET} {elapsed / 60:.1f} 分钟 / 上限 {max_hours:g} 小时")
    print(f"{c.CYAN}{'-' * 60}{c.RESET}")


def run_rounds(config):
    c = Colors
    downloader.clear_interrupt()
    downloader.install_interrupt_handler()
    cookie_path = ensure_cookie_path(config)
    ytdlp = downloader.find_tools(config)
    if not ytdlp:
        print(f"{c.YELLOW}[warning] 未找到 yt-dlp，将降级为 requests 直链下载。{c.RESET}")
    store = DownloadStore()
    base_dir = config.get('download_dir', 'douyin_downloads')
    if not os.path.isabs(base_dir):
        base_dir = os.path.join(os.getcwd(), base_dir)
    categories = config.selected()
    workers = max(1, int(config.get('max_workers', 4) or 4))
    batches_per_round = max(1, int(config.get('batches_per_round', 3) or 3))
    from .config import BATCH_SIZE
    batch_size = int(BATCH_SIZE or 20)
    started_at = time.time()
    round_no = 0
    interrupted = False
    try:
        print(f"{c.DIM}  [信息] 正在统计本地文件（仅开始时扫描一次）...{c.RESET}", flush=True)
        refresh_stats(config)
        while True:
            stop = _limits_reached(config, started_at, round_no)
            if stop:
                print(f"\n{c.YELLOW}[停止] {stop}{c.RESET}")
                break
            round_no += 1
            print(f"\n{c.CYAN}{'=' * 60}{c.RESET}")
            print(f"{c.BOLD}  第 {round_no} 轮{c.RESET}")
            print(f"{c.CYAN}{'=' * 60}{c.RESET}")
            print(f"  {c.BRIGHT_BLUE}下载并发数:{c.RESET} {c.BRIGHT_GREEN}{workers}{c.RESET}")
            print(f"  {c.BRIGHT_BLUE}每轮下载批数:{c.RESET} {c.BRIGHT_GREEN}{batches_per_round}{c.RESET}")
            success_total = failed_total = 0
            for category in categories:
                stop = _limits_reached(config, started_at, round_no - 1)
                if stop:
                    print(f"\n{c.YELLOW}[停止] {stop}{c.RESET}")
                    break
                label = category.get('name', category.get('key', '?'))
                print(f"\n{c.BRIGHT_CYAN}>>> {label}{c.RESET}")
                dest = _category_dir(base_dir, category, config)
                max_duration = int(config.get('max_duration', 0) or 0)
                try:
                    batches = discovery.iter_category_batches(
                        category, config, cookie_path,
                        batch_size=batch_size, max_batches=batches_per_round,
                        exclude_ids=[i for i in store.ids],
                    )
                    try:
                        for batch in batches:
                            stop = _limits_reached(config, started_at, round_no - 1)
                            if stop:
                                print(f"\n{c.YELLOW}[停止] {stop}{c.RESET}")
                                break
                            videos = batch
                            if max_duration > 0:
                                videos = [v for v in videos
                                          if not v.get('duration') or v['duration'] <= max_duration]
                            videos = [v for v in videos if not store.has(v['id'])]
                            if not videos:
                                print(f"  {c.YELLOW}[跳过] 本批没有新的视频可下载{c.RESET}")
                                continue
                            total_jobs = len(videos)
                            with ThreadPoolExecutor(max_workers=min(workers, total_jobs)) as pool:
                                futures = [
                                    pool.submit(_download_one, v, dest, i + 1, total_jobs,
                                                config, ytdlp, cookie_path, store, started_at, round_no - 1)
                                    for i, v in enumerate(videos)
                                ]
                                for fut in as_completed(futures):
                                    try:
                                        ok, _ = fut.result()
                                    except downloader.UserInterrupt:
                                        downloader.set_interrupt()
                                        for f in futures:
                                            f.cancel()
                                        raise
                                    except Exception as e:
                                        _log(f"    {c.RED}[异常] {e}{c.RESET}")
                                        ok = False
                                    if ok:
                                        success_total += 1
                                    else:
                                        failed_total += 1
                    finally:
                        try:
                            batches.close()
                        except Exception:
                            pass
                except downloader.UserInterrupt:
                    raise
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    print(f"  {c.RED}[错误] 发现阶段失败: {e}{c.RESET}")
                    continue
            _print_round_stats(config, round_no, success_total, failed_total, store, started_at)
            stop = _limits_reached(config, started_at, round_no)
            if stop:
                print(f"\n{c.YELLOW}[停止] {stop}{c.RESET}")
                break
            interval = int(config.get('check_interval', 30) or 0)
            if interval > 0:
                print(f"\n{c.DIM}等待 {interval} 秒后进入下一轮（Ctrl+C 中断）...{c.RESET}")
                try:
                    time.sleep(interval)
                except KeyboardInterrupt:
                    interrupted = True
                    break
    except (KeyboardInterrupt, downloader.UserInterrupt):
        downloader.set_interrupt()
        interrupted = True
    if interrupted:
        print(f"\n{c.YELLOW}用户中断。{c.RESET}")
    print(f"\n{c.CYAN}完成，共执行 {round_no} 轮。{c.RESET}")
