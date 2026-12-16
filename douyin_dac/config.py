#!/usr/bin/env python3
import json
import os
from .ui import Colors, clear_screen, print_banner, print_title
CHANNEL_RECOMMEND = "recommend"
CHANNEL_JINGXUAN = "jingxuan"
CHANNELS = [
    {"key": CHANNEL_RECOMMEND, "name": "抖音推荐", "folder": "推荐",
     "url": "https://www.douyin.com/?recommend=1"},
    {"key": CHANNEL_JINGXUAN, "name": "抖音精选", "folder": "精选·全部",
     "url": "https://www.douyin.com/jingxuan"},
]
ALL_CATEGORY = {"key": "all", "name": "精选·全部", "folder": "精选·全部",
                "url": "https://www.douyin.com/jingxuan"}
CATEGORIES = [
    {"key": "course", "name": "精选·公开课", "folder": "公开课", "url": "https://www.douyin.com/jingxuan/course"},
    {"key": "game", "name": "精选·游戏", "folder": "游戏", "url": "https://www.douyin.com/jingxuan/game"},
    {"key": "acg", "name": "精选·二次元", "folder": "二次元", "url": "https://www.douyin.com/jingxuan/acg"},
    {"key": "music", "name": "精选·音乐", "folder": "音乐", "url": "https://www.douyin.com/jingxuan/music"},
    {"key": "film", "name": "精选·影视", "folder": "影视", "url": "https://www.douyin.com/jingxuan/film"},
    {"key": "food", "name": "精选·美食", "folder": "美食", "url": "https://www.douyin.com/jingxuan/food"},
    {"key": "knowledge", "name": "精选·知识", "folder": "知识", "url": "https://www.douyin.com/jingxuan/knowledge"},
    {"key": "theater", "name": "精选·小剧场", "folder": "小剧场", "url": "https://www.douyin.com/jingxuan/theater"},
    {"key": "vlog", "name": "精选·生活vlog", "folder": "生活vlog", "url": "https://www.douyin.com/jingxuan/vlog"},
    {"key": "sports", "name": "精选·体育", "folder": "体育", "url": "https://www.douyin.com/jingxuan/sports"},
    {"key": "travel", "name": "精选·旅行", "folder": "旅行", "url": "https://www.douyin.com/jingxuan/travel"},
    {"key": "child", "name": "精选·亲子", "folder": "亲子", "url": "https://www.douyin.com/jingxuan/child"},
    {"key": "animal", "name": "精选·动物", "folder": "动物", "url": "https://www.douyin.com/jingxuan/animal"},
    {"key": "agriculture", "name": "精选·三农", "folder": "三农", "url": "https://www.douyin.com/jingxuan/agriculture"},
    {"key": "car", "name": "精选·汽车", "folder": "汽车", "url": "https://www.douyin.com/jingxuan/car"},
    {"key": "beauty", "name": "精选·美妆穿搭", "folder": "美妆穿搭", "url": "https://www.douyin.com/jingxuan/beauty"},
]
BATCH_SIZE = 20
DEFAULT_CONFIG = {
    "download_dir": "douyin_downloads",
    "check_interval": 30,
    "batches_per_round": 3,
    "max_duration": 0,
    "channel": CHANNEL_RECOMMEND,
    "selected_categories": [],
    "quality": "highest",
    "download_danmaku": False,
    "max_workers": 4,
    "max_rounds": 0,
    "max_total_gb": 0,
    "max_hours": 0,
    "cookie_file": "cookies.txt",
    "download_format": "mp4",
    "max_filesize_mb": 0,
    "yt_dlp_path": "yt-dlp",
    "browser_path": "",
}
EDITABLE = [
    ("download_dir", "下载目录", str, False),
    ("check_interval", "每轮等待秒数 (0 为不等待)", int, False),
    ("batches_per_round", "每轮下载批数 (每批约最多20个)", lambda v: max(1, int(v)), False),
    ("quality", "清晰度 (highest/1080/720/540)", lambda v: str(v).strip().lower() or "highest", False),
    ("download_danmaku", "下载弹幕", None, True),
    ("max_workers", "下载并发线程数", lambda v: max(1, int(v)), False),
    ("max_rounds", "下载回合数 (0 为无限)", lambda v: max(0, int(v)), False),
    ("max_total_gb", '下载总量上限 "GB" (0 不限制)', lambda v: max(0.0, float(v or 0)), False),
    ("max_hours", '单次运行上限 "小时" (0 不限制)', lambda v: max(0.0, float(v or 0)), False),
    ("max_duration", "最大视频时长秒数 (0 不限制)", int, False),
    ("max_filesize_mb", "单个视频大小上限 MB (0 不限制)", int, False),
    ("browser_path", "浏览器路径 (留空自动查找 Chromium/Chrome/Edge)", str, False),
]


