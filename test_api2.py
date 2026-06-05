# -*- coding: utf-8 -*-
import requests
import urllib.parse
import ast
import html

def fetch_kuwo(keyword):
    search_url = f"http://search.kuwo.cn/r.s?all={urllib.parse.quote(keyword)}&ft=music&itemset=web_2013&client=kt&pn=0&rn=1&rformat=json&encoding=utf8"
    try:
        res = requests.get(search_url).text.replace('\r\n', '')
        data = ast.literal_eval(res)
        rid = data['abslist'][0]['MUSICRID'].split('_')[-1]
        lrc_url = f"http://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId={rid}"
        lrc_res = requests.get(lrc_url).json()
        if lrc_res.get('status') == 200 and 'lrclist' in lrc_res['data']:
            lrclist = lrc_res['data']['lrclist']
            lrc_text = ""
            for line in lrclist:
                time = float(line['time'])
                m = int(time // 60)
                s = int(time % 60)
                ms = int((time - m * 60 - s) * 100)
                lrc_text += f"[{m:02d}:{s:02d}.{ms:02d}]{line['lineLyric']}\n"
            return lrc_text
    except Exception as e:
        print("Kuwo error:", e)
    return None

def fetch_qq(keyword):
    search_url = f"https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=1&n=1&w={urllib.parse.quote(keyword)}&format=json"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        res = requests.get(search_url, headers=headers).json()
        songmid = res['data']['song']['list'][0]['songmid']
        lrc_url = f"https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid={songmid}&format=json&nobase64=1"
        headers['Referer'] = 'https://y.qq.com/'
        lrc_res = requests.get(lrc_url, headers=headers).json()
        lyric = lrc_res.get('lyric')
        if lyric:
            return html.unescape(lyric)
    except Exception as e:
        print("QQ error:", e)
    return None

def fetch_netease(keyword):
    data = {'s': keyword, 'limit': 1, 'type': 1, 'offset': 0}
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        res = requests.post('http://music.163.com/api/search/pc', data=data, headers=headers).json()
        id = res['result']['songs'][0]['id']
        lrc_res = requests.get(f'http://music.163.com/api/song/lyric?id={id}&lv=1&kv=1&tv=-1', headers=headers).json()
        return lrc_res.get('lrc', {}).get('lyric')
    except Exception as e:
        print("Netease error:", e)
    return None

keyword = "周杰伦 晴天"
print("Kuwo:\n", fetch_kuwo(keyword)[:100] if fetch_kuwo(keyword) else None)
print("QQ:\n", fetch_qq(keyword)[:100] if fetch_qq(keyword) else None)
print("Netease:\n", fetch_netease(keyword)[:100] if fetch_netease(keyword) else None)
