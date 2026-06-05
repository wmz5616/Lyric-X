# -*- coding: utf-8 -*-
import syncedlyrics
import requests
import urllib.parse
import re
import html
import ast
import time
import json
import base64

# ============================================================
#  文本归一化 & 智能匹配
# ============================================================

def normalize_text(text):
    """统一文本预处理：去转义、去括号标注、归一化空格和字符"""
    if not text:
        return ""
    # 1. HTML 转义还原
    text = html.unescape(text)
    # 2. 替换 &nbsp; 等残留
    text = text.replace('&nbsp;', ' ').replace('\u00a0', ' ')
    # 3. 全角转半角
    result = []
    for ch in text:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            result.append(chr(code - 0xFEE0))
        elif code == 0x3000:
            result.append(' ')
        else:
            result.append(ch)
    text = ''.join(result)
    # 4. 去除括号内容 (中英文括号)，如 "晴天(Live)" → "晴天"
    text = re.sub(r'[\(（\[【][^)）\]】]*[\)）\]】]', '', text)
    # 5. 去除多余空白，trim
    text = re.sub(r'\s+', ' ', text).strip()
    # 6. 统一大写
    text = text.upper()
    return text


def _has_version_tag(raw_text):
    """检测文本中是否包含版本标记（伴奏/Live/翻唱等），用于排除非原版"""
    if not raw_text:
        return False
    tags = r'伴奏|KTV|Live|翻唱|Cover|Remix|DJ|片段|纯音乐|钢琴版|吉他|弹唱|现场|演唱会|串烧'
    return bool(re.search(tags, raw_text, re.IGNORECASE))


def is_match(target_artist, target_song, api_artist, api_song):
    """智能匹配：归一化后比较，支持包含关系和多歌手"""
    # ---- 前置过滤：排除非原版（伴奏/KTV/翻唱等） ----
    # 只有当目标歌名本身不含这些标记时才过滤
    if not _has_version_tag(target_song) and _has_version_tag(api_song):
        return False

    t_artist = normalize_text(target_artist)
    t_song = normalize_text(target_song)
    a_artist = normalize_text(api_artist)
    a_song = normalize_text(api_song)

    # ---- 歌名匹配 ----
    if t_song != a_song:
        return False

    # ---- 歌手匹配（多种容错） ----
    if not t_artist or not a_artist:
        # 如果任一为空，歌名对了就算过
        return True

    # 完全相等
    if t_artist == a_artist:
        return True

    # 包含关系：API 返回 "IVE(아이브)" 包含 "IVE"
    if t_artist in a_artist or a_artist in t_artist:
        return True

    # 多歌手分割匹配 (歌手名用 /、&、,、; 等分隔)
    api_artists = set(re.split(r'[/&,;、\s]+', a_artist))
    target_artists = set(re.split(r'[/&,;、\s]+', t_artist))
    # 任一交集就算匹配（如 "周杰伦" ∈ {"周杰伦", "费玉清"}）
    if target_artists & api_artists:
        return True

    return False


# ============================================================
#  酷我音乐 —— 旧搜索 API + ast 解析 + 双歌词接口
# ============================================================

def _kuwo_search(keyword, artist, title):
    """酷我搜索：使用 ast.literal_eval 解析旧 API 返回的非标准 JSON"""
    search_url = (
        f"http://search.kuwo.cn/r.s?"
        f"all={urllib.parse.quote(keyword)}"
        f"&ft=music&itemset=web_2013&client=kt"
        f"&pn=0&rn=30&rformat=json&encoding=utf8"
    )
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    }

    try:
        res = requests.get(search_url, headers=headers, timeout=10)
        text = res.text

        if not text or len(text) < 20:
            return None, "搜索返回数据为空"

        # 优先使用 ast.literal_eval 解析完整结构
        try:
            data = ast.literal_eval(text.replace('\r\n', ''))
            abslist = data.get('abslist', [])
            if not abslist:
                return None, "搜索结果列表为空"

            for item in abslist:
                rid = item.get('MUSICRID', '').replace('MUSIC_', '')
                api_song = urllib.parse.unquote(item.get('SONGNAME', '')).replace('&nbsp;', ' ')
                api_artist = urllib.parse.unquote(item.get('ARTIST', '')).replace('&nbsp;', ' ')
                # 处理 \\u0026 转义（酷我的 & 转义）
                api_artist = api_artist.replace('\\u0026', '&')

                if rid and is_match(artist, title, api_artist, api_song):
                    return rid, None

            # 没精确匹配，返回调试信息
            first = abslist[0]
            fn = urllib.parse.unquote(first.get('SONGNAME', '')).replace('&nbsp;', ' ')
            fa = urllib.parse.unquote(first.get('ARTIST', '')).replace('&nbsp;', ' ')
            return None, f"有{len(abslist)}条结果但无匹配 (首条: {fa} - {fn})"

        except (ValueError, SyntaxError):
            # ast 解析失败，回退到正则
            pass

        # Fallback: 正则提取
        blocks = re.findall(r'\{[^{}]{50,}\}', text)
        if not blocks:
            return None, "无法解析搜索结果"

        for block in blocks:
            id_match = re.search(r"MUSICRID'?\s*:\s*'?MUSIC_(\d+)", block)
            name_match = re.search(r"SONGNAME'?\s*:\s*'([^']+)'", block)
            artist_match = re.search(r"ARTIST'?\s*:\s*'([^']+)'", block)

            if id_match and name_match:
                api_song = urllib.parse.unquote(name_match.group(1)).replace('&nbsp;', ' ')
                api_artist = ''
                if artist_match:
                    api_artist = urllib.parse.unquote(artist_match.group(1)).replace('&nbsp;', ' ')

                if is_match(artist, title, api_artist, api_song):
                    return id_match.group(1), None

        return None, "正则解析有结果但无匹配"

    except requests.exceptions.Timeout:
        return None, "搜索请求超时"
    except Exception as e:
        return None, f"搜索异常: {e}"


