import requests
import json
import urllib.parse

def test_kuwo(keyword):
    print(f"--- Testing Kuwo for {keyword} ---")
    search_url = f"http://search.kuwo.cn/r.s?all={urllib.parse.quote(keyword)}&ft=music&itemset=web_2013&client=kt&pn=0&rn=1&rformat=json&encoding=utf8"
    try:
        # Kuwo's API often returns text resembling JSON but with single quotes or invalid format, we might need eval or regex. Let's see.
        res = requests.get(search_url).text
        # the response format of Kuwo is sometimes a javascript string.
        print("Search Res:", res[:200])
    except Exception as e:
        print("Kuwo error:", e)

def test_qq(keyword):
    print(f"--- Testing QQ for {keyword} ---")
    try:
        search_url = f"https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=1&n=1&w={urllib.parse.quote(keyword)}&format=json"
        res = requests.get(search_url).json()
        print("Search Res keys:", res.keys())
        if 'data' in res and 'song' in res['data'] and 'list' in res['data']['song'] and len(res['data']['song']['list']) > 0:
            songmid = res['data']['song']['list'][0]['songmid']
            print("Songmid:", songmid)
            lyric_url = f"https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid={songmid}&format=json&nobase64=1"
            headers = {'Referer': 'https://y.qq.com/'}
            lrc_res = requests.get(lyric_url, headers=headers).json()
            print("Lyric res:", lrc_res.get('lyric', 'None')[:100])
    except Exception as e:
        print("QQ error:", e)

def test_netease(keyword):
    print(f"--- Testing Netease for {keyword} ---")
    try:
        data = {'s': keyword, 'limit': 1, 'type': 1, 'offset': 0}
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.post('http://music.163.com/api/search/pc', data=data, headers=headers).json()
        if 'result' in res and 'songs' in res['result']:
            id = res['result']['songs'][0]['id']
            print("ID:", id)
            lrc_res = requests.get(f'http://music.163.com/api/song/lyric?id={id}&lv=1&kv=1&tv=-1', headers=headers).json()
            print("Lyric:", lrc_res.get('lrc', {}).get('lyric', 'None')[:100])
    except Exception as e:
        print("Netease error:", e)

test_kuwo('周杰伦 晴天')
test_qq('周杰伦 晴天')
test_netease('周杰伦 晴天')
