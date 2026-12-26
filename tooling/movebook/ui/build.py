"""Build the standalone movebook with Python 3.10+, standard library only."""
from pathlib import Path
import argparse, json, re, hashlib

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT.parent / 'data'
# Preserve the input's provenance. Do not relabel older data as a new release.
ORIGIN = '3cf6bdc1070b41e2a6200aad7afa7197ce8794f55b27563257f2ef5df7e20cef'
TOKENS = set('forward back up down light heavy skill guard'.split())
KEYS = 'left right up down light heavy skill guard'.split()
FIGHTERS = {'shared':'通用', 'oath':'誓约', 'echo':'回响'}

def need(test, message):
    if not test:
        raise ValueError(message)

def strings(obj, fields):
    for key in fields:
        need(isinstance(obj.get(key), str) and obj[key].strip(), f'缺少有效文本 {key} in {obj}')

def validate(data):
    need(data['fingerprint'] == ORIGIN, '制表来源指纹不符')
    need(data['fighters']==FIGHTERS, '角色表不符')
    need(isinstance(data['groups'], list) and len(data['groups']) == 6 and
         set(data['groups']) == {'基础','防守','招牌','强化','大招','连段'}, '招式分类不符')
    c=data['controls']
    for source, expected in [(c['keyboard']['p1'], 'ADWSJKLI'), (c['keyboard']['p2'], '←→↑↓1235'), (c['gamepad'],'←→↑↓AXYB')]:
        need(source == dict(zip(KEYS,expected)), '按键与锁版不符')
    need(c['facing']=={'right':{'forward':'right','back':'left'},'left':{'forward':'left','back':'right'}}, '朝向表不符')
    need(isinstance(c['notes'],list) and all(isinstance(t,str) and t.strip() for t in c['notes']),'操作提示无效')
    for item in c.get('shortcuts',[]): strings(item,['action','keyboard','gamepad'])
    for group, fields in [('glossary',['term','text']),('mistakes',['problem','fix'])]:
        need(isinstance(data[group],list),group)
        for obj in data[group]: strings(obj,fields)
    need(isinstance(data['moves'],list) and data['moves'], '无招式')
    seen=set()
    for m in data['moves']:
        strings(m,['id','title','cost','use','punish','group','fighter'])
        k=m['id']
        need(m['fighter'] in FIGHTERS and m['group'] in data['groups'],k)
        need(re.fullmatch(re.escape(m['fighter'])+r'\.[a-z0-9-]+',k) and k not in seen,k)
        seen.add(k)
        strings(m,['note'])
        steps=m['steps']
        need(isinstance(steps,list) and steps,k)
        for chord in steps:
            need(isinstance(chord,list) and 0<len(chord)==len(set(chord)) and set(chord)<=TOKENS,k)
            need(not {'up','down'}<=set(chord) and not {'forward','back'}<=set(chord) and len(chord)<=3,k)
        hints=m.get('hints')
        need(isinstance(hints,list) and len(hints)==len(steps) and all(isinstance(h,str) and h.strip() for h in hints), k+' hints 错位')
    # Reject the inverted vertical tokens seen in an early work-in-progress file.
    for m in data['moves']:
        if m['id'] in {'shared.jump','shared.jump-in','shared.jump-back','shared.air'}:
            need('up' in m['steps'][0],m['id']+' 应先向上')
        if m['id'] in {'shared.duck','shared.lowguard','shared.sweep','echo.steam','echo.ex-steam','echo.combo-steam','echo.combo-five','oath.vow-guard','oath.ex-parry'}:
            need(any('down' in group for group in m['steps']),m['id']+' 缺向下输入')

def read_data(folder):
    def load(name):
        return json.loads((folder/name).read_text(encoding='utf-8-sig'))
    data=load('moves.json')
    controls=load('controls.json')
    need(controls==data['controls'], 'controls.json 与 moves.json 内嵌映射不一致')
    validate(data)
    return data

def render(data):
    validate(data)
    template=(ROOT/'page.html.in').read_text(encoding='utf8')
    parts={'STYLE':(ROOT/'style.css').read_text(encoding='utf8').strip(),
           'APP':(ROOT/'app.js').read_text(encoding='utf8').strip(),
           'DATA':json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')}
    for name in parts: need(template.count('@@'+name+'@@')==1,'模板异常')
    return re.sub(r'@@(STYLE|DATA|APP)@@',lambda m:parts[m[1]],template).replace('\r\n','\n').encode('utf8')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='生成可双击打开的离线出招表')
    ap.add_argument('--data','--input-dir',type=Path,default=DATA_DIR,help='含 moves.json 和 controls.json 的目录')
    ap.add_argument('-o','--output',type=Path,required=True,help='输出 HTML 文件')
    args=ap.parse_args()
    try:
        need(args.output.suffix.lower()=='.html','输出应为 HTML')
        data=read_data(args.data)
        raw=render(data)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_bytes(raw)
    except (ValueError,KeyError,TypeError,OSError) as error:
        ap.error(str(error))
    print(args.output.name,len(data['moves']),'moves',len(raw),'bytes',hashlib.sha256(raw).hexdigest())