def _ask_value(label, current, caster):
    c = Colors
    raw = input(f"{c.BRIGHT_YELLOW}{label} [当前: {current}]，直接回车保持: {c.RESET}").strip()
    if raw == '':
        return current
    return caster(raw)


class Config:

    def __init__(self, config_path=None):
        self.config_path = config_path or os.path.join(os.getcwd(), 'config.json')
        self.data = {}
        self.load()

    def load(self):
        if os.path.isfile(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                self.data = {**DEFAULT_CONFIG, **loaded}
                changed = False
                for k in ('search_keywords', 'manual_ids_file', 'enable_category_folders',
                          'download_engine', 'headless', 'scroll_times',
                          'max_videos_per_category', 'ffmpeg_path'):
                    if k in self.data:
                        self.data.pop(k, None)
                        changed = True
                if changed:
                    self.save()
                return
            except Exception as e:
                print(f"{Colors.RED}[警告] 读取配置失败，使用默认值: {e}{Colors.RESET}")
        self.data = dict(DEFAULT_CONFIG)
        self.save()

    def save(self):
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
                f.write('\n')
        except Exception as e:
            print(f"{Colors.RED}[错误] 保存配置失败: {e}{Colors.RESET}")

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def channel(self):
        ch = self.data.get('channel')
        if ch not in (CHANNEL_RECOMMEND, CHANNEL_JINGXUAN):
            ch = CHANNEL_RECOMMEND
        return ch

    def selected(self):
        if self.channel() == CHANNEL_RECOMMEND:
            rec = next(c for c in CHANNELS if c['key'] == CHANNEL_RECOMMEND)
            return [rec]
        keys = self.data.get('selected_categories') or []
        cats = [c for c in CATEGORIES if c['key'] in keys]
        return cats if cats else [ALL_CATEGORY]

    def get_selected_list(self):
        return self.selected()

    def describe_selection(self):
        if self.channel() == CHANNEL_RECOMMEND:
            return "抖音推荐"
        cats = self.selected()
        if len(cats) == 1 and cats[0]['key'] == 'all':
            return "抖音精选"
        return "抖音精选 -> " + ", ".join(c['name'].replace('精选·', '') for c in cats)

    def select_channel(self):
        c = Colors
        while True:
            clear_screen()
            print_banner()
            print_title("选 择 渠 道 / 分 类")
            print(f"\n{c.BRIGHT_BLUE}当前渠道:{c.RESET} {c.BRIGHT_GREEN}{self.describe_selection()}{c.RESET}")
            print(f"\n{c.BRIGHT_BLUE}渠道:{c.RESET}")
            for i, ch in enumerate(CHANNELS, 1):
                mark = f"{c.BRIGHT_GREEN}✓{c.RESET}" if ch['key'] == self.channel() else " "
                print(f"  {c.BRIGHT_WHITE}{i}.{c.RESET} {c.BRIGHT_BLUE}{ch['name']}{c.RESET} {mark}")
            print(f"  {c.BRIGHT_WHITE}0.{c.RESET} {c.BRIGHT_YELLOW}返回主菜单{c.RESET}")
            print(f"{c.CYAN}{'-' * 60}{c.RESET}")
            raw = input(f"\n{c.BRIGHT_YELLOW}请选择渠道 (0-{len(CHANNELS)}): {c.RESET}").strip()
            if raw == '0' or raw == '':
                return
            try:
                idx = int(raw) - 1
                if not (0 <= idx < len(CHANNELS)):
                    raise ValueError
            except ValueError:
                print(f"{c.RED}无效选择{c.RESET}")
                import time
                time.sleep(1)
                continue
            key = CHANNELS[idx]['key']
            self.set('channel', key)
            if key == CHANNEL_JINGXUAN:
                self.select_categories()
            return

    def select_categories(self):
        c = Colors
        if self.channel() != CHANNEL_JINGXUAN:
            print(f"{c.YELLOW}[提示] 当前是推荐渠道，没有分类。{c.RESET}")
            return
        while True:
            clear_screen()
            print_banner()
            print_title("选 择 精 选 分 类")
            selected = set(self.data.get('selected_categories') or [])
            print(f"\n{c.BRIGHT_BLUE}当前选择:{c.RESET} {c.BRIGHT_GREEN}{self.describe_selection()}{c.RESET}")
            print(f"{c.DIM}都不选=取消分类功能，且下载的视频类型随机{c.RESET}\n")
            half = (len(CATEGORIES) + 1) // 2
            for i, cat in enumerate(CATEGORIES):
                idx = i + 1
                mark = f"{c.BRIGHT_GREEN}✓{c.RESET}" if cat['key'] in selected else " "
                line = f"  {c.BRIGHT_WHITE}{idx:2d}.{c.RESET} {c.BRIGHT_BLUE}{cat['name']:12s}{c.RESET} {mark}"
                if i + half < len(CATEGORIES):
                    cat2 = CATEGORIES[i + half]
                    idx2 = i + half + 1
                    mark2 = f"{c.BRIGHT_GREEN}✓{c.RESET}" if cat2['key'] in selected else " "
                    line += f"    {c.BRIGHT_WHITE}{idx2:2d}.{c.RESET} {c.BRIGHT_BLUE}{cat2['name']:12s}{c.RESET} {mark2}"
                print(line)
            print(f"\n{c.CYAN}{'-' * 60}{c.RESET}")
            print(f"  {c.BRIGHT_WHITE}0.{c.RESET} {c.BRIGHT_GREEN}保存并返回{c.RESET}")
            print(f"{c.CYAN}{'-' * 60}{c.RESET}")
            raw = input(f"\n{c.BRIGHT_YELLOW}输入分区编号 (空格分隔，0 保存): {c.RESET}").strip()
            if raw in ('0', ''):
                self.set('selected_categories', [
                    cat['key'] for cat in CATEGORIES if cat['key'] in selected
                ])
                print(f"{c.GREEN}[已保存] {self.describe_selection()}{c.RESET}")
                import time
                time.sleep(1)
                return
            nums = []
            ok = True
            for token in raw.split():
                try:
                    n = int(token)
                    if 1 <= n <= len(CATEGORIES):
                        nums.append(n - 1)
                    else:
                        ok = False
                except ValueError:
                    ok = False
            if not ok or not nums:
                print(f"{c.RED}输入无效{c.RESET}")
                import time
                time.sleep(1)
                continue
            for idx in nums:
                key = CATEGORIES[idx]['key']
                if key in selected:
                    selected.remove(key)
                else:
                    selected.add(key)
            self.set('selected_categories', [c2['key'] for c2 in CATEGORIES if c2['key'] in selected])

    def edit(self):
        c = Colors
        while True:
            clear_screen()
            print_banner()
            print_title("编 辑 其 它 配 置")
            for i, (key, label, caster, is_bool) in enumerate(EDITABLE, 1):
                val = self.data.get(key)
                if is_bool:
                    shown = f"{c.BRIGHT_GREEN}启用{c.RESET}" if val else f"{c.BRIGHT_RED}禁用{c.RESET}"
                else:
                    shown = f"{c.BRIGHT_GREEN}{val}{c.RESET}"
                print(f"  {c.BRIGHT_WHITE}{i:2d}.{c.RESET} {c.BRIGHT_BLUE}{label}:{c.RESET} {shown}")
            print(f"{c.CYAN}{'-' * 60}{c.RESET}")
            print(f"  {c.BRIGHT_WHITE}0.{c.RESET} {c.BRIGHT_YELLOW}返回主菜单{c.RESET}")
            print(f"{c.CYAN}{'-' * 60}{c.RESET}")
            choice = input(f"\n{c.BRIGHT_YELLOW}请选择 (0-{len(EDITABLE)}): {c.RESET}").strip()
            if choice in ('0', ''):
                break
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(EDITABLE):
                    key, label, caster, is_bool = EDITABLE[idx]
                    if is_bool:
                        self.set(key, not bool(self.data.get(key)))
                        newval = self.data.get(key)
                        print(f"{c.GREEN}已{'启用' if newval else '禁用'} {label}{c.RESET}")
                    else:
                        value = _ask_value(label, self.data.get(key), caster)
                        self.set(key, value)
                        print(f"{c.GREEN}已更新 {label}: {self.data.get(key)}{c.RESET}")
                    import time
                    time.sleep(0.6)
                else:
                    print(f"{c.RED}无效选择{c.RESET}")
                    import time
                    time.sleep(1)
            except (ValueError, TypeError) as e:
                print(f"{c.RED}[输入无效] {e}{c.RESET}")
                import time
                time.sleep(1)
