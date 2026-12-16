#!/usr/bin/env python3
import os
import re
import shutil
import sys
APP_NAME = "Douyin-AutoCrawler"
APP_NAME_CN = "抖音批量抓取下载器"
VERSION = "1.0.0"
if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE_EXT = '.exe' if sys.platform == 'win32' else ''


def is_windows():
    return sys.platform == 'win32'


def is_macos():
    return sys.platform == 'darwin'


def is_linux():
    return sys.platform.startswith('linux')


def find_tool(name, configured=None):
    if configured:
        if os.path.isfile(configured):
            return configured
        found = shutil.which(configured)
        if found:
            return found
    exe = name + EXE_EXT
    found = shutil.which(name)
    if found:
        return found
    candidates = [
        os.path.join(APP_DIR, exe),
        os.path.join(APP_DIR, name),
        os.path.join(os.getcwd(), exe),
        os.path.join(os.getcwd(), name),
    ]
    if hasattr(sys, '_MEIPASS'):
        candidates.append(os.path.join(sys._MEIPASS, exe))
        candidates.append(os.path.join(sys._MEIPASS, name))
    for path in candidates:
        if os.path.isfile(path):
            return path
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    for path in (os.path.join(exe_dir, exe), os.path.join(exe_dir, name)):
        if os.path.isfile(path):
            return path
    return None


def _first_existing(paths):
    for path in paths:
        if path and os.path.isfile(path):
            return path
    return None


def find_browser(configured=None):
    if configured:
        p = os.path.expanduser(os.path.expandvars(str(configured)))
        if os.path.isfile(p):
            low = os.path.basename(p).lower()
            if 'msedge' in low or 'edge' in low:
                return 'Edge', p
            if 'chromium' in low:
                return 'Chromium', p
            if 'chrome' in low:
                return 'Chrome', p
            return 'Browser', p
    if is_windows():
        local = os.environ.get('LOCALAPPDATA', '')
        pf = os.environ.get('PROGRAMFILES', '')
        pf86 = os.environ.get('PROGRAMFILES(X86)', '')
        groups = [
            ('Chromium', [
                os.path.join(pf, 'Chromium', 'Application', 'chrome.exe'),
                os.path.join(pf86, 'Chromium', 'Application', 'chrome.exe'),
                os.path.join(local, 'Chromium', 'Application', 'chrome.exe'),
                os.path.join(local, 'Chromium', 'Application', 'chromium.exe'),
            ]),
            ('Chrome', [
                os.path.join(pf, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                os.path.join(pf86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                os.path.join(local, 'Google', 'Chrome', 'Application', 'chrome.exe'),
            ]),
            ('Edge', [
                os.path.join(pf86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
                os.path.join(pf, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
                os.path.join(local, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
            ]),
        ]
    elif is_macos():
        groups = [
            ('Chromium', [
                '/Applications/Chromium.app/Contents/MacOS/Chromium',
                os.path.expanduser('~/Applications/Chromium.app/Contents/MacOS/Chromium'),
            ]),
            ('Chrome', [
                '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
            ]),
            ('Edge', [
                '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
                os.path.expanduser('~/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'),
            ]),
        ]
    else:
        groups = [
            ('Chromium', [
                '/usr/bin/chromium',
                '/usr/bin/chromium-browser',
                '/snap/bin/chromium',
                '/var/lib/flatpak/exports/bin/org.chromium.Chromium',
            ]),
            ('Chrome', [
                '/usr/bin/google-chrome',
                '/usr/bin/google-chrome-stable',
                '/opt/google/chrome/chrome',
                '/opt/google/chrome/google-chrome',
            ]),
            ('Edge', [
                '/usr/bin/microsoft-edge',
                '/usr/bin/microsoft-edge-stable',
                '/opt/microsoft/msedge/msedge',
            ]),
        ]
    for name, paths in groups:
        path = _first_existing(paths)
        if path:
            return name, path
    for name, commands in (
        ('Chromium', ('chromium', 'chromium-browser')),
        ('Chrome', ('chrome', 'google-chrome', 'google-chrome-stable')),
        ('Edge', ('msedge', 'microsoft-edge', 'microsoft-edge-stable')),
    ):
        for command in commands:
            found = shutil.which(command)
            if found:
                return name, found
    bases = []
    if is_windows():
        bases.append(os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))
    elif is_macos():
        bases.append(os.path.expanduser('~/Library/Caches/ms-playwright'))
    else:
        bases.append(os.path.expanduser('~/.cache/ms-playwright'))
    for base in bases:
        if not os.path.isdir(base):
            continue
        try:
            entries = sorted(os.listdir(base), reverse=True)
        except OSError:
            continue
        for entry in entries:
            low = entry.lower()
            if not low.startswith('chromium'):
                continue
            directory = os.path.join(base, entry)
            candidates = [
                os.path.join(directory, 'chrome-win64', 'chrome.exe'),
                os.path.join(directory, 'chrome-win', 'chrome.exe'),
                os.path.join(directory, 'chrome-linux64', 'chrome'),
                os.path.join(directory, 'chrome-linux', 'chrome'),
                os.path.join(directory, 'chrome-mac', 'Chromium.app', 'Contents', 'MacOS', 'Chromium'),
                os.path.join(directory, 'chrome-headless-shell-win64', 'chrome-headless-shell.exe'),
                os.path.join(directory, 'chrome-headless-shell-win', 'chrome-headless-shell.exe'),
                os.path.join(directory, 'chrome-headless-shell-linux64', 'chrome-headless-shell'),
                os.path.join(directory, 'chrome-headless-shell-linux', 'chrome-headless-shell'),
            ]
            path = _first_existing(candidates)
            if path:
                return 'Playwright Chromium', path
    return None, None


def browser_launch_options(configured=None):
    name, path = find_browser(configured)
    if path:
        return {'executable_path': path}, name, path
    return {}, None, None


def make_ua(version=None):
    major = '124'
    if version:
        m = re.match(r'(\d+)', str(version))
        if m:
            major = m.group(1)
    if is_windows():
        platform = 'Windows NT 10.0; Win64; x64'
    elif is_macos():
        platform = 'Macintosh; Intel Mac OS X 10_15_7'
    else:
        platform = 'X11; Linux x86_64'
    return (f"Mozilla/5.0 ({platform}) AppleWebKit/537.36 "
            f"(KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36")


_UA = None


def set_ua(ua):
    global _UA
    if ua:
        _UA = ua


def get_ua():
    if _UA:
        return _UA
    return make_ua()


def subprocess_env(extra=None):
    env = os.environ.copy()
    if getattr(sys, 'frozen', False):
        for key in ('LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH'):
            value = env.get(key)
            if not value:
                continue
            meipass = os.path.abspath(getattr(sys, '_MEIPASS', '') or '')
            parts = []
            for part in value.split(os.pathsep):
                if part and meipass and os.path.abspath(part) == meipass:
                    continue
                parts.append(part)
            if parts:
                env[key] = os.pathsep.join(parts)
            else:
                env.pop(key, None)
    if extra:
        env.update(extra)
    return env
