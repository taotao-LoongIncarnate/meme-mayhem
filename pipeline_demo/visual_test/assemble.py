"""Assemble unmodified Godot frames with a shared palette and variable holds."""
from pathlib import Path
from PIL import Image
import json

root = Path(__file__).resolve().parent
files = [root/'.capture'/f'{n:03}.png' for n in range(111)]
imgs = [Image.open(path).convert('RGB') for path in files]
assert all(im.size==imgs[0].size for im in imgs)
atlas = Image.new("RGB",(1000, 56*12))
for i,im in enumerate(imgs):
    atlas.paste(im.resize((100,56)),(i%10*100,i//10*56))
palette = atlas.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
frames = [im.quantize(palette=palette,dither=Image.Dither.NONE) for im in imgs]
# Each sample is two 60 Hz physics ticks. Display at 2/3 speed with chapter holds.
delay = [50]*len(frames)
for n in (0,15,36,58,80): delay[n] += 150
for n in (14,35,57,79,110): delay[n] += 180
dest=root/'proof'/'sparring.gif'
frames[0].save(dest, save_all=True, append_images=frames[1:], duration=delay, loop=0, optimize=False, disposal=1)
with Image.open(dest) as check:
    duration = 0
    assert check.info['loop']==0
    for j in range(check.n_frames):
        check.seek(j)
        check.load()
        duration += check.info['duration']
    assert duration == sum(delay)
    print('frames',check.n_frames,'duration_ms',duration,'resolution',check.size,'bytes',dest.stat().st_size)
