#!/usr/bin/env python3
import json
import random
from .ui import Colors
FEED_API_HINTS = (
    '/aweme/',
    'module/feed',
    'general/search',
    'search/item',
    'aweme/post',
    'aweme/feed',
    'channel/',
    'recommend/',
)
EXCLUDE_API_HINTS = (
    'aweme/favorite',
    'aweme/post',
    '/user/',
)


def _iter_awemes(obj):
    found = []

    def walk(node, depth=0):
        if depth > 12:
            return
        if isinstance(node, dict):
            for key, val in node.items():
                if key in ('aweme_list', 'aweme_list2', 'videos', 'video_list', 'video_items') and isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict):
                            found.append(item)
                walk(val, depth + 1)
        elif isinstance(node, list):
            for item in node:
                walk(item, depth + 1)
    walk(obj)
    return found


def _extract_play_urls(video):
    urls = []
    for key in ('play_addr', 'play_addr_h264', 'download_addr'):
        node = video.get(key) or {}
        if isinstance(node, dict):
            for u in (node.get('url_list') or []):
                if u and u not in urls:
                    urls.append(u)
            if urls:
                break
    return urls[:3]


def _quality_tier(entry):
    pa = entry.get('play_addr') or {}
    try:
        w = int(pa.get('width') or entry.get('width') or 0)
        h = int(pa.get('height') or entry.get('height') or 0)
    except (TypeError, ValueError):
        w = h = 0
    short = min(w, h)
    if short <= 0:
        import re as _re
        m = _re.search(r'(2160|1440|1080|720|540)', str(entry.get('gear_name') or ''))
        return int(m.group(1)) if m else 0
    for tier in (2160, 1440, 1080, 720, 540):
        if short >= tier * 0.9:
            return tier
    return 540


def _extract_variants(video):
    variants = {}
    for entry in (video.get('bit_rate') or []):
        if not isinstance(entry, dict):
            continue
        pa = entry.get('play_addr') or {}
        if not isinstance(pa, dict):
            continue
        urls = [u for u in (pa.get('url_list') or []) if u]
        if not urls:
            continue
        is_h265 = bool(entry.get('is_h265')) and entry.get('is_h265') != 0
        if is_h265:
            continue
        fmt = (entry.get('format') or '').lower()
        tier = _quality_tier(entry)
        if tier <= 0:
            continue
        score = 1000 if fmt == 'mp4' else 0
        try:
            score += int(entry.get('bit_rate') or 0)
        except (TypeError, ValueError):
            pass
        try:
            w = int(pa.get('width') or 0)
            h = int(pa.get('height') or 0)
        except (TypeError, ValueError):
            w = h = 0
        prev = variants.get(tier)
        if not prev or score > prev[0]:
            variants[tier] = (score, urls[:3], w, h)
    return {tier: (v[1], v[2], v[3]) for tier, v in variants.items()}


def _pick_variant(variants, quality):
    if not variants:
        return [], 0, 0, 0
    want = 0
    if isinstance(quality, str) and quality.strip().lower() in ('highest', 'best', 'max', ''):
        want = 0
    else:
        try:
            want = int(quality)
        except (TypeError, ValueError):
            want = 0
    if want <= 0:
        tier = max(variants)
    else:
        candidates = [t for t in variants if t <= want]
        tier = max(candidates) if candidates else min(variants)
    urls, w, h = variants[tier]
    return urls, w, h, tier


