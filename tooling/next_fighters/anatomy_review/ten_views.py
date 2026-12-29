"""Actual projected pose comparisons only. No game or motion playback."""
from ten_review import *
PAIRS={
    "contact":([(LIGHT,n)for n in (200,207,211,216,217)],(430,200,429,257)),
    "sweep":([(SWEEP,n)for n in (204,212,214,224,226)],(453,205,438,418)),
    "entry":([(PLEDGE,185),(PLEDGE,186),(RUSH,186),(PLEDGE,187),(RUSH,187)],(437,157,420,291)),
    "heavy":([(PLEDGE,190),(PLEDGE,193),(PLEDGE,203),(RUSH,195),(RUSH,203)],(417,134,453,336))}
IDS=[(LIGHT,n)for n in (200,211,216,217)]+[(SWEEP,n)for n in (204,212,214,216)]
TITLES={"contact":"Light > block > guard","sweep":"Sweep and recovery","entry":"Heavy > vow or rush","heavy":"Vow crest & rush hit"}
def run():
    src=Source();src.verify(both(PLEDGE,186)[0][0])
    pics={};ink="#193752"
    for label,(rows,(_,_,w,h)) in PAIRS.items():
        chart=Image.new("RGB",(2*(w+10)+6,44+len(rows)*(h+31)),"white")
        ImageDraw.Draw(chart).text((7,6),"61156fb1    /    "+TITLES[label]+"    /    1280 x 720 source, seat 0 and seat 1 at 1:1",fill=ink,font=font)
        pics[label]=chart
    prior=json.loads((HERE/"eight_52d97713_digits.json").read_bytes())["data"]
    graphic=Image.new("RGB",(4*339,2*338+50),"white")
    pen=ImageDraw.Draw(graphic)
    pen.text((5,3),"61156fb1   /   Oath vs Echo   /   seat 0   /   doubled original pixels   /   fully enclosed Echo hand islands, 52d97713 > new",font=font,fill=ink)
    record={"motion":CANDIDATE,"units":"1280 x 720, 8-neighbour isolated components, all boundary pixels must be the left glove. Hand includes five nails.",
            "observed":{}}
    rect0=(300,55,680,600)
    for lane in (LIGHT,SWEEP,PLEDGE,RUSH):
        for n in series10[lane]:
            poses,meta=both(lane,n)
            name=f"{lane}_{n}"
            sample=record["observed"][name]={"files":meta,"seats":[]}
            for s,q in enumerate(poses):
                vr=src.pose(q);proj,err=projector(q)
                image,z,ids=raster(src,vr,proj,rect0)
                def crop(r):
                    x,y,w,h=r
                    if s:x=1280-x-w
                    a=x-rect0[0];b=y-rect0[1]
                    require(a>=0 and b>=0 and a+w<=image.width and b+h<=image.height,"crop out of bounds")
                    return image.crop((a,b,a+w,b+h)),[x,y,w,h]
                result=classify(src,ids,rect0)
                result.update({"camera_error_px":err,"thumbs":{}})
                sample["seats"].append(result)
                if name in prior:
                    result["prior_isolated_px"]=prior[name]["seats"][s]["isolated_px"]
                if (lane,n) in IDS and not s:
                    center=np.array([q["echo"]["j"]["hand.R"][3:],q["oath"]["j"]["glove.L"][3:]]).mean(0)
                    tile,r=crop((round(center[0])-82,round(center[1])-75,164,150))
                    result["thumbs"]["fingers"]=r
                    j=IDS.index((lane,n));x,y=5+339*(j%4),35+338*(j//4)
                    pen.text((x,y),f"{lane}  {n}    /   {result['prior_isolated_px']} > {result['isolated_px']} px    /   freeze {q['freeze']}",font=font,fill=ink)
                    graphic.paste(tile.resize((328,300),Image.Resampling.NEAREST),(x,y+22))
                for k,(rows,rect)in PAIRS.items():
                    if (lane,n)not in rows:continue
                    chart=pics[k]
                    tile,r=crop(rect)
                    result["thumbs"][k]=r
                    x=7+s*(tile.width+10);y=37+rows.index((lane,n))*(tile.height+31)
                    actor=q["oath"];echo=q["echo"]
                    title=f"{n}   seat {s}    {actor['state']} {actor['frame']} / {echo['state']} {echo['frame']}    HP {echo['hp']}   freeze {q['freeze']}"
                    ImageDraw.Draw(chart).text((x,y),title,font=font,fill=ink)
                    chart.paste(tile,(x,y+21))
                    if (lane,n)==rows[-1]and s:chart.save(HERE/f"ten_61156fb1_{k}.png")
            print(name,[(z["isolated_px"],z["hand_visible_px"])for z in sample["seats"]],flush=True)
        if lane==SWEEP:graphic.save(HERE/"ten_61156fb1_digits.png")
        out("ten_61156fb1_images.json",record)
if __name__=="__main__":run()
