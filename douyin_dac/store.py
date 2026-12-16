#!/usr/bin/env python3
import json
import os
import threading


class DownloadStore:

    def __init__(self, path=None):
        self.path = path or os.path.join(os.getcwd(), 'downloaded.json')
        self.lock = threading.Lock()
        self.ids = set()
        self._load()

    @property

    def count(self):
        return len(self.ids)

    def _load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                self.ids = set(str(x) for x in (data.get('ids') or []))
            elif isinstance(data, list):
                self.ids = set(str(x) for x in data)
        except Exception as e:
            from .ui import Colors
            print(f"{Colors.RED}[警告] 读取下载记录失败: {e}{Colors.RESET}")

    def has(self, aweme_id):
        return str(aweme_id) in self.ids

    def add(self, aweme_id):
        with self.lock:
            key = str(aweme_id)
            if key in self.ids:
                return False
            self.ids.add(key)
            self._flush()
            return True

    def _flush(self):
        try:
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump({'ids': sorted(self.ids)}, f, ensure_ascii=False, indent=2)
                f.write('\n')
        except Exception as e:
            from .ui import Colors
            print(f"{Colors.RED}[错误] 保存下载记录失败: {e}{Colors.RESET}")
