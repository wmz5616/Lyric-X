# -*- coding: utf-8 -*-
import requests
import urllib.parse
import re
import json

def fetch_qq(keyword):
    search_url = f"https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=1&n=1&w={urllib.parse.quote(keyword)}&format=json"
    headers = {'User-Agent': 'Mozilla/5.0'}
    res_text = requests.get(search_url, headers=headers).text
    print("QQ search res raw:", res_text[:100])
    
def fetch_netease(keyword):
    data = {'s': keyword, 'limit': 1, 'type': 1, 'offset': 0}
    headers = {'User-Agent': 'Mozilla/5.0'}
    res_json = requests.post('http://music.163.com/api/search/pc', data=data, headers=headers).json()
    print("Netease search res:", res_json)

def fetch_kuwo(keyword):
    search_url = f"http://search.kuwo.cn/r.s?all={urllib.parse.quote(keyword)}&ft=music&itemset=web_2013&client=kt&pn=0&rn=1&rformat=json&encoding=utf8"
    res = requests.get(search_url).text
    print("Kuwo raw:", res[:200])
    
fetch_qq('周杰伦 晴天')
fetch_netease('周杰伦 晴天')
fetch_kuwo('周杰伦 晴天')
