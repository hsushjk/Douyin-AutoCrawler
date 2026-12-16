#!/usr/bin/env python3
import os
import re
import subprocess
import sys
import threading
from .ui import Colors
from . import meta
_PATH_LOCK = threading.Lock()
_INFLIGHT = set()
_INTERRUPT = threading.Event()


class UserInterrupt(Exception):
    pass


def set_interrupt():
    _INTERRUPT.set()


def clear_interrupt():
    _INTERRUPT.clear()


def is_interrupted():
    return _INTERRUPT.is_set()


def _check_interrupt():
    if _INTERRUPT.is_set():
        raise UserInterrupt()


def install_interrupt_handler():
    import signal

    def _handler(signum, frame):
        _INTERRUPT.set()
        raise KeyboardInterrupt()
    try:
        signal.signal(signal.SIGINT, _handler)
    except Exception:
        pass


def _tool_path(name, configured):
    from .meta import find_tool
    return find_tool(name, configured)


def find_tools(config):
    ytdlp = _tool_path('yt-dlp', config.get('yt_dlp_path'))
    return ytdlp


def get_versions(config):
    versions = {}
    ytdlp = find_tools(config)
    for name, path, args in (
        ('yt-dlp', ytdlp, ['--version']),
    ):
        if not path:
            versions[name] = '未找到'
            continue
        try:
            out = subprocess.run([path] + args, capture_output=True, text=True, timeout=8,
                                 env=meta.subprocess_env())
            line = (out.stdout or out.stderr).splitlines()
            versions[name] = line[0].strip() if line else '未知'
        except Exception:
            versions[name] = '未知'
    return versions


def _safe_name(text, default='unknown'):
    text = re.sub(r'[\\/:*?"<>|\r\n\t]', '_', str(text or '')).strip().strip('.')
    return text[:80] or default


def _stem(video):
    title = _safe_name(video.get('title') or '', default='')
    if title:
        return title
    author = _safe_name(video.get('author') or 'unknown')
    return f"{author}_{video['id']}"


def _video_filename(video, dest_dir):
    return os.path.join(dest_dir, _stem(video) + '.mp4')


def video_path(video, dest_dir):
    return _video_filename(video, dest_dir)


def _reserve_path(video, dest_dir):
    stem = _stem(video)
    vid = video.get('id')
    with _PATH_LOCK:
        candidates = [f"{stem}.mp4", f"{stem}_{vid}.mp4"]
        index = 2
        while True:
            for name in candidates:
                path = os.path.join(dest_dir, name)
                if path in _INFLIGHT:
                    continue
                if os.path.isfile(path) and os.path.getsize(path) > 0:
                    continue
                _INFLIGHT.add(path)
                return path
            candidates = [f"{stem}_{vid}_{index}.mp4"]
            index += 1


def _release_path(path):
    with _PATH_LOCK:
        _INFLIGHT.discard(path)


def _direct_download(video, dest, config, cookie_path=None):
    import requests
    urls = video.get('play_urls') or []
    if not urls:
        return False, '无直链'
    max_mb = int(config.get('max_filesize_mb', 0) or 0)
    headers = {'User-Agent': meta.get_ua(), 'Referer': 'https://www.douyin.com/'}
    header = _cookie_header(cookie_path)
    if header:
        headers['Cookie'] = header
    last_err = ''
    for url in urls[:3]:
        tmp = dest + '.part'
        try:
            with requests.get(url, headers=headers, stream=True, timeout=30) as r:
                if r.status_code != 200:
                    last_err = f'HTTP {r.status_code}'
                    continue
                total = int(r.headers.get('content-length') or 0)
                if max_mb > 0 and total and total > max_mb * 1024 * 1024:
                    return False, f'超过大小上限 ({total / 1024 / 1024:.0f}MB)'
                got = 0
                try:
                    with open(tmp, 'wb') as f:
                        for chunk in r.iter_content(1024 * 128):
                            _check_interrupt()
                            if not chunk:
                                continue
                            f.write(chunk)
                            got += len(chunk)
                            if max_mb > 0 and got > max_mb * 1024 * 1024:
                                raise ValueError('超过大小上限')
                    if got == 0:
                        last_err = '空文件'
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        continue
                    os.replace(tmp, dest)
                    return True, f'ok ({got / 1024 / 1024:.1f}MB)'
                except ValueError:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                    return False, '超过大小上限'
        except UserInterrupt:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        except Exception as e:
            last_err = str(e)
            continue
    return False, last_err or '下载失败'


