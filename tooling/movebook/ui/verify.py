"""Offline verification. Run from this folder with python -B -X utf8 verify.py"""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
from hashlib import sha256
from copy import deepcopy
import json, re, sys, argparse, subprocess, tempfile, os, stat
sys.dont_write_bytecode=True
from build import ROOT,render,validate,read_data,DATA_DIR

if not __debug__:
    raise SystemExit('测试不可关闭 Python 断言')

class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.ids=set()
        self.links=[]
        self.radios=[]
        self.labels=0
        self.csp=''
        self.scripts=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='input' and attrs.get('type')=='radio':
            assert 'label' in self.stack and 'fieldset' in self.stack
            self.radios.append((attrs['name'],attrs['value'],'checked' in attrs))
        if tag=='legend': self.labels+=1
        if tag=='button': assert attrs.get('type')=='button'
        assert not any(k in attrs for k in ('tabindex','accesskey','autofocus'))
        assert tag not in {'base','form','img','object','iframe','audio','video','embed','link','source','track','canvas'},tag
        if tag not in {'input','meta','br','hr'}: self.stack.append(tag)
        if tag=='script': self.scripts+=1
        if tag=='meta' and attrs.get('http-equiv')=='Content-Security-Policy': self.csp=attrs['content']
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        for key,val in attrs.items():
            assert not key.startswith('on')
            assert key not in {'src','srcset','xlink:href','action','formaction','ping','style'}
            if key=='href':
                assert val.startswith('#')
                self.links.append(val[1:])
            for dest in re.findall(r'url\(([^)]+)\)',val or ''):
                assert dest.startswith('#')
                self.links.append(dest[1:])
    def handle_endtag(self,tag):
        assert self.stack.pop()==tag,tag

def check_rejected(file):
    try: validate(file)
    except ValueError: return
    raise AssertionError('accepted invalid data')

# These are the reviewed input bytes, independent of the game being checked.
DATA_HASHES={
    'moves.json':'b74a01f9af15d8e32cc2820875b8e38d1b69705a3cd82c22ee39dd44eacae3da',
    'controls.json':'475535c31975d44c021de6ff575055bfa50eb8c1eb31f8e0cf5b2e377f3f0e91',
}

def verify_game(game, expected):
    def fail(error):
        raise error
    if not all((game/name).is_file() for name in ('project.godot','main.gd','input/local_controls.gd')):
        raise ValueError('请指定完整的 game 工程根目录')
    rows={}
    for parent,dirs,files in os.walk(game,onerror=fail):
        dirs[:]=[d for d in dirs if d!='.godot']
        for name in dirs+files:
            p=Path(parent)/name
            info=p.lstat()
            if ((os.name=='nt' and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                    or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))):
                raise ValueError(f'工程含链接或特殊文件 {p}')
            if stat.S_ISREG(info.st_mode):
                rows[p.relative_to(game).as_posix()]=sha256(p.read_bytes()).hexdigest()
    actual=sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode('utf8')).hexdigest()
    if actual!=expected:
        raise ValueError(f'工程指纹不符，预期 {expected}，实际 {actual}（{len(rows)} 文件）')
    # Check declared arrays, not matching strings in comments or unrelated code.
    gd=(game/'input/local_controls.gd').read_text(encoding='utf8')
    gd=re.sub(r'#[^\n]*','',gd)
    for key,values in {
        'MAP':'[[KEY_A,KEY_D,KEY_W,KEY_S,KEY_J,KEY_K,KEY_L,KEY_I],[KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_KP_1,KEY_KP_2,KEY_KP_3,KEY_KP_5]]',
        'ALT_P2':'[KEY_1,KEY_2,KEY_3,KEY_5]',
        'BUTTONS':'[JOY_BUTTON_DPAD_LEFT,JOY_BUTTON_DPAD_RIGHT,JOY_BUTTON_DPAD_UP,JOY_BUTTON_DPAD_DOWN,JOY_BUTTON_A,JOY_BUTTON_X,JOY_BUTTON_Y,JOY_BUTTON_B]',
    }.items():
        found=re.findall(rf'^const\s+{key}\s*=\s*(\[[\w,\s\[\]]+\])[ \t]*$',gd,re.M)
        if len(found)!=1 or re.sub(r'\s+','',found[0]).replace(',]',']')!=values:
            raise ValueError(f'无法确认键位声明 {key}，请复核手册映射')
    print('PASS game fingerprint',actual,'files',len(rows),'and static control declarations')

