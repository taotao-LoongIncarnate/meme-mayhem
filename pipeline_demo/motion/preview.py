"""Assemble the Blender renders into a half-speed, endlessly looping GIF."""
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
frames = here/'.frames'/'final'
keys = [1,8,10,12,14,*range(16,27),*range(30,41),*range(42,59,2)]
images = [Image.open(frames/f'{n:03}.png').convert('RGB') for n in keys]
# One shared palette prevents frame-to-frame changes of the floor gradient.
samples = Image.new('RGB',(180*6,150*6))
for i,im in enumerate(images):
    samples.paste(im.resize((180,150)), (i%6*180, i//6*150))
palette = samples.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
images = [im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
times = [10*round((f-1)*100/30) for f in keys+[61]]
delay = [b-a for a,b in zip(times,times[1:])]
path = here/'Relay_Straight_R.gif'
images[0].save(path, save_all=True, append_images=images[1:], duration=delay,
               loop=0, optimize=False,disposal=1)
with Image.open(path) as check:
    assert check.n_frames == len(keys) and check.info['loop'] == 0
    duration = 0
    for i in range(check.n_frames):
        check.seek(i)
        check.load()
        duration += check.info['duration']
    assert duration == 2000
    print(path,check.n_frames,check.size,duration,'ms')
