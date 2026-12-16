#!/usr/bin/env python3
import os
import sys
import time
from douyin_dac.config import Config
from douyin_dac import runner, stats, qr_login
from douyin_dac.cookies import (login_status, cookie_path, remove_cookie_file,
                                clear_login_cache, is_logged_in_file)
from douyin_dac.ui import Colors, clear_screen, print_banner, print_title, setup_console
setup_console()


def _menu_items(config):
    logged = bool(cookie_path(config) and is_logged_in_file(cookie_path(config)))
    items = [
        ('1', '开始抓取并下载', Colors.BRIGHT_GREEN),
        ('2', '选择渠道 / 分类', Colors.BRIGHT_YELLOW),
        ('3', '编辑其它配置', Colors.BRIGHT_YELLOW),
        ('4', '查看统计信息', Colors.BRIGHT_YELLOW),
    ]
    if logged:
        items.append(('5', '退出登录', Colors.BRIGHT_RED))
    else:
        items.append(('5', '二维码登录', Colors.BRIGHT_CYAN))
    items.append(('6', '退出', Colors.BRIGHT_RED))
    return items, logged


def _do_qr_login(config):
    c = Colors
    clear_screen()
    print_banner()
    print_title("二 维 码 登 录")
    qr_path = os.path.join(os.getcwd(), 'qr_code.png')
    ok = qr_login.login(config, qr_image=qr_path)
    if ok:
        print(f"\n{c.GREEN}登录成功，cookies.txt 已更新。{c.RESET}")
    else:
        print(f"\n{c.YELLOW}未完成登录。{c.RESET}")
    input(f"\n{c.DIM}按 Enter 返回主菜单...{c.RESET}")


def _do_logout(config):
    c = Colors
    clear_screen()
    print_banner()
    print_title("退 出 登 录")
    path = cookie_path(config)
    print(f"\n将删除登录 Cookie 文件：{path}")
    print(f"{c.YELLOW}退出登录后身份变为 [访客]，需要重新扫码登录才能恢复。{c.RESET}")
    while True:
        ans = input(f"\n{c.BRIGHT_YELLOW}确认退出登录？(y/n): {c.RESET}").strip().lower()
        if ans in ('y', 'yes'):
            if remove_cookie_file(config):
                print(f"{c.GREEN}[已退出登录] cookies.txt 已删除。{c.RESET}")
            else:
                print(f"{c.RED}[失败] 未能删除 cookies.txt。{c.RESET}")
            input(f"\n{c.DIM}按 Enter 返回主菜单...{c.RESET}")
            return
        if ans in ('n', 'no', ''):
            print(f"{c.DIM}已取消。{c.RESET}")
            time.sleep(0.8)
            return
        print(f"{c.RED}请输入 y 或 n{c.RESET}")


def main():
    c = Colors
    config = Config()
    while True:
        clear_screen()
        print_banner()
        status = login_status(config)
        print(f"\n{c.BRIGHT_BLUE}登录状态:{c.RESET} {c.BRIGHT_GREEN}{status}{c.RESET}")
        items, logged = _menu_items(config)
        print(f"\n{c.BRIGHT_BLUE}功能菜单:{c.RESET}")
        for key, label, color in items:
            print(f"  {c.BRIGHT_WHITE}{key}.{c.RESET} {color}{label}{c.RESET}")
        print(f"{c.CYAN}{'=' * 60}{c.RESET}")
        choice = input(f"\n{c.BRIGHT_YELLOW}请输入选项 (1-6): {c.RESET}").strip()
        if choice == '1':
            try:
                runner.run_rounds(config)
            except KeyboardInterrupt:
                print(f"\n{c.YELLOW}用户中断，返回菜单。{c.RESET}")
            except Exception as e:
                print(f"\n{c.RED}[运行出错] {e}{c.RESET}")
            input(f"\n{c.DIM}按 Enter 继续...{c.RESET}")
        elif choice == '2':
            config.select_channel()
        elif choice == '3':
            config.edit()
        elif choice == '4':
            stats.show(config)
            input(f"\n{c.DIM}按 Enter 继续...{c.RESET}")
        elif choice == '5' and logged:
            _do_logout(config)
        elif choice == '5' and not logged:
            _do_qr_login(config)
        elif choice == '6':
            print(f"\n{c.CYAN}{'=' * 60}{c.RESET}")
            print(f"{c.BOLD}抖音批量抓取下载器 —— 下次见！{c.RESET}")
            print(f"{c.CYAN}{'=' * 60}{c.RESET}")
            break
        else:
            print(f"{c.RED}无效选择{c.RESET}")
            time.sleep(1)
if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}用户中断，退出程序。{Colors.RESET}")
    except Exception as e:
        print(f"\n{Colors.RED}[程序出错] {e}{Colors.RESET}")
        import traceback
        traceback.print_exc()
        input(f"\n{Colors.DIM}按 Enter 退出...{Colors.RESET}")
