"""Small static diagnostics. Use original cameras and poses only, no engine runs."""
from eight_review import *
def render(src,q,x,y,w,h,mag=1,markers=None):
    vr=src.pose(q)
    pr,err=projector(q)
    rect=(round(x*mag-w/2),round(y*mag-h/2),w,h)
    def zoom(v):
        p=pr(v);p[:,:2]*=mag
        return p
    tile,z,ids=raster(src,vr,zoom,rect)
    if markers:
        pts=np.asarray(markers["uv"])
        visible=set(markers["front"])
        pen=ImageDraw.Draw(tile)
        for state,ink in ((False,"#fe62ee"),(True,"#2fffba")):
            for i,xy in enumerate(pts):
                if (i in visible)!=state:continue
                a,b=xy*mag-np.array(rect[:2])
                pen.ellipse((a-1,b-1,a+1,b+1),fill=ink)
    return tile,rect,err

def center(q):
    return np.array([q[k]["j"]["head"][3:]for k in ("echo","oath")]).mean(0)+np.array([0,35])

def pressure(src):
    data=json.loads((HERE/"eight_52d97713_pressure.json").read_bytes())["steps"]
    wh=(1176,718)
    pic=Image.new("RGB",wh,"white")
    pen=ImageDraw.Draw(pic)
    ink="#17314e"
    pen.text((9,6),"52d97713   /   lean   /   860 mm   /   Oath left glove and Echo far garment    |    recorded 1280 x 720 camera",font=font,fill=ink)
    ultimate=max((211,212,213,214,223,224,225,226),key=lambda n:data["eighth_"+str(n)]["measure"]["crossings"])
    items={}
    for seat in (0,1):
        q=two("lean",ultimate)[0][seat]
        tile,rect,err=render(src,q,*center(q),576,242)
        pen.text((8+seat*588,31),f"Seat {seat}   /   tick {ultimate}   /   1x   /   no annotations",font=font,fill=ink)
        pic.paste(tile,(6+seat*588,53))
        items[f"1x_{seat}"]={"step":ultimate,"rect":rect,"error":err}
    pen.text((8,307),"Seat 0    /    2x detail    /    magenta = hidden samples (X-ray)    /    mint = frontmost samples    /    counts are crossing pairs",font=font,fill=ink)
    for n,t in enumerate((211,212,213,214,223,224,225,226)):
        q=two("lean",t)[0][0]
        rec=data["eighth_"+str(t)]
        mask=rec["markers"][0]
        pts=np.asarray(mask["uv"])
        c=(pts.max(0)+pts.min(0))/2 if len(pts)else np.array(q["oath"]["j"]["glove.L"][3:])
        tile,rect,err=render(src,q,*c,286,153,2,mask)
        x=4+n%4*294;y=337+(n//4)*188
        a=rec["measure"]
        pen.text((x+3,y),f"{t}   /   {a['crossings']} pairs    /   {len(mask['front'])} visible points",font=font,fill=ink)
        pic.paste(tile,(x,y+21))
        items[str(t)]={"rect_x2":rect,"camera_error_px":err}
        print("pressure",t,flush=True)
    pic.save(HERE/"eight_52d97713_pressure.png")
    out("eight_52d97713_pressure_chart.json",items)

def board(src,items,stem,w,h):
    chart=Image.new("RGB",((w+8)*2,(h+31)*(len(items)//2)),"white")
    pen=ImageDraw.Draw(chart)
    rows=[]
    for j,(ver,lane,t,s)in enumerate(items):
        q,meta=two(lane,t,ver);q=q[s]
        mid=center(q)
        tile,rect,res=render(src,q,*mid,w,h)
        x=4+(j%2)*(w+8);y=1+(j//2)*(h+31)
        label=f"{codes[ver][:8]}   /   {lane}   /   {t}   /   seat {s}   /   {q['oath']['state']} - {q['echo']['state']}"
        pen.text((x+2,y+1),label,font=font,fill="#203554")
        chart.paste(tile,(x,y+22))
        rows.append({"file":meta[s],"label":label,"camera_crop_1x":rect,"projection_error":res})
        print(label,flush=True)
        if j%2:chart.save(HERE/("eight_52d97713_"+stem+".png"))
    out("eight_52d97713_"+stem+"_chart.json",rows)
if __name__=="__main__":
    src=Source()
    for mode in sys.argv[1:]:
        if mode=="pressure":pressure(src)
        if mode=="wall":
            items=[(v,"backnext",t,0)for t in (203,204)for v in ("sixth","eighth")]
            items.extend([("eighth",lane,t,s)for lane,t in (("guardnext",226),("ducknext",195),("walknext",226))for s in (0,1)])
            board(src,items,"transitions",488,264)
        if mode=="hit":
            items=[("eighth",lane,t,s)for lane,t in (("lightnext",200),("lightnext",211),("lightnext",216),("lightnext",217),("jabnext",222),("sweepnext",224))for s in (0,1)]
            board(src,items,"hits",452,238)
        if mode=="tail":
            items=[("eighth","sweepnext",t,0)for t in (204,212,216,221,223,224,225,226)]
            board(src,items,"sweep",442,264)
