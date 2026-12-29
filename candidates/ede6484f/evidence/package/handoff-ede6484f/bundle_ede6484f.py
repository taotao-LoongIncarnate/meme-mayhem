"""Assemble files and a non-seekable ZIP together. No reading back either finished copy."""
from pathlib import Path
from hashlib import sha256
import sys, json, re, zipfile, datetime
handoff=Path(__file__).resolve().parent
here=handoff.parent
p=here.parents[2]
run=here/'runs'/'cached-ede6484fc330-20261228-051144-189207'
source=run/'work'
name='Meme-Mayhem-Heroes-ede6484f'
dest=p/'dist'/name
staging=handoff/'bundle'/name
exe='Meme-Mayhem.exe'
archive=name+'-Windows-x64.zip'
def need(ok,why):
    if not ok:raise ValueError(why)
def text(s):return s.strip().replace('\r\n','\n').replace('\n','\r\n').encode('utf-8-sig')+b'\r\n'
def fixed(b,h):
    need(sha256(b).hexdigest()==h,'input digest mismatch')
    return b
def write(f,d):need(f.write(d)==len(d),'short write')
class Sink:
    def __init__(self,f):
        self.f=f
        self.sha=sha256()
        self.n=0
    def tell(self):return self.n
    def write(self,b):
        write(self.f,b)
        self.sha.update(b)
        self.n+=len(b)
        return len(b)
    def flush(self):self.f.flush()