parser=argparse.ArgumentParser(description='离线复建、静态检查与模拟 DOM 测试',allow_abbrev=False)
parser.add_argument('--data','--input-dir',type=Path,default=DATA_DIR)
parser.add_argument('--game',type=Path,help='可选的冻结 game 源码目录')
parser.add_argument('--expected-fingerprint',help='与 --game 同传，独立验收记录中的完整 64 位十六进制工程 SHA-256')
parser.add_argument('--reference',type=Path,help='与指定的 HTML 逐字节比较')
args=parser.parse_args()
if (args.game is None)!=(args.expected_fingerprint is None):
    parser.error('--game 与 --expected-fingerprint 必须同时指定')
if args.game and not re.fullmatch('[0-9a-fA-F]{64}',args.expected_fingerprint):
    parser.error('--expected-fingerprint 必须是完整的 64 位十六进制 SHA-256')
try:
    for name,expected in DATA_HASHES.items():
        actual=sha256((args.data/name).read_bytes()).hexdigest()
        if actual!=expected:
            raise ValueError(f'{name} SHA256 不符，预期 {expected}，实际 {actual}')
        print(name,'SHA256',actual)
    if args.game:
        verify_game(args.game,args.expected_fingerprint.lower())
    else:
        print('SKIP game verification (UI only).')
except (OSError,ValueError) as error:
    parser.error(str(error))
data=read_data(args.data)
raw=render(data)
if args.reference:
    assert raw==args.reference.read_bytes(), 'HTML 与对照文件不同'
    print('Reference HTML byte-identical.')
s=raw.decode('utf8')
assert len(data['moves'])==59 and Counter(m['fighter'] for m in data['moves'])=={'shared':16,'oath':17,'echo':26}
assert (len(data['glossary']),len(data['mistakes']),len(data['controls']['shortcuts']))==(10,11,10)
assert all(len(m['steps'])==len(m['hints']) and m['note'] for m in data['moves'])
assert json.loads(re.search(r'id="data">(.*?)</script>',s,re.S)[1])==data
print('Rebuild exact, UTF-8. 59 records, 6 categories, 10 glossary items, 11 common mistakes, 10 menu shortcuts.')
print('Input provenance',data['fingerprint'])
print('HTML SHA256',sha256(raw).hexdigest(),'bytes',len(raw))
audit=Audit()
audit.feed(s)
audit.close()
assert not audit.stack and set(audit.links)<=audit.ids
assert audit.labels==4 and len(audit.radios)==8
assert {k:v for k,v,selected in audit.radios if selected}==dict(fighter='oath',seat='p1',device='keyboard',face='right')
for required in ('href="#search"','aria-keyshortcuts="/"','aria-label="搜索招名、按键或反制方法"',
                 'role="status"','aria-live="polite"','aria-atomic="true"','aria-label="清空搜索"',
                 'name="viewport" content="width=device-width, initial-scale=1"'):
    assert required in s,required
assert audit.scripts==2 and "default-src 'none'" in audit.csp and "connect-src 'none'" in audit.csp
assert not re.search(r'https?:|file:|ftp:|javascript:|@import|@font-face|XMLHttpRequest|fetch\s*\(|WebSocket|window\.open|location\.|sendBeacon|localStorage|sessionStorage|document\.cookie|\beval\s*\(|new Function|\.exe\b|@@[A-Z]+@@',s,re.I)
css=s.split('<style>')[1].split('</style>')[0]
assert 'url(' not in css and css.count('{')==css.count('}')
assert all(f'max-width:{w}px' in css for w in [1000,820,540,365])
for required in (':focus-visible','input:focus-visible+span','.searchbox:focus-within',
                 'overflow-wrap:anywhere','flex-wrap:wrap','@media(forced-colors:active)'):
    assert required in css,required