def _cookie_header(cookie_path):
    if not cookie_path or not os.path.isfile(cookie_path):
        return ''
    from .cookies import load_netscape
    items = load_netscape(cookie_path)
    return '; '.join(f"{c['name']}={c['value']}" for c in items if c.get('name'))


def _ytdlp_command(video, dest, config, ytdlp, cookie_path, url=None):
    max_mb = int(config.get('max_filesize_mb', 0) or 0)
    cmd = [
        ytdlp,
        '--no-playlist',
        '--no-warnings',
        '--no-progress',
        '--continue',
        '--retries', '3',
        '--socket-timeout', '30',
        '--referer', 'https://www.douyin.com/',
        '--user-agent', meta.get_ua(),
    ]
    if max_mb > 0:
        cmd += ['--max-filesize', f'{max_mb}M']
    header = _cookie_header(cookie_path)
    if header:
        cmd += ['--add-header', 'Cookie: ' + header]
    urls = video.get('play_urls') or []
    if url or urls:
        cmd += ['-o', dest, url or urls[0]]
    else:
        fmt = config.get('download_format', 'mp4') or 'mp4'
        cmd += ['-f', fmt, '-o', dest, '--no-overwrites', video['url']]
    return cmd


def _ytdlp_download(video, dest, config, ytdlp, cookie_path):
    if not ytdlp:
        return False, '找不到 yt-dlp'
    urls = video.get('play_urls') or []
    candidates = urls[:3] if urls else [None]
    last_msg = ''
    for url in candidates:
        cmd = _ytdlp_command(video, dest, config, ytdlp, cookie_path, url=url)
        try:
            proc = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace', timeout=600,
                env=meta.subprocess_env(),
            )
            output = (proc.stdout or '')[-3000:]
            if _INTERRUPT.is_set() or 'Interrupted by user' in output:
                _INTERRUPT.set()
                raise UserInterrupt()
            if proc.returncode == 0:
                if os.path.isfile(dest) and os.path.getsize(dest) > 0:
                    return True, 'ok (yt-dlp)'
                last_msg = 'yt-dlp 未生成文件（可能超过大小上限）'
                continue
            last_msg = '\n'.join(output.splitlines()[-4:])
        except UserInterrupt:
            raise
        except subprocess.TimeoutExpired:
            last_msg = '下载超时'
        except Exception as e:
            last_msg = str(e)
    return False, last_msg


def download(video, dest_dir, config, ytdlp=None, cookie_path=None):
    os.makedirs(dest_dir, exist_ok=True)
    dest = _reserve_path(video, dest_dir)
    try:
        ytdlp_msg = ''
        if ytdlp:
            ok, msg = _ytdlp_download(video, dest, config, ytdlp, cookie_path)
            if ok:
                video['saved_path'] = dest
                return True, msg
            ytdlp_msg = msg
        else:
            ytdlp_msg = '找不到 yt-dlp'
        _check_interrupt()
        print(f"    {Colors.YELLOW}[warning] yt-dlp 下载失败（{ytdlp_msg}），降级为 requests 直链下载...{Colors.RESET}", flush=True)
        if video.get('play_urls'):
            ok, msg = _direct_download(video, dest, config, cookie_path)
            if ok:
                video['saved_path'] = dest
                return True, msg
            return False, msg
        return False, f'yt-dlp 失败且无直链可用: {ytdlp_msg}'
    finally:
        _release_path(dest)
