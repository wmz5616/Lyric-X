# -*- coding: utf-8 -*-
import requests
import urllib.parse
import re

def fetch_kuwo(keyword):
    search_url = f"http://search.kuwo.cn/r.s?all={urllib.parse.quote(keyword)}&ft=music&itemset=web_2013&client=kt&pn=0&rn=1&rformat=json&encoding=utf8"
    res = requests.get(search_url).text
    match = re.search(r"MUSICRID'\s*:\s*'MUSIC_(\d+)'", res)
    if match:
        rid = match.group(1)
        print("Kuwo ID:", rid)
        lrc_url = f"http://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId={rid}"
        lrc_res = requests.get(lrc_url).json()
        if lrc_res.get('status') == 200 and 'data' in lrc_res and 'lrclist' in lrc_res['data']:
            lrclist = lrc_res['data']['lrclist']
            lrc_text = ""
            for line in lrclist:
                time = float(line['time'])
                m = int(time // 60)
                s = int(time % 60)
                ms = int((time - m * 60 - s) * 100)
                lrc_text += f"[{m:02d}:{s:02d}.{ms:02d}]{line['lineLyric']}\n"
            print("Kuwo Lyric success, length:", len(lrc_text))
            return lrc_text
    return None

def fetch_qq(keyword):
    search_url = f"https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=1&n=1&w={urllib.parse.quote(keyword)}&format=json"
    headers = {'User-Agent': 'Mozilla/5.0'}
    res = requests.get(search_url, headers=headers).json()
    try:
        songmid = res['data']['song']['list'][0]['songmid']
        lrc_url = f"https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid={songmid}&format=json&nobase64=1"
        headers['Referer'] = 'https://y.qq.com/'
        lrc_res = requests.get(lrc_url, headers=headers).json()
        print("QQ Lyric success, length:", len(lrc_res.get('lyric', '')))
    except Exception as e:
        print("QQ Error:", e)

def fetch_netease(keyword):
    # Try alternative netease API or rely on Kuwo for now
    pass

fetch_kuwo('周杰伦 晴天')
fetch_qq('周杰伦 晴天')
