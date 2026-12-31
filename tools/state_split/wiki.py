"""Slow, polite client for the Wikimedia APIs: one request at a time, waits as long as the server asks."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

AGENT = {'User-Agent': 'flag-fetch-script/1.0 (non-commercial game mod)'}
last = [0.0]


def get(url, gap=1.5):
    for _ in range(8):
        time.sleep(max(0, last[0] + gap - time.time()))
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            wait = min(int(e.headers.get('Retry-After') or 60), 600)
            print('asked to wait', wait, 's', flush=True)
            time.sleep(wait + 1)
    raise RuntimeError('still refused: ' + url)


def api(host, **k):
    return json.loads(get(f'https://{host}/w/api.php?' + urllib.parse.urlencode(dict(k, format='json', maxlag=5))))