def _kuwo_fetch_lyric(music_id):
    """双歌词接口获取，带重试"""
    session = requests.Session()

    lyric_endpoints = [
        # (URL, headers, 解析方式)
        (
            f"http://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId={music_id}",
            {
                'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15',
                'Referer': 'http://m.kuwo.cn/',
            },
            'mobile'
        ),
        (
            f"https://kuwo.cn/openapi/v1/www/lyric/getlyric?musicId={music_id}",
            {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://kuwo.cn/',
            },
            'openapi'
        ),
    ]

    last_error = ""
    for url, hdrs, parse_mode in lyric_endpoints:
        for attempt in range(2):  # 每个接口最多重试 1 次
            try:
                res = session.get(url, headers=hdrs, timeout=10)
                if res.status_code != 200:
                    last_error = f"歌词接口 HTTP {res.status_code}"
                    continue

                data = res.json()

                if parse_mode == 'mobile':
                    if data.get('status') == 200 and 'lrclist' in data.get('data', {}):
                        lrclist = data['data']['lrclist']
                        if not lrclist:
                            last_error = "歌曲存在，但平台未提供滚动时间轴歌词"
                            break  # 确认无歌词，换下一个接口
                        return _format_lrclist(lrclist), None
                    else:
                        last_error = "移动端歌词接口返回异常"

                elif parse_mode == 'openapi':
                    if data.get('code') == 200:
                        lrc_data = data.get('data', {})
                        if isinstance(lrc_data, dict) and 'lrclist' in lrc_data:
                            lrclist = lrc_data['lrclist']
                            if lrclist:
                                return _format_lrclist(lrclist), None
                        # 某些版本直接返回文本
                        lrc_text = lrc_data if isinstance(lrc_data, str) else ''
                        if lrc_text and '[' in lrc_text:
                            return lrc_text, None
                    last_error = "OpenAPI歌词接口无有效数据"

            except requests.exceptions.Timeout:
                last_error = "歌词接口请求超时"
            except Exception as e:
                last_error = f"歌词接口异常: {e}"

            if attempt == 0:
                time.sleep(0.3)

    return None, last_error or "所有歌词接口均未返回有效数据"