for selector,block in re.findall(r'([^{}]+)\{([^{}]*)\}',css):
    if re.search(r'white-space *: *nowrap|overflow *: *hidden|text-overflow *: *ellipsis',block):
        assert selector.strip() in {'.hero','.mast p strong'},selector
assert '<strong>被挡就停。</strong>' in s
print('Static keyboard semantics: labelled native radio groups, skip link, search, live status, focus indicators.')
print('Offline structure: balanced tags, unique IDs, internal references, inline CSS / JS / vector / data, CSP, no remote URLs, no media or storage APIs.')
for name,broken in [('shared.jump',[['down']]),('shared.lowguard',[['up','guard']]),('echo.steam',[['up','skill']]),('shared.sweep',[['up','heavy']]),('shared.throw',[['wrong','heavy']])]:
    test=deepcopy(data)
    next(m for m in test['moves'] if m['id']==name)['steps']=broken
    check_rejected(test)
test=deepcopy(data)
test['moves'][0]['hints']=[]
check_rejected(test)
test=deepcopy(data)
test['controls']['keyboard']['p2']['guard']='I'
check_rejected(test)
test=deepcopy(data)
test['moves'][0]['note']='</script><script>alert(1)</script>'
assert render(test).count(b'</script>')==2
print('Malformed input checks: inverted jump/low guard/sweep/steam, bad tokens, missing step hints, bad key map rejected, embedded closing tag escaped.')
# Width budgets for layout constraints, not a screen render.
for w in range(320,1921):
    main=min(1184,w-(22 if w<=365 else 28 if w<=540 else 40 if w<=1000 else 64))
    card=(main if w<=820 else (main-16)/2)-2-(28 if w<=540 else 42)
    assert card>=268
    key=32 if w<=540 else 35
    gap=3 if w<=365 else 5
    for n in range(1,4):
        chord=key*n+(17+2*gap)*(n-1)
        basis=(card if w<=670 else 194) if n==3 else (124 if w<=540 else 136)
        assert chord+ (20 if w<=540 else 24)<=min(card,basis)
    if w<=820:
        n=4 if w<=540 else 7
        assert (main-7*(n-1))/n>=44
        assert ((main-14)/2-5)/2>=64
    else:
        assert main >= (285+14+7*52+6*7 if w<=1000 else min(.35*main,362)+14+7*66+6*7)
print('PASS CSS width arithmetic 320 to 1920 inclusive, 1601 integer widths. No graphical browser, GPU or visual acceptance.')
for physical,percent in [(1280,100),(1280,150),(1280,200),(1280,400),(1920,200),(1920,400)]:
    width=physical*100//percent
    assert width>=320
    if width<=820:
        assert '.tools{flex-direction:column;align-items:stretch;position:static' in css
        assert '#cards{grid-template-columns:1fr}' in css
    if width<=540:
        assert '#groups{grid-template-columns:repeat(4,1fr)' in css
print('PASS six zoom-equivalent width checks, 100 to 400 percent. No font metrics measured.')
with tempfile.TemporaryDirectory(prefix='movebook-') as tmp:
    folder=Path(tmp)
    html=folder/'出招与反制.html'
    cmd=[sys.executable,'-B','-X','utf8',str(ROOT/'build.py'),'--data',str(args.data.resolve()),'-o',str(html)]
    subprocess.run(cmd,cwd=folder,check=True,stdout=subprocess.PIPE)
    assert html.read_bytes()==raw, 'CLI 复建不同'
    # The app is tested only after generating its source from this checkout.
    sys.stdout.flush()
    subprocess.run(['node',str(ROOT/'check.cjs'),str(html),str(args.data.resolve())],cwd=folder,check=True)
    altered=deepcopy(data['controls'])
    altered['keyboard']['p1']['up']='S'
    (folder/'moves.json').write_bytes((args.data/'moves.json').read_bytes())
    (folder/'controls.json').write_text(json.dumps(altered),encoding='utf8')
    try:
        read_data(folder)
    except ValueError as error:
        assert 'controls.json' in str(error)
    else:
        raise AssertionError('accepted divergent controls.json')
print('PASS isolated CLI rebuild and mismatched controls rejection.')