def _parse_aweme(item, quality=0):
    aweme_id = item.get('aweme_id') or item.get('awemeId') or item.get('id')
    if not aweme_id:
        return None
    aweme_id = str(aweme_id)
    if not aweme_id.isdigit() or len(aweme_id) < 8:
        return None
    if item.get('is_ads') or item.get('ad_info') or item.get('raw_ad_data'):
        return None
    video = item.get('video') if isinstance(item.get('video'), dict) else {}
    variants = _extract_variants(video)
    play_urls, picked_w, picked_h, picked_tier = _pick_variant(variants, quality)
    if not play_urls:
        play_urls = _extract_play_urls(video)
    if not play_urls:
        return None
    desc = item.get('desc') or item.get('description') or ''
    duration = item.get('duration') or 0
    if not duration:
        duration = video.get('duration') or 0
    try:
        duration = int(duration)
    except (TypeError, ValueError):
        duration = 0
    if duration > 1000:
        duration = duration // 1000
    author = ''
    a = item.get('author') or {}
    if isinstance(a, dict):
        author = str(a.get('nickname') or '')
    size = 0
    pa = video.get('play_addr') or {}
    if isinstance(pa, dict):
        try:
            size = int(pa.get('data_size') or 0)
        except (TypeError, ValueError):
            size = 0
    return {
        'id': aweme_id,
        'title': str(desc).replace('\n', ' ').strip()[:80],
        'duration': duration,
        'author': author.strip(),
        'url': f'https://www.douyin.com/video/{aweme_id}',
        'play_urls': play_urls,
        'size': size,
        'width': picked_w,
        'height': picked_h,
        'quality_tier': picked_tier,
        'available_heights': sorted(variants.keys(), reverse=True),
    }


def parse_response_json(url, text, quality=0):
    try:
        data = json.loads(text)
    except Exception:
        return []
    results = []
    seen = set()
    for item in _iter_awemes(data):
        parsed = _parse_aweme(item, quality)
        if parsed and parsed['id'] not in seen:
            seen.add(parsed['id'])
            results.append(parsed)
    if results:
        print(f"    {Colors.BRIGHT_CYAN}[发现]{Colors.RESET} {url.split('?')[0][-60:]} -> {Colors.BRIGHT_GREEN}{len(results)}{Colors.RESET} 个视频")
    return results


def _load_cookies_into_context(context, cookie_path):
    if not cookie_path:
        return 0
    from .cookies import load_netscape
    items = load_netscape(cookie_path)
    count = 0
    for c in items:
        try:
            cookie = {
                'name': c['name'],
                'value': c['value'],
                'domain': c['domain'],
                'path': c.get('path') or '/',
                'secure': bool(c.get('secure')),
            }
            expires = c.get('expires') or 0
            if expires > 0:
                cookie['expires'] = expires
            context.add_cookies([cookie])
            count += 1
        except Exception:
            continue
    return count


def _page_blocked(page):
    try:
        low = (page.url or '').lower()
        if '/verify' in low or 'captcha' in low:
            return True
        for sel in ('#captcha_container', '#captcha-verify-image',
                    '[class*="captcha_verify"]', '[class*="captcha-container"]'):
            try:
                loc = page.locator(sel)
                if loc.count() > 0 and loc.first.is_visible():
                    return True
            except Exception:
                pass
        try:
            vis = page.evaluate("""() => {
                const els = document.querySelectorAll('[id*="captcha"]');
                for (const el of els) {
                    if (el.id === 'nocaptcha-container') continue;
                    const r = el.getBoundingClientRect();
                    const st = getComputedStyle(el);
                    if (r.width > 0 && r.height > 0 && st.display !== 'none' && st.visibility !== 'hidden') return true;
                }
                return false;
            }""")
            if vis:
                return True
        except Exception:
            pass
        try:
            text = page.inner_text('body')[:1200]
        except Exception:
            text = ''
        return any(t in text for t in ('安全验证', '请完成验证', '完成验证', '拖动滑块', '滑块验证', '人机验证'))
    except Exception:
        return False


