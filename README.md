# Douyin-AutoCrawler / 抖音爬取姬

![icon](assets/icon.png)

跨平台**抖音**视频批量随机抓取、批量下载与弹幕转换工具，支持 Windows / Linux

> **使用场景**：供不便实时上网的人群（例如船员）使用

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial-orange)

<img width="681" height="559" alt="image" src="https://github.com/user-attachments/assets/23c3de93-1b1c-483e-949d-fef8775402ad" />

## 功能/特性

- **抓取渠道**：**抖音推荐**（即个性化推荐）与 **抖音精选**。可按渠道/分类自动归档分类
- **清晰度**：可指定 `highest` / `1080` / `720` / `540`
- **弹幕**：可抓取并转换为与视频同名的 `.ass` 弹幕
- **时长过滤**：如题
- **去重**：记录已下载视频 ID，避免重复下载
- **登录**：支持免登录，也可以登录以获得个性化推荐。
- **下载控制**：可设置 `下载回合数`/`单次运行小时上限`/`下载视频上限`，三者任达其一即停。可设置每轮下载批数。
- **多线程**：支持多线程下载

## 环境要求

- Python 3.10+
- [yt-dlp](https://github.com/yt-dlp)
- Python 依赖：`requests`、`playwright`
- 本机已安装 Chrome / Chromium / Edge 任意一个（优先 Chromium，其次 Chrome，最后 Edge；也可在 `browser_path` 指定路径）

推荐把 `yt-dlp` 放到程序同目录，或加入系统 `PATH`。

## 快速开始

```bash
git clone https://github.com/hsushjk/Douyin-AutoCrawler
cd Douyin-AutoCrawler

# 1. 安装 Python 依赖
pip install -r requirements.txt

# 2. 准备 yt-dlp（可选但推荐）
#    a) pip install yt-dlp
#    b) 或把 yt-dlp 放到本目录(推荐)

# 3. 准备 Cookie（可选）
#    运行 python dac.py，在菜单里选择「二维码登录」导出 cookies.txt
#    或使用你信任的 Cookie 导出工具导出 Netscape 格式 cookies.txt 放到本目录

# 4. 运行
python dac.py
```

### 二维码登录

- 选择 **二维码登录**时，会自动提取二维码保存到当前目录的 `qr_code.png`，打开图片用抖音 App 扫码即可；登录成功后自动导出 `cookies.txt`
- 而不是在控制台直接打印：有的控制台打印的二维码并不完美，故不用控制台直接打印

### 渠道说明

只有两个渠道：

- **抖音推荐**：抖音首页个性化推荐（`https://www.douyin.com/?recommend=1`）
- **抖音精选**：抖音新出的精选页（`https://www.douyin.com/jingxuan`）。下设分区`公开课/游戏/二次元/音乐/影视/美食/知识/小剧场/生活vlog/体育/旅行/亲子/动物/三农/汽车/美妆穿搭`

## 配置文件

首次运行会生成 `config.json`：

| 配置项 | 说明 |
|---|---|
| `download_dir` | 下载根目录 |
| `check_interval` | 每轮抓取后的等待秒数，`0` 不等待 |
| `batches_per_round` | 每轮下载批数，每批约最多 20 个；默认 `3` |
| `max_duration` | 最大视频时长秒数，`0` 不限制 |
| `channel` | 渠道：`recommend`（抖音推荐）或 `jingxuan`（抖音精选） |
| `selected_categories` | 精选模式下选中的分区 key 列表；为空表示下载视频类型随机 |
| `quality` | 清晰度：`highest`（最高可用）/ `1080` / `720` / `540`；找不到恰好档位时选不超过该档的最高档 |
| `download_danmaku` | 是否同时下载弹幕并转为 `.ass`（`true`/`false`） |
| `max_workers` | 同时下载的视频数量（并发线程数），默认 `4` |
| `max_rounds` | 下载回合数上限，`0` 不限制（无限循环） |
| `max_total_gb` | 下载目录中视频总量上限（GB），达到后停止；`0` 不限制 |
| `max_hours` | 单次运行时长上限（小时），达到后停止；`0` 不限制 |
| `cookie_file` | Cookie 文件路径 |
| `download_format` | 兼容用途的 yt-dlp 格式选择，默认 `mp4`；正常直链下载路径基本不会用到 |
| `max_filesize_mb` | 单视频大小上限 MB，`0` 不限制 |
| `yt_dlp_path` | yt-dlp 路径，默认值自动查找 |
| `browser_path` | 浏览器可执行文件路径，留空自动查找 Chromium / Chrome / Edge |

## 视频列表抓取流程

抖音没有公开 API 且网页数据由 JS 渲染并带签名校验。

本项目用 **Playwright旁路拦截**：
- **抖音推荐**：先打开精选页，去掉可能挡住点击的「保存登录信息」弹窗，再点左侧「推荐」链接触发 SPA 跳转，只采信 `/aweme/v1/web/tab/feed/` 的响应；点播放器「下一个」加载更多（直接打开 `/?recommend=1` 会被重定向回精选页，拿到的是精选内容）。
- **抖音精选**：直接打开对应精选页/分区页，采信 `/aweme/v2/web/module/feed/`（公开课等分区为 `/douyin/select/tab/course/catagory/video/`，字段是 `video_items`）；滚轮/滚动加载更多。

## 声明

1. 本工具仅供个人学习、研究与技术交流使用。
2. 请遵守抖音用户协议及相关法律法规。
3. 尊重创作者版权，下载内容请勿传播或用于侵权用途。
4. 请勿用于恶意爬取、攻击、商业倒卖或插入恶意代码后二次分发。
5. Cookie 仅用于本地请求与下载，请妥善保管，不要公开。
6. 作者不对使用本工具产生的任何后果负责。

## 致谢

- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [Playwright](https://playwright.dev/)

## 许可

本项目采用 [PolyForm Noncommercial License 1.0.0](LICENSE)，禁止商业使用
