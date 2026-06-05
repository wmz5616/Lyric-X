import requests
import urllib.parse

def test_kuwo_new_api(keyword):
    print(f"\n--- Testing NEW Kuwo API for: {keyword} ---")
    url = f"http://www.kuwo.cn/api/www/search/searchMusicBykeyWord?key={urllib.parse.quote(keyword)}&pn=1&rn=30"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'Referer': 'http://www.kuwo.cn/',
        'csrf': 'KOBBEK17JQA',
        'Cookie': 'kw_token=KOBBEK17JQA;'
    }
    try:
        res = requests.get(url, headers=headers, timeout=5)
        print("Status Code:", res.status_code)
        print("-> Response Text:", res.text[:200])
    except Exception as e:
        print(f"Error: {e}")

test_kuwo_new_api("周杰伦 晴天")