def _open_page(p, headless, cookie_path, on_response, config=None):
    from .browser import launch
    browser, ua = launch(p, config=config, headless=headless)
    context = browser.new_context(
        user_agent=ua,
        viewport={'width': 1280, 'height': 800},
        locale='zh-CN',
    )
    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        window.chrome = {runtime: {}};
        Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh']});
    """)
    n = _load_cookies_into_context(context, cookie_path)
    if n:
        print(f"    {Colors.DIM}[信息] 已注入 {n} 条 Cookie{Colors.RESET}")
    context.on('response', on_response)
    page = context.new_page()
    return browser, context, page


def _goto_category(page, url, is_recommend, phase):
    if is_recommend:
        phase['ready'] = False
        page.goto('https://www.douyin.com/jingxuan', wait_until='domcontentloaded', timeout=30000)
        page.wait_for_timeout(4000)
        page.evaluate("""() => {
            const d = document.getElementById('trust-logout-dialog');
            if (d) d.remove();
            const a = document.querySelector('a[href*="recommend=1"]');
            if (a) a.click();
        }""")
        phase['ready'] = True
        page.wait_for_timeout(7000)
    else:
        page.goto(url, wait_until='domcontentloaded', timeout=30000)
        page.wait_for_timeout(3000)


def iter_category_batches(category, config, cookie_path=None, batch_size=20,
                          max_batches=3, exclude_ids=None):
    from playwright.sync_api import sync_playwright
    url = category.get('url') or 'https://www.douyin.com/jingxuan'
    is_recommend = category.get('key') == 'recommend'
    quality = config.get('quality', 0) or 0
    excluded = set(str(x) for x in (exclude_ids or ()))
    collected = []
    seen = set()
    phase = {'ready': not is_recommend}

    def on_response(response):
        if not phase['ready']:
            return
        try:
            resp_url = response.url
            if is_recommend and 'tab/feed' not in resp_url:
                return
            if not any(h in resp_url for h in FEED_API_HINTS):
                return
            if any(h in resp_url for h in EXCLUDE_API_HINTS):
                return
            if response.status != 200:
                return
            text = response.text()
            if 'aweme' not in text:
                return
            for v in parse_response_json(resp_url, text, quality):
                if v['id'] in seen:
                    continue
                seen.add(v['id'])
                if str(v['id']) in excluded:
                    continue
                collected.append(v)
        except Exception:
            pass
    p = sync_playwright().start()
    browser = context = page = None
    try:
        browser, context, page = _open_page(p, True, cookie_path, on_response, config=config)
        try:
            _goto_category(page, url, is_recommend, phase)
        except Exception as e:
            print(f"    {Colors.YELLOW}[警告] 浏览 {url} 时出错: {e}{Colors.RESET}")
        if _page_blocked(page):
            print(f"    {Colors.YELLOW}[风控] 检测到验证/风控，跳过本次抓取。{Colors.RESET}")
            return
        batches_done = 0
        batch_no = 0
        while batches_done < max_batches:
            idle = 0
            while len(collected) < batch_size and idle < 12:
                before = len(collected)
                try:
                    if is_recommend:
                        page.evaluate("""() => {
                            const b = document.querySelector('[data-e2e="video-switch-next-arrow"]');
                            if (b) b.click();
                        }""")
                        page.wait_for_timeout(random.randint(700, 1100))
                    else:
                        page.mouse.wheel(0, random.randint(1800, 2600))
                        page.wait_for_timeout(random.randint(1100, 1700))
                except Exception:
                    idle += 1
                    continue
                if _page_blocked(page):
                    print(f"    {Colors.YELLOW}[风控] 检测到验证/风控，跳过本次抓取。{Colors.RESET}")
                    return
                if len(collected) > before:
                    idle = 0
                else:
                    idle += 1
            if not collected:
                break
            batch = collected[:batch_size]
            del collected[:batch_size]
            batch_no += 1
            batches_done += 1
            print(f"    {Colors.BRIGHT_CYAN}[批次 {batch_no}]{Colors.RESET} 发现 {Colors.BRIGHT_GREEN}{len(batch)}{Colors.RESET} 个视频")
            yield batch
    finally:
        try:
            if browser is not None:
                browser.close()
        except Exception:
            pass
        try:
            p.stop()
        except Exception:
            pass
