import requests

rid = "152809941"  # 周杰伦 晴天

urls = [
    f"http://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId={rid}",
    f"https://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId={rid}",
    f"http://m.kuwo.cn/newh5/app/play/lrc?musicId={rid}",
    f"http://kuwo.cn/api/www/search/searchMusicBykeyWord?key=晴天&pn=1&rn=1"
]

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Referer': 'http://m.kuwo.cn/',
    'Cookie': 'kw_token=test_token',
    'csrf': 'test_token'
}

for url in urls:
    try:
        print(f"Testing {url}")
        res = requests.get(url, headers=headers, timeout=5)
        print("Status:", res.status_code)
        print("Text:", res.text[:200])
        print("-" * 50)
    except Exception as e:
        print(f"Error: {e}")
