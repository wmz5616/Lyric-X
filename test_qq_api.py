import requests
import urllib.parse
keyword = "BANG BANG IVE"
search_url = f"https://c.y.qq.com/soso/fcgi-bin/client_search_cp?p=1&n=1&w={urllib.parse.quote(keyword)}&format=json"
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
try:
    res = requests.get(search_url, headers=headers, timeout=5).json()
    print("QQ Search:", res['data']['song']['list'][0]['songname'])
except Exception as e:
    print("QQ Error:", e)
