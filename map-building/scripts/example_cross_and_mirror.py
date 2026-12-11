import sys; sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio, buildings as bd
M="AldermereCenter"; B="Buildings_Exterior_001:"
LAY=["Background","Background-Overlay","Layer 1","Foreground"]
st=mapio.read(M,6,20,62,36,LAY); plan=mapio.clone(st)
print("ryan edits:",sorted(mapio.ryan_edits(M,st)))
# 0. clear my roof-tile experiments in the teal tag
for L in ("Foreground","Layer 1"):
    for k in [k for k in plan[L] if 53<=k[0]<=65 and 36<=k[1]<=49]: plan[L].pop(k)
def put(parts):
    for L,cells in parts.items():
        for k,v in cells.items():
            plan.setdefault(L,{})
            if L in ("Background","Background-Overlay"): plan[L][k]=plan[L].get(k,["Exterior:0"] if L=="Background" else [])+v
            else:
                assert not plan[L].get(k),(L,k,plan[L][k]); plan[L][k]=v
def shadows(cells_by_layer, x0, W):
    occ={}
    for L in ("Layer 1","Foreground"):
        for (x,y) in cells_by_layer.get(L,{}): occ.setdefault(x,set()).add(y)
    walk={k for k in cells_by_layer.get("Layer 1",{})}
    out={"Background":{},"Background-Overlay":{}}
    bottom={x:max(ys) for x,ys in occ.items()}
    for x,b in bottom.items(): out["Background"][(x,b+1)]=[B+"45"]
    xr=max(bottom)
    for (x,y) in walk:
        if x==xr: out["Background-Overlay"][(x+1,y)]=[B+"43@0,6"]
    for x in sorted(bottom):          # a front that comes further forward than the section to its right
        if x+1 in bottom and bottom[x]>bottom[x+1]:
            for y in range(bottom[x+1]+1,bottom[x]+1): out["Background-Overlay"][(x+1,y)]=[B+"43@0,6"]
    return out
# 1. "another house" (red, tag x 8-17 rows 44-51): Ryan's tall-gable house flipped, so its wing is on the right and
#    the gable/wing corner uses the right-side pieces (34+82+83) we hadn't used
src=mapio.read(M,55,23,8,10,["Layer 1","Foreground"]); src.pop("_box")
dx,dy=9-55,43-23
red={L:{(x+dx,y+dy):v for (x,y),v in c.items()} for L,c in src.items()}
red=bd.mirror_building(red,9,8)
put(red); put(shadows(red,9,8))
# 2. "house here" (teal, tag x 53-65 rows 38-48): the full cross block (front ridge with small side gables 46/54,
#    50/58, braces 62/63/64 and the raised top 40) over an 11-wide roof; the gable section comes a row forward
x0,y0,W=54,40,11
t={"Foreground":{},"Layer 1":{}}
F=t["Foreground"]; L1=t["Layer 1"]
roof=((0,1,2),(8,9,7),(16,17,15))
for j in range(3):
    for i in range(W):
        F[(x0+i,y0+j)]=[B+str(roof[j][0] if i==0 else roof[j][2] if i==W-1 else roof[j][1])]
cx=x0+3                                    # cross block x 57-61
F[(cx+2,y0-1)]=[B+"40"]
for i,(a,b) in enumerate(((46,54),(47,55),(48,56),(49,57),(50,58))):
    F[(cx+i,y0)]=F[(cx+i,y0)]+[B+str(a)]; F[(cx+i,y0+1)]=F[(cx+i,y0+1)]+[B+str(b)]
for i,(w,p) in enumerate(((178,None),(179,62),(179,63),(179,64),(180,None))):
    F[(cx+i,y0+2)]=[B+str(w)]+([B+str(p)] if p else [])
for i,v in enumerate(([178],[179,137,138],[179],[179,137,138],[180])): F[(cx+i,y0+3)]=[B+str(n) for n in v]
for i,v in enumerate((186,187,187,187,188)): L1[(cx+i,y0+4)]=[B+str(v)]
for i,v in enumerate((194,195,106,195,196)): L1[(cx+i,y0+5)]=[B+str(v)]
for i,v in enumerate((59,60,114,60,61)):     L1[(cx+i,y0+6)]=[B+str(v)]
for side in (range(x0,cx),range(cx+5,x0+W)):     # stone wings, walls rows 43-45
    xs=list(side)
    for n,x in enumerate(xs):
        e=51 if n==0 else 53 if n==len(xs)-1 else 52; f=59 if n==0 else 61 if n==len(xs)-1 else 60
        F[(x,y0+3)]=[B+str(e)]; L1[(x,y0+4)]=[B+str(e)]; L1[(x,y0+5)]=[B+str(f)]
        if n==1: F[(x,y0+3)].append(B+"66"); L1[(x,y0+4)].append(B+"73"); L1[(x,y0+5)].append(B+"78")
F[(x0+1,y0)]=F[(x0+1,y0)]+[B+"36"]         # chimney (Ryan's 36)
t=bd.recolor(t,"teal")
put(t); put(shadows(t,x0,W))
if "--go" in sys.argv:
    print(mapio.safe_batch(M,st,plan))
    mapio.render(M,r"C:\Users\Ryan\AppData\Local\Temp\KE.Editor\ClaudeRenders\teal-cross.png",51,36,17,14,scale=2,coords=True)
    mapio.render(M,r"C:\Users\Ryan\AppData\Local\Temp\KE.Editor\ClaudeRenders\red-mirror.png",6,40,14,16,scale=2,coords=True)
