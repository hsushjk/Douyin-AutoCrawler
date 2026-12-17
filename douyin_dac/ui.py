#!/usr/bin/env python3
import os
import sys
from .meta import APP_NAME, APP_NAME_CN, VERSION


class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    BRIGHT_BLACK = '\033[90m'
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
if sys.platform == 'win32':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        for attr in dir(Colors):
            if not attr.startswith('_'):
                setattr(Colors, attr, '')


def setup_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


def clear_screen():
    if os.environ.get('TERM') == 'dumb':
        return
    sys.stdout.write('\033[2J\033[H')
    sys.stdout.flush()


def print_banner():
    c = Colors
    print(f"{c.CYAN}{'=' * 60}{c.RESET}")
    print(f"{c.BOLD}{APP_NAME} (Ver_{VERSION}){c.RESET}")
    print(f"{c.BRIGHT_CYAN}{APP_NAME_CN} (Ver_{VERSION}){c.RESET}")
    print()
    print(f"{Colors.BRIGHT_BLUE}Designed by Fuqing{Colors.RESET}")
    print(f"{Colors.DIM}Repo:https://github.com/hsushjk/Douyin-AutoCrawler{Colors.RESET}")
    print(f"{c.CYAN}{'=' * 60}{c.RESET}")
    print(f"{c.YELLOW}本软件免费提供，严禁转售或用于商业目的。{c.RESET}")
    print(f"{c.DIM}Free software, learning and research only.{c.RESET}")
    print(f"{c.CYAN}{'=' * 60}{c.RESET}")


def print_title(title):
    c = Colors
    print(f"\n{c.CYAN}{'=' * 60}{c.RESET}")
    print(f"{c.BOLD}{title}{c.RESET}")
    print(f"{c.CYAN}{'=' * 60}{c.RESET}")
