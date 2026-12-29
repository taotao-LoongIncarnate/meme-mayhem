"""Paired shoulder views. Left is true colour-coded camera crop; middle shows all seams, right visible seams."""
from strike5414_cross import *
colors={"metal_upper":"#ED33E7","metal_twill":"#0DFFB1","glove_hand":"#FFF227"}
def panel(src):
    frames=[("wall_0_0",31),("wall_0_0",32),("light_0_31",2),("light_0_31",5),("throw_0_40",10)]
    scale=2
    w,h=326,206
    board=Image.new("RGB",((w+8)*3,len(frames)*(h+29)+62),"white")
    title=ImageDraw.Draw(board)
    title.text((5,5),"5414d48c    |    2x recorded camera    |    magenta = upper arm    /    green = fabric    /    yellow = opposing hand",fill="#243f58",font=font)
    for i,lbl in enumerate(["Material IDs","All transverse seams (X-ray)","Visible samples (depth-tested)"]):
        title.text((5+i*(w+8),31),lbl,fill="#243f58",font=font)
    outdata={}
    for row,(lane,n) in enumerate(frames):
        q=read(lane,n);vr=src.pose(q)
        pr,er=projector(q)
        vol=volumes(src,vr)
        pairs={}
        for tag in colors:
            x,y=tag.split("_")
            c=crossing(vol[x],vol[y])
            if len(c):pairs[tag]=c
        marks={}
        stats=visibility(pairs,src,vr,pr,marks)
        allxy=np.concatenate([t for t,seen in marks.values()])
        center=(allxy.min(0)+allxy.max(0))*.5
        center=np.round(center)
        rect=(int(scale*center[0]-w/2),int(scale*center[1]-h/2),w,h)
        def zoom(v):
            q=pr(v)
            q[:,:2]*=scale
            return q
        tile,zbuf,idbuf=raster(src,vr,zoom,rect)
        y=56+row*(h+29)
        title.text((5,y),lane+"     /    f"+str(n),fill="#253753",font=font)
        for col in (0,1,2):
            p=tile.copy()
            draw=ImageDraw.Draw(p)
            if col:
                for tag,(xy,seen)in marks.items():
                    xy=xy if col==1 else xy[seen]
                    for x0,y0 in (xy*scale-np.array(rect[:2])):
                        draw.ellipse((x0-1,y0-1,x0+1,y0+1),fill=colors[tag])
            board.paste(p,(4+col*(w+8),y+20))
        label=lane+"-"+str(n)
        outdata[label]={"seams":stats,"camera_crop_x2":rect,"projection_error_px":er}
        print(label,{k:[round(x,2)for x in v["front_span_px"]]for k,v in stats.items()})
        board.save(HERE/"strike5414_visible.png")
    out("strike5414_visible.json",outdata)

if __name__=="__main__":panel(Source())