def main():
    need(not dest.exists() and dest.resolve()==dest and staging.resolve()==staging,'not a fresh destination')
    job=json.loads(fixed((run/'export.ready.json').read_bytes(),'cab3091c20e2eae37d3df37978be53cdf081c994a34e0d40f4c0d48097368fbe'))
    inp=job['files']
    need(len(inp)==193 and job['source']=='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124' and
        job['cache']=='eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7','release identity')
    pins={
        'stage/market.gd':'a34e3ea58bc37c0f1f706805b17053f1375049bece94706e1976c5fb0f63fe3b',
        'visual/fighter_motion.gd':'61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c',
        'visual/fighter_surface.gdshader':'3ff736bc820473b9a2e5afbb28b40f1efe5858b71e06b6356199a683bcfa55fc',
        'visual/sparks.gd':'04032ca4ce1b7757a1bf5c97c330e0f4740a496d0cd58a920bbe4e1a598b195a',
        'fighters/oath.glb':'406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797',
        'fighters/echo.glb':'30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'}
    need(pins.items()<=inp.items(),'asset identity')
    def component(k):return fixed((source/k).read_bytes(),inp[k])
    logdata=fixed((run/'export.engine.log').read_bytes(),'e8e0438deb55343601dd46f59a1b2cca24b6a2ad3303af76ec352a9cff5c8783')
    log=logdata.decode('utf8',errors='replace')
    q=fixed((run/'export.queue.log').read_bytes(),'64d328d219f7890d3895a16bfa2b6877b8f70fdfaE783d6c5107125ffc90f88a'.lower()).decode('utf8',errors='replace')
    need('exit=0 direct_peak_ws=' in q and 'Godot Engine v4.8.stable.official.6b1d9928d' in log+q,'export or engine')
    need('[ DONE ] savepack' in log and not re.search('WARNING:|ERROR:|CrashHandlerException|reimport\\s*\\|',log+q),'export diagnostic')
    entries=[line.split('res://',1)[1].strip() for line in log.splitlines() if 'savepack' in line and 'res://' in line]
    paths=set(entries)
    required={'stage/market.gdc','visual/sparks.gdc','fighters/oath.glb.import','fighters/echo.glb.import','visual/fighter_motion.gdc',
              'visual/fighter_material.gdc','visual/fighter_surface.gdshader','fonts/OFL.txt','fonts/NOTICE.txt',
              'fonts/coverage.txt','main.gdc','project.binary','training/coach.gdc','training/feedback.gdc'}
    media={k for k in inp if k.startswith('.godot/imported/') and k.endswith(('.ctex','.scn'))}
    need(len(media)==15 and required|media<=paths,sorted((required|media)-paths))
    for weight in ['Medium','Bold','Black']:
        need(any(k.endswith('-QuayArenaSC-'+weight+'.res') for k in paths),'font '+weight)
    need(not any(k.startswith(('tests/','.godot/editor/','training/verify','addons/')) or
            k.endswith(('.py','.ps1','.log','.md','.blend','.gd','.tmp','.md5')) or
            re.search('(?i)pro_reference|[a-z]:|[\\\\]|^/|\\.\\./',k) for k in paths),'unwanted log entry')
    need('binary_format/embed_pck=true' in component('export_presets.cfg').decode(),'embedded PCK')
    notices=(here/'runs/20261227-181415-510360/Godot-LICENSE.txt').read_bytes()
    fixed(notices,'ba523b840b5894ef1bbdd61fb2f2ee06fe429a685d8f9aefdf38827e5614e4e6')
    need(b'Permission is hereby granted' in notices and b'Godot Engine 4.8' in notices,'Godot license')
    manual=component('CONTROLS.md').decode('utf-8-sig').replace('(training/README.md)','(练习课程.md)')
    pause="按 Esc 或手柄 Start 继续对战后，至少隔一个物理步（60 Hz 下约 17 毫秒）再按招式键。避免开关菜单与攻击同帧。"
    manual=manual.replace("暂停或返回时，请等页面切换后再按下一键。",pause)
    need(pause in manual,"pause instructions")
    training=component('training/README.md').decode('utf-8-sig').replace('\r\n','\n')
    courses=training.split('## 玩家操作\n')[1].split('## 主程序接线')[0].strip()
    docs={'操作手册.md':text(manual),'练习课程.md':text('# 自由练习\n\n'+courses),
          'licenses/Godot-LICENSE.txt':notices,'licenses/NOTICE.txt':component('fonts/NOTICE.txt'),
          'licenses/OFL.txt':component('fonts/OFL.txt')}
    docs['开始前请读.txt']=text(f"""全明星大乱斗 · 山城夜市
Windows x64　｜　ede6484f　｜　2026-12-28

安装与启动
请将便携 ZIP 完整解压到一个新文件夹。支持图形运行的 Windows x64 电脑可双击 Meme-Mayhem.exe。引擎和游戏数据已嵌入 EXE，无需另装 Godot、Blender 或字体。请一并保留说明与 licenses 文件夹。
本机曾出现 Windows 141 图形超时，原因尚未查明。本次只做无头导出，暂不在该机启动图形窗口。
默认流畅档，开启垂直同步，帧率上限 60。程序会在当前用户的 Godot 数据目录中保存设置。不同版本可能共用这些设置，保留旧目录即可保留旧程序。

第一次对战
主菜单按 Enter 开始单人对战，默认新手难度。在第一行按左右键切换本地双人，Tab 换角色。先赢两回合获胜。
1P　A / D 移动，W 跳，S 蹲，J 轻击，K 重击，L 技能，I 防御。
2P　方向键移动、跳、蹲，1 轻击，2 重击，3 技能，5 防御。主键盘数字行与小键盘均可。
技能加防御用一格气强化，重击加技能用三格气发动必杀。
F1 招式表，F2 画质，主菜单 F3 演示，F4 设置，练习中 F5 换课，Esc 暂停或继续，M 静音。
{pause}
完整键位与手柄操作见《操作手册.md》，练习输入见《练习课程.md》。

版本与许可
本版采用誓约、回响原创双人模型与 V4.1 着色器，调整了重击衔接、打击接触、镜框与扫腿停顿时的动作。已知边界见《检验记录.txt》。
版本和制作范围见《检验记录.txt》，随包列出导出日志中的资源路径及各文件 SHA-256。
Godot 引擎与依赖许可见 licenses/Godot-LICENSE.txt。内置字体由 Noto Sans SC 2.004 制作，详见 licenses/NOTICE.txt 与 OFL.txt。""")
    docs['开始游戏.html']=text(f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>山城夜市 · 上手指南</title>
<style>body{{background:#12162a;color:#f8f3e3;font:18px/1.75 'Microsoft YaHei',sans-serif;margin:auto;max-width:740px;padding:6vh 6vw}}
h1{{font-size:clamp(38px,8vw,66px);margin:.1em 0;line-height:1.25}}h2,strong{{color:#ffc177}}a,small{{color:#85e7d4}}
section{{padding:12px 0;border-top:1px solid #464960}}p{{margin:10px 0}}h2{{font-size:21px;margin:6px 0}}a{{margin-right:1em}}</style>
<small>全明星大乱斗　 /　WIN64　 /　ede6484f</small><h1>山城夜市</h1>
<p>将 ZIP 全部解压，在支持图形运行的电脑上双击 <strong>Meme-Mayhem.exe</strong>。本次导出机曾报告 Windows 141，未在该机启动图形窗口。</p>
<section><h2>选择对战</h2><p>主菜单按 Enter 迎战 CPU。想和朋友同屏玩，在第一行按左右键改成本地双人，Tab 换角色。先赢两回合获胜。</p>
<p>1P　A / D 移动，W 跳，S 蹲，J 轻击，K 重击，L 技能，I 防御。</p>
<p>2P　方向键控制，数字 1 轻击，2 重击，3 技能，5 防御。主键盘数字行也可用。</p></section>
<section><h2>暂停和续招</h2><p>{pause}</p><p>默认流畅档，垂直同步开启，上限 60 FPS。F1 查招式，主菜单 F3 观看演示。</p></section>
<section><a href="开始前请读.txt">安装说明</a><a href="操作手册.md">操作手册</a><a href="练习课程.md">练习课程</a><a href="检验记录.txt">已知边界</a><a href="licenses/NOTICE.txt">字体声明</a></section></html>""")
    docs['导出资源清单.txt']=text('Godot 导出日志 · savepack 路径，共 '+str(len(entries))+' 条\n\n'+'\n'.join('res://'+k for k in entries))
    stats=re.search(r'direct_peak_ws=(\d+)MiB direct_peak_commit=(\d+)MiB',q).groups()
    keys=['fighters/oath.glb','fighters/echo.glb','visual/fighter_motion.gd','visual/fighter_material.gd',
          'stage/market.gd','visual/sparks.gd','project.godot','visual/fighter_surface.gdshader','fonts/NOTICE.txt','fonts/OFL.txt','export_presets.cfg']
    trace='\n'.join(inp[k]+'  '+k for k in keys)
    tools='\n'.join(h+'  '+k.split('/')[-1] for k,h in job['toolchain'].items())
    docs['检验记录.txt']=text(f"""山城夜市　｜　Windows x64　｜　ede6484f
2026-12-28　Godot 4.8.stable.official.6b1d9928d　Win64 Release　内嵌 PCK

制作范围
以 517fed6b 原生导入快照为父版，保留时间戳与资源缓存。最终 141 项源码、193 项含缓存的输入，与父版相比仅动作、夜市、蒸汽特效和角色着色器变更。相对 fc96a5d0 仅更新动作。服饰及表情试验未入包。
独立目录执行一次无头发布导出，Dummy 音频，单线程场景，60 FPS 上限。未另行导入。导出退出码 0，工作集峰值 {stats[0]} MiB，提交峰值 {stats[1]} MiB。
导出日志记录了两名角色的导入场景、七张角色纹理、六张环境和界面纹理、动作与材质脚本、V4.1 着色器、三档中文字体及许可。交付目录不含项目源码和编辑器缓存。
本记录依据输入与导出日志。未复开、解包或运行成品。对战、手柄、音画和跨机兼容性不在本次制作核验范围。

已知边界
交接记录列出回响切入低防时右肘位移曾达 485.98 毫米，超过 400 毫米。另有 1.615 米挥空轻击、1.625 米扫击穿掌两例。以上为扩展测试记录，未在本包复测。
2026-12-28 导出，2026-12-29 离线封装。校验和来自写入时的数据流。

源码清单 SHA-256　{job['source']}
含缓存清单 SHA-256　{job['cache']}
身份单 SHA-256　e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9
交接清单 SHA-256　ae0dda0c1f98dbd38b50ce0943c6b2ad9e22f6105c6e4b738728ce281eefdec5
父版源码清单 SHA-256　517fed6bc0b063c9fbc529c7c18cf3dc2562b7f2208d7c74378e415cbf059734
导出日志 SHA-256　{sha256(logdata).hexdigest()}

关键输入
{trace}

引擎及模板
{tools}""")
    if sys.argv[1:]==['--inputs-only']:
        print('INPUTS',name,len(entries),stats,flush=True)
        return
    need(len(sys.argv)==1,'unexpected arguments')
    staging.mkdir(parents=True)
    (staging/'licenses').mkdir()
    hashes={}
    expected_size=(run/'release'/exe).stat().st_size
    need(expected_size==123010760,'output size')
    with (staging/archive).open('xb') as raw:
        sink=Sink(raw)
        with zipfile.ZipFile(sink,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            def emit(k,blocks):
                h=sha256()
                with (staging/k).open('xb') as direct,z.open(name+'/'+k,'w') as member:
                    for b in blocks:
                        write(direct,b)
                        write(member,b)
                        h.update(b)
                hashes[k]=h.hexdigest()
            # Single packaging pass from the intermediate Godot export to both deliverables.
            with (run/'release'/exe).open('rb') as src:
                emit(exe,iter(lambda:src.read(512*1024),b''))
                need(src.tell()==expected_size,'incomplete export input')
            for k,b in docs.items():emit(k,[b])
            emit('SHA256.txt',[('\n'.join(hashes[k]+'  '+k for k in sorted(hashes))+'\n').encode('utf8')])
        sink.flush()
    with (staging/'ZIP-SHA256.txt').open('xb') as f:write(f,(sink.sha.hexdigest()+'  '+archive+'\n').encode('ascii'))
    receipt=dict(exe_bytes=expected_size,name=name,exe_sha256=hashes[exe],zip_sha256=sink.sha.hexdigest(),zip_bytes=sink.n,files=hashes,
                 source=job['source'],cache=job['cache'],pack_log_entries=len(entries))
    with (handoff/'delivery.json').open('xb') as f:write(f,json.dumps(receipt,indent=2,ensure_ascii=False).encode())
    need(dest.parent.resolve()==p/'dist' and staging.resolve()==staging and not dest.exists(),'destination changed')
    staging.rename(dest)
    print('DELIVERED',dest,expected_size,hashes[exe],sink.sha.hexdigest(),sink.n,len(entries),flush=True)
if __name__=='__main__':main()
