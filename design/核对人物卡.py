"""从人物索引检查编号、玩法字段与来源。加 --online 后只读抽取各页标题。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import json
import html
import difflib
import itertools
from urllib.parse import urlsplit

root = Path(__file__).parent
parser = argparse.ArgumentParser()
parser.add_argument('--online', action='store_true')
parser.add_argument('--start', type=int, default=1)
parser.add_argument('--end', type=int, default=100)
parser.add_argument('--count', type=int, default=100)
parser.add_argument('--ids', type=int, nargs='+')
args = parser.parse_args()
raw = (root/'人物索引.md').read_text(encoding='utf-8-sig')
listing = re.findall(r'\[(\d+) ([^\]]+)\]\(#fighter-(\d+)\)',raw)
parts = re.split(r'<a id="fighter-(\d+)"></a>',raw)
numbers = [f'{i:02d}' for i in range(1,args.count+1)]
assert [x for x,_,_ in listing] == [y for _,_,y in listing] == parts[1::2] == numbers
assert len(set(n for _,n,_ in listing)) == args.count
tasks, moves, names = [], {}, set()
for (idx,name,_),body in zip(listing,parts[2::2]):
    head=re.search(r'^### (.+)',body,re.M)[1]
    assert head.startswith(idx+' '+name) and '｜' in head, head
    alias=re.search(r'（(.+)）',head)
    key=(alias[1] if alias else name).lower().strip()
    assert key not in names,key
    names.add(key)
    links=re.findall(r'\]\((https://[^\s)]+)\)',body)
    assert links and '普攻' in body and '招牌机制' in body and '三格大招' in body, idx
    if int(idx)>4:
        assert '攻防选择' in body and '轻' in body and '重' in body, idx
    for k,url in enumerate(links):
        bits=urlsplit(url)
        assert bits.hostname and '.' in bits.hostname and not bits.username and not bits.port and bits.path, url
        tasks.append((idx,k,url))
    moves[idx]=body.split('招牌机制',1)[1].split('三格大招')[0].strip()
assert len(set(moves.values()))==len(moves)
assert len(set(t[2] for t in tasks))==len(tasks), '请复核重复出处'
if args.count == 100:
    expected = [t[2] for t in tasks]
    report = (root/'首批核验.md').read_text(encoding='utf-8')
    assert re.findall(r'\]\((https://[^)]+)\)',report)==expected, '核验记录与索引不一致'
    page = (root/'人物检索.html').read_text(encoding='utf-8')
    assert re.findall(r'<article id="fighter-(\d+)"',page)==numbers
    assert [html.unescape(x) for x in re.findall(r'href="(https://[^"]+)"',page)]==expected
    assert not re.search(r'胖橘|章鱼|抢盘子|你先别端走',raw)
print('人物',len(names),'链接',len(tasks),'不同 URL',len(set(t[-1] for t in tasks)))
print('招牌机制文本最接近的三组',sorted([(round(difflib.SequenceMatcher(None,moves[a],moves[b]).ratio(),3),a,b) for a,b in itertools.combinations(moves,2)], reverse=True)[:3])
if not args.online:
    raise SystemExit()
import requests

def check(task):
    idx,k,url=task
    info=dict(id=idx,link=k,url=url)
    try:
        with requests.get(url,stream=True,timeout=(6,12),headers={'User-Agent':'Mozilla/5.0 (compatible; EditorialLinkCheck/1.0)'}) as resp:
            data=b''
            for chunk in resp.iter_content(16384):
                data+=chunk
                if b'</title>' in data.lower() or len(data)>250000: break
            enc='gb18030' if re.search(rb'charset=["\x27 ]*gb',data,re.I) else 'utf-8'
            m=re.search(r'<title[^>]*>(.*?)</title>',data.decode(enc,'replace'),re.I|re.S)
            title=' '.join(html.unescape(m[1]).split()) if m else ''
            info.update(code=resp.status_code,title=title[:170],dest=resp.url.split('?')[0])
    except Exception as exc:
        info.update(code=0,title=type(exc).__name__)
    print(json.dumps(info,ensure_ascii=False),flush=True)

with ThreadPoolExecutor(max_workers=5) as pool:
    list(pool.map(check,[t for t in tasks if args.start<=int(t[0])<=args.end and (not args.ids or int(t[0]) in args.ids)]))
