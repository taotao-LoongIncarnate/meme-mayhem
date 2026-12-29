"""Stage exactly one local Heroes release and publish to a new directory only."""
from pathlib import Path
import sys,os,json,shutil,re,zipfile,datetime,hashlib,struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
import preflight as f
from heroes import SOURCE,TARGET,PIN
from audit import unpack
def read(p):return json.loads(p.read_text(encoding='utf8'))
def text(p,s):p.write_text(s.rstrip()+'\n',encoding='utf-8-sig',newline='\r\n')
def check_file(p):
    raw=p.read_bytes()
    for marker in ['.codex/worktrees','C:/Users/','C:\\Users\\','next_fighters','source02/game','res://tests/','training/verify.gd']:
        for encoding in ('utf8','utf-16-le'):
            assert marker.encode(encoding) not in raw,(marker,p.name)
def sums(folder):
    return {p.relative_to(folder).as_posix():f.digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
def main():
    base=Path(sys.argv[1]).resolve(strict=True)
    audit=(base/sys.argv[2]).resolve(strict=True)
    assert base.parent==f.here/'runs' and audit.parent==base
    manifest=f.files(SOURCE)
    assert manifest==f.files(base/'snapshot') and len(manifest)==141 and f.fid(manifest)==TARGET
    assert PIN.items()<=manifest.items()
    name='Meme-Mayhem-Heroes-'+TARGET[:8]
    out=f.project/'dist'/name
    assert not out.exists() and out.parent.resolve()==f.project/'dist'
    old={p:f.digest(p) for p in out.parent.glob('Meme-Mayhem*/Meme-Mayhem.exe')}
    src=base/'snapshot'
    exe=base/'单文件 试包/Meme-Mayhem.exe'
    receipt=read(audit/'receipt.json')
    pack=read(base/'package.json')
    assert pack['source']==receipt['source']==TARGET
    digest=f.digest(exe)
    assert digest==receipt['exe_sha']==pack['sha256']
    assert receipt['probe']==f.digest(audit/'packed.gd')
    assert len(receipt['fonts'])==3 and receipt['assets']==52
    events=receipt['events']
    assert sum(s.startswith('EMBED|') and '|glyphs=633|system_fallback=false' in s for s in events)==3
    assert events.count('KOS|2')==2 and 'UI_LITERALS|533|missing=' in events
    assert events.count('RESULT|result|[2, 0]|round=2')==2 and 'REMATCH|fight|[0, 0]' in events and 'RESELECT|fight|echo|oath' in events
    checks=re.search(r'PACK_AUDIT\|checks=(\d+)\|failures=0','\n'.join(events))[1]
    assert int(checks)>=263
    auto=(base/'match/godot.log').read_text('utf8').splitlines()
    rounds=[x for x in auto if x.startswith(('ROUND ','MATCH COMPLETE'))]
    assert rounds==['ROUND 1 score [1, 0] hp 14/0','ROUND 2 score [2, 0] hp 65/0','MATCH COMPLETE [2, 0]']
    members=unpack(exe)
    assert len(members)==104
    for k in ['fonts/OFL.txt','fonts/NOTICE.txt','fonts/coverage.txt']:assert members[k]==(src/k).read_bytes()
    assert not any(k.endswith(('.py','.ps1','.log','.gd','.md','.tmp','.blend')) or k.startswith(('tests/','.godot/editor/')) for k in members)
    assert not any(b'--bench' in v or '--bench'.encode('utf-16-le') in v for v in members.values())
    # Godot's release template itself ships --benchmark and --benchmark-file.
    template=base/'engine'/f.tpl/'windows_release_x86_64.exe'
    assert f.digest(template)==f.pins[f.tpl+template.name]
    offsets=lambda p:[i.start() for i in re.finditer(b'--bench',p.read_bytes())]
    assert offsets(template)==offsets(exe)
    del members
    notices=base/'Godot-LICENSE.txt'
    if not notices.exists() and not (base/'notices').exists():
        f.execute(base,'notices',base/'engine'/f.engine,['--main-pack',exe,'--quit-after','10','--script',f.here/'engine_notice.gd','--',notices],['ENGINE_NOTICES'])
    assert notices.is_file() and 'Permission is hereby granted' in notices.read_text('utf8')
    assert read(base/'notices/check.json')['code']==0
    notes=[]
    for key,d in [('导入',base/'import'),('导出',base/'export'),('启动',base/'boot'),('自动赛',base/'match'),('挂载检查',audit/'mounted')]:
        s=read(d/'check.json')
        assert s['code']==0 and not s['issues'] and not s['missing']
        cpu=' '.join(s['metrics'])
        ws,commit=re.search(r'direct_peak_ws=(\d+)MiB direct_peak_commit=(\d+)MiB',cpu).groups()
        kernel,user,wall=map(float,re.search(r'kernel=([0-9.]+)s user=([0-9.]+)s wall=([0-9.]+)s',cpu).groups())
        notes.append(f'{key}　运行 {wall:.3f} 秒，CPU {kernel+user:.3f} 秒，峰值工作集 / 提交 {ws} / {commit} MiB')
    stage=base/('bundle-'+datetime.datetime.now().strftime('%H%M%S-%f'))
    folder=stage/name
    folder.mkdir(parents=True)
    print('STAGE',stage,flush=True)
    shutil.copyfile(exe,folder/exe.name)
    text(folder/'开始前请读.txt',f"""全明星大乱斗  /  山城夜市
双人实战基线  ·  retake02  ·  {TARGET[:8]}  ·  Windows x64

本机已出现 Windows 141 图形超时报告，原因未确定。当前只完成无头验收，请勿在该机打开图形窗口。实际画面、显示稳定性、物理手柄和扬声器仍待另行验证。

文件与启动
  请将便携 ZIP 完整解压到新目录，保留随附说明和许可。可运行图形的 Windows x64 环境使用 Meme-Mayhem.exe。引擎、角色和字体已经内嵌，无需另装 Godot 或 Blender。
  此包未做 Authenticode 签名。请先核对 SHA256.txt，不要关闭系统安全防护。
  设置只在选择保存后写入 Windows 用户数据目录。同名历史版本可能共用玩家设置，解压到新目录不会隔离偏好。若要保留原设置，退出设置页时按 Esc 取消。

双人开赛
  主菜单第一行按 ← 或 → 切成本地双人，Tab 交换角色，Enter 确认。
  1P  A / D 移动，W 跳，S 蹲，J 轻击，K 重击，L 技能，I 防御。
  2P  方向键移动跳蹲，1 轻击，2 重击，3 技能，5 防御。数字行与小键盘均可。
  先赢两局获胜。结算可重赛、交换角色再战或回到选人。
  F1 招式表，F2 画质，主菜单 F3 演示，F4 设置，Esc 暂停，M 静音。
  详细招式、气量、投拆与手柄操作见 操作手册.md，练习课程见 练习课程.md。

版本恢复
  本版以源码指纹 {TARGET[:8]} 区分。请保留原 ZIP 与校验文件。如需恢复，将原 ZIP 解压到空目录并复核哈希，不要混用其他版本的文件。""")
    text(folder/'操作手册.md',(src/'CONTROLS.md').read_text('utf-8-sig').replace('(training/README.md)','(练习课程.md)'))
    training=(src/'training/README.md').read_text('utf-8-sig')
    text(folder/'练习课程.md','# 自由练习\n\n'+training.split('## 玩家操作\n')[1].split('## 主程序接线')[0].strip())
    license_dir=folder/'licenses'
    license_dir.mkdir()
    for k in ('NOTICE.txt','OFL.txt'):shutil.copyfile(src/'fonts'/k,license_dir/k)
    shutil.copyfile(notices,license_dir/notices.name)
    text(folder/'检验记录.txt',f"""山城夜市  /  双人实战基线  /  retake02
Windows x64  ·  2026-12-27  ·  Godot 4.8.stable.official.6b1d9928d

源码清单（141 份） SHA-256  {TARGET}
单文件程序 SHA-256  {digest}
程序字节数  {exe.stat().st_size:,}
誓约 GLB  {PIN['fighters/oath.glb']}
回响 GLB  {PIN['fighters/echo.glb']}
动作  {PIN['visual/fighter_motion.gd']}
V2 材质  {manifest['visual/fighter_material.gd']}
角色表面着色器  {manifest['visual/fighter_surface.gdshader']}

本机无头验收
  程序独处一目录，从另一空工作目录启动，隔离用户数据，使用静默音频。自动赛两局均 KO，余血 14/0 和 65/0，比分 2∶0，正常退出。全程未启动图形窗口。
  同版本 Godot 挂载上述程序的内嵌 PCK，经外部探针验证 {checks} 项，0 失败。两场双人对局各 2 次 KO，重赛首局清分，换边后回响在 1P，誓约在 2P。演示确认立誓推掌命中、回响打满八击及第九击被挡。
  共 104 个 PCK 成员，加载 52 项运行资源。两套独立骨架各 45 根骨骼、7 个蒙皮表面。誓约 6 张和回响 1 张角色纹理逐一核验，含头像、材质与阴影等 6 个着色器。默认流畅，60 Hz 逻辑、60 帧上限、垂直同步配置开启。
  Noto Sans SC 2.004 子集 Quay Arena SC 三档字重，均禁用系统字体回退。每档覆盖声明的 633 个字符，运行资源中双引号字面量的 533 个可打印字符均在清单内。字体二进制逐一核对，OFL 1.1 与 NOTICE 原文已内嵌并另附。
  旧探针额外检查的“庆”不在子集内，首次报 1 项失败。该字未用于本版运行文本。改按实际字符集复验并保留此缺字记录，未来增加文案需重查字库。
  这些结果不代表显示帧率、显卡驱动、真实呈现或异机兼容性。Windows 141 问题尚未解决。

进程数据（不含排队时间）
{chr(10).join(notes)}

程序采用 Godot Engine，许可与组件声明见 licenses/Godot-LICENSE.txt。
字体来源、修改说明及许可见 licenses/NOTICE.txt 与 licenses/OFL.txt。""")
    hashes=sums(folder)
    for p in folder.rglob('*'):
        if p.is_file():check_file(p)
    text(folder/'SHA256.txt','\n'.join(v+'  '+k for k,v in hashes.items()))
    full=sums(folder)
    archive=stage/(name+'-Windows-x64.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for k in full:z.write(folder/k,name+'/'+k)
    extracted=stage/'解压 验证'
    with zipfile.ZipFile(archive) as z:
        assert z.namelist()==[name+'/'+k for k in full] and z.testzip() is None
        z.extractall(extracted)
    assert sums(extracted/name)==full
    print('ZIP',archive.name,f.digest(archive),archive.stat().st_size,flush=True)
    f.execute(stage,'zip-boot',extracted/name/exe.name,['--quit-after','10'],['QUALITY fast=true','DUEL READY stage=LanternQuay external HUD=true'])
    assert sums(extracted/name)==full and not list((stage/'zip-boot/空白 working').iterdir())
    assert (stage/'zip-boot/APPDATA/Godot/app_userdata/全明星大乱斗').is_dir()
    archive.rename(folder/archive.name)
    zip_hash=f.digest(folder/archive.name)
    text(folder/'ZIP-SHA256.txt',zip_hash+'  '+archive.name)
    delivered=sums(folder)
    assert all(f.digest(p)==h for p,h in old.items())
    assert f.files(SOURCE)==manifest and f.files(src)==manifest and digest==delivered[exe.name]
    if out.exists():raise FileExistsError(out)
    folder.rename(out)
    assert sums(out)==delivered and all(f.digest(p)==h for p,h in old.items())
    f.save(stage/'delivered.json',delivered)
    print('RELEASED',out,delivered,flush=True)
if __name__=='__main__':main()
