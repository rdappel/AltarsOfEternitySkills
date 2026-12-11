import sys, json, copy; sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio
M="AldermereCenter"
st=mapio.read(M,0,0,80,60); st.pop("_box")
assert [l["name"] for l in mapio.ec("map.describe",f"map={M}")["layers"]]==["Merchant","Background","Background-Overlay","Layer 1","Layer 2"]
before={"Background":st["Merchant"],"Layer 1":st["Background"],"Layer 2":st["Layer 1"],"Foreground":st["Layer 2"]}
before=copy.deepcopy(before)
B="Buildings_Exterior_001:"
def is_ground(t,prev):
    t,prev=mapio.base(t),mapio.base(prev or "")          # read tiles carry @vN (variant) / @dx,dy (nudge)
    if t in ("Exterior:0","Exterior:1","Castle_Exerior_001:27") or t.startswith("Cobblestone"): return True
    if t in (B+"45",B+"43"): return not prev.startswith("Buildings_")   # shadow on a wall stays with the wall
    return False
CANOPY={f"Tileset2:{i}" for i in range(8,16)} | {f"Exterior:{i}" for i in (107,108,110,111,112,113,114,115,116,118,119)}
EDGES={f"Exterior:{i}" for i in list(range(6,17))+[45,46]}
new={L:{} for L in before}
def add(L,k,ts):
    if ts: new[L].setdefault(k,[]).extend(ts)
for k,v in before["Background"].items(): add("Background",k,v)            # old Merchant: ground
for k,v in before["Foreground"].items(): add("Foreground",k,v)            # old Layer 2: market awning
for k,v in before["Layer 1"].items():                                       # old Background: split
    g,w,e,f=[],[],[],[]
    for i,t in enumerate(v):
        prev=v[i-1] if i else None
        if is_ground(t,prev): g.append(t)
        elif mapio.base(t) in CANOPY: f.append(t)
        elif mapio.base(t) in EDGES: e.append(t)
        else: w.append(t)
    add("Background",k,g); add("Layer 1",k,w); add("Layer 2",k,e); add("Foreground",k,f)
for k,v in before["Layer 2"].items():                                       # old Layer 1: roofs, canopies, cliff tops
    r=[t for t in v if t.startswith("Buildings_") or mapio.base(t) in CANOPY]; c=[t for t in v if t not in r]
    add("Foreground",k,r); add("Layer 2",k,c)
# a cell whose ground ends up empty under a moved tile keeps grass
renames=[("Layer 2","Foreground"),("Layer 1","Layer 2"),("Background","Layer 1"),("Merchant","Background")]
pre=[{"op":"layer.rename","args":{"map":M,"layer":a,"name":b}} for a,b in renames]
live_names={b:a for a,b in renames}                    # planned name -> today's name (an added layer: None)
print("renames",len(renames),"tile ops",len(mapio.diff_ops(M,before,new)))
for L in new: print(L,len(before[L]),"->",len(new[L]))
if "--go" in sys.argv:
    # renames + tile diff in one atomic batch, with the ledger and last-moment checks; variants/nudges kept.
    # Then render the whole map at scale 1 (same layers as a before render) and compare the PNGs pixel by pixel.
    print(mapio.safe_batch(M,before,new,pre=pre,live_names=live_names))
    mapio.render(M,r"C:\Users\Ryan\AppData\Local\Temp\KE.Editor\ClaudeRenders\center-after.png",scale=0.5,coords=True)
    for L in new: mapio.render(M,rf"C:\Users\Ryan\AppData\Local\Temp\KE.Editor\ClaudeRenders\center-after-{L}.png",scale=0.35,layers=[L])