def _format_lrclist(lrclist):
    """将 lrclist [{time, lineLyric}] 格式化为 LRC 文本"""
    lrc_text = ""
    for line in lrclist:
        time_sec = float(line['time'])
        m = int(time_sec // 60)
        s = int(time_sec % 60)
        ms = int(round((time_sec - int(time_sec)) * 100))
        lrc_text += f"[{m:02d}:{s:02d}.{ms:02d}]{line['lineLyric']}\n"
    return lrc_text


def get_lrc_kuwo(artist, title):
    """从酷我获取歌词"""
    keyword = f"{artist} {title}".strip()

    music_id, err = _kuwo_search(keyword, artist, title)
    if not music_id:
        return None, f"搜索失败: {err}"

    lrc_text, err = _kuwo_fetch_lyric(music_id)
    if lrc_text:
        return lrc_text, "成功"
    return None, f"已找到歌曲(ID:{music_id})，但歌词获取失败: {err}"


# ============================================================
#  QQ 音乐 —— 使用新版 u.y.qq.com 接口
# ============================================================

def _qq_search(keyword, artist, title):
    """QQ 音乐新版搜索 API (u.y.qq.com)"""
    req_data = {
        "comm": {"ct": 11, "cv": "1003006", "v": "1003006"},
        "request": {
            "module": "music.search.SearchCgiService",
            "method": "DoSearchForQQMusicDesktop",
            "param": {
                "query": keyword,
                "num_per_page": 20,
                "page_num": 1,
                "search_type": 0
            }
        }
    }

    try:
        res = requests.post(
            'https://u.y.qq.com/cgi-bin/musicu.fcg',
            json=req_data,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'},
            timeout=10
        )
        if res.status_code != 200:
            return None, None, f"HTTP {res.status_code}"

        data = res.json()
        song_list = data.get('request', {}).get('data', {}).get('body', {}).get('song', {}).get('list', [])
        if not song_list:
            return None, None, "未检索到任何结果"

        for song in song_list:
            api_song = song.get('name', '')
            api_artist = '/'.join([s.get('name', '') for s in song.get('singer', [])])
            songmid = song.get('mid', '')

            if songmid and is_match(artist, title, api_artist, api_song):
                return songmid, song.get('id', 0), None

        first = song_list[0]
        fa = '/'.join([s.get('name', '') for s in first.get('singer', [])])
        return None, None, f"有结果但无匹配 (首条: {fa} - {first.get('name', '')})"

    except requests.exceptions.Timeout:
        return None, None, "搜索请求超时"
    except Exception as e:
        return None, None, f"搜索异常: {e}"


def _qq_fetch_lyric(songmid, songid=0):
    """QQ 音乐歌词获取：先试旧接口，再试新接口"""

    # 方法 1: 旧歌词接口 (仍然可用于获取歌词)
    try:
        url = f"https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid={songmid}&format=json&nobase64=1"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://y.qq.com/',
        }
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            data = res.json()
            lyric = data.get('lyric', '')
            if lyric:
                return html.unescape(lyric), None
    except Exception:
        pass

    # 方法 2: 新版歌词接口 (u.y.qq.com)
    try:
        req_data = {
            "comm": {"ct": 11, "cv": "1003006", "v": "1003006"},
            "request": {
                "module": "music.musichallSong.PlayLyricInfo",
                "method": "GetPlayLyricInfo",
                "param": {"songMID": songmid, "songID": songid}
            }
        }
        res = requests.post(
            'https://u.y.qq.com/cgi-bin/musicu.fcg',
            json=req_data,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'},
            timeout=10
        )
        if res.status_code == 200:
            data = res.json().get('request', {}).get('data', {})
            lyric_b64 = data.get('lyric', '')
            if lyric_b64:
                decoded = base64.b64decode(lyric_b64).decode('utf-8')
                if decoded and '[' in decoded:
                    return decoded, None
    except Exception:
        pass

    return None, "两个歌词接口均未返回有效数据"


def get_lrc_qq(artist, title):
    """QQ 音乐获取歌词"""
    keyword = f"{artist} {title}".strip()

    songmid, songid, err = _qq_search(keyword, artist, title)
    if not songmid:
        return None, f"搜索失败: {err}"

    lyric, err = _qq_fetch_lyric(songmid, songid or 0)
    if lyric:
        return lyric, "成功"
    return None, f"已找到歌曲(mid:{songmid})，但歌词获取失败: {err}"


# ============================================================
#  Syncedlyrics (网易云/LRCLIB 等)
# ============================================================

def get_lrc_syncedlyrics(artist, title):
    """使用syncedlyrics库"""
    keyword = f"{artist} {title}".strip()
    try:
        # syncedlyrics internally fetches from Netease, LRCLIB, etc.
        # It's hard to strictly filter artist/title here as it directly returns the lrc text.
        # But we can assume it works as a final fallback.
        lrc = syncedlyrics.search(keyword)
        if lrc:
            return lrc, "成功"
        else:
            return None, "未在第三方库中匹配到任何歌词"
    except Exception as e:
        return None, f"第三方库请求异常: {e}"


# ============================================================
#  责任链入口
# ============================================================

def download_lrc(title, artist):
    """责任链模式：QQ -> 酷我 -> Syncedlyrics
    
    注：QQ 音乐(u.y.qq.com)成功率最高，优先使用。
    酷我旧 API 因版权限制大量歌曲搜不到原版，作为备选。
    """

    # 保证都不为空，空的话很难精确匹配
    if not title or not artist:
        return None, None, "缺少歌手或歌曲名元数据，无法进行精确匹配"

    error_logs = []

    # 1. 优先尝试 QQ 音乐（成功率最高）
    lrc, msg = get_lrc_qq(artist, title)
    if lrc:
        return lrc, "QQ", None
    error_logs.append(f"【QQ音乐】: {msg}")

    # 2. 尝试酷我（某些歌曲 QQ 没有时可能有）
    lrc, msg = get_lrc_kuwo(artist, title)
    if lrc:
        return lrc, "Kuwo", None
    error_logs.append(f"【酷我音乐】: {msg}")

    # 3. 尝试第三方库 (网易云/LRCLIB)
    lrc, msg = get_lrc_syncedlyrics(artist, title)
    if lrc:
        return lrc, "Netease/LRCLIB", None
    error_logs.append(f"【Netease/LRCLIB】: {msg}")

    # 全部失败，合并错误日志
    full_error_log = "\n  ".join(error_logs)
    return None, None, f"所有平台均匹配失败:\n  {full_error_log}"

