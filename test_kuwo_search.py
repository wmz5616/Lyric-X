import requests
import urllib.parse
import re

def search(keyword):
    search_url = f"http://search.kuwo.cn/r.s?all={urllib.parse.quote(keyword)}&ft=music&itemset=web_2013&client=kt&pn=0&rn=1&rformat=json&encoding=utf8"
    res = requests.get(search_url, timeout=5).text

    match = re.search(r"MUSICRID'\s*:\s*'MUSIC_(\d+)'", res)
    if match:
        print(f"Keyword: {keyword}")
        print("Found ID:", match.group(1))
        
        name_match = re.search(r"SONGNAME'\s*:\s*'([^']+)'", res)
        if name_match:
            print("Found Song Name:", urllib.parse.unquote(name_match.group(1)).replace('&nbsp;', ' '))
        print("-" * 20)
    else:
        print(f"Keyword: {keyword} -> No match")

search("BANG BANG IVE")
search("IVE BANG BANG")
search("IVE - BANG BANG")
