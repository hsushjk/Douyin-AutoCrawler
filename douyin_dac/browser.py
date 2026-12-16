#!/usr/bin/env python3
from . import meta
from .ui import Colors


def launch(p, config=None, headless=True, extra_args=None, extra_launch_args=None):
    config = config or {}
    executable = config.get('browser_path') or None
    opts, name, path = meta.browser_launch_options(executable)
    args = [
        '--no-sandbox',
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage',
    ]
    if extra_args:
        args += list(extra_args)
    launch_kwargs = {
        'headless': headless,
        'args': args,
        'ignore_default_args': ['--enable-automation'],
    }
    if extra_launch_args:
        launch_kwargs.update(extra_launch_args)
    browser = None
    if path:
        try:
            launch_kwargs['executable_path'] = path
            browser = p.chromium.launch(**launch_kwargs)
            print(f"{Colors.DIM}    [信息] 使用本机浏览器: {name} ({path}){Colors.RESET}")
        except Exception as e:
            print(f"{Colors.YELLOW}    [警告] 启动本机浏览器 {name} 失败（{e}），尝试 Playwright 自带浏览器{Colors.RESET}")
            launch_kwargs.pop('executable_path', None)
            browser = p.chromium.launch(**launch_kwargs)
    else:
        print(f"{Colors.YELLOW}    [警告] 未找到本机 Chromium / Chrome / Edge，尝试 Playwright 自带浏览器{Colors.RESET}")
        browser = p.chromium.launch(**launch_kwargs)
    ua = meta.make_ua(browser.version)
    meta.set_ua(ua)
    return browser, ua
