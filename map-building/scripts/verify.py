"""Read-only check: rebuild known parts of AldermereNorth (paths, the three simple houses, the wall's east edge) and compare
with the live map. Needs Claude Control on. Expect zero mismatches."""
import sys; sys.path.insert(0, r"C:\Users\Ryan\.claude\skills\map-building\scripts")
import mapio, paths, buildings, cliffs
M="AldermereNorth"
st=mapio.read(M,26,0,48,58,["Background","Layer 1","Layer 2","Foreground"])
assert mapio.diff_ops(M,st,mapio.clone(st))==[]; print("diff of identical state: 0 ops")
# the builders make plain tiles; compare without the variant suffix live reads carry (grass '@vN')
st={L:({k:[t.split("@v")[0] for t in v] for k,v in d.items()} if L!="_box" else d) for L,d in st.items()}
# paths
PIECES={75,87,89,81,61,80,82,73,94,86,88,72,74}
STEPS=("Tileset2:347","Tileset2:348","Tileset2:349","Castle_Exerior_001:27")   # opaque steps on a path: the editor drops the path piece under them
Q={k for k,v in st["Background"].items() if k[0]>=37 and ((v[0].startswith("Exterior:") and int(v[0].split(":")[1]) in PIECES) or v[0] in STEPS)}
virtual={(36,y) for y in (38,39,40,54,55,56)}|{(35,y) for y in (38,39,40,54,55,56)}|{(x,36) for x in (42,43,44)}|{(x,37) for x in (52,53,54,65,66,67)}|{(x,52) for x in (46,47,48,60,61,62,63)}
RYAN={(70,44),(70,45),(70,48),(70,49)}   # Ryan re-cornered these by hand (kept on purpose)
t=paths.tiles(Q,virtual); bad=[k for k,v in t.items() if k not in RYAN and st["Background"][k][0]!=v[0] and st["Background"][k][0] not in STEPS]
print("path cells",len(Q),"mismatches",bad)
# buildings
want={}
for parts,_ in (buildings.stone_house(40,30,7,'red',door=3,wins=(1,5),dormers=(1,5),chimney=5),
                buildings.timber_house(51,30,6,'red',door=2,wins=(1,4),posts=(3,),chimney=1),
                buildings.timber_house(44,45,6,'teal',door=3,wins=(1,4),posts=(2,))):
    for L,cells in parts.items():
        if L not in st: continue   # AldermereNorth's houses predate the side-shadow overlay
        for k,v in cells.items(): want.setdefault((L,k),[]).extend(v)
bad=[(L,k,v,st[L].get(k)) for (L,k),v in want.items() if L!="Background" and st[L].get(k)!=v]
bad+= [(L,k,v,st[L].get(k)) for (L,k),v in want.items() if L=="Background" and st[L].get(k,[])[-len(v):]!=v and not set(v)<=set(st[L].get(k,[]))]
print("building cells",len(want),"mismatches",bad[:5])
# cliffs: the wall's east side
up,lo=cliffs.autotile({(x,y) for y in range(9,19) for x in range(20,{9:29,10:30,11:30,12:30,13:31,14:31,15:31,16:30,17:30,18:30}[y]+1)}|{(x,y) for y in range(0,9) for x in range(20,29 if y==8 else 32)}|{(x,y) for y in range(19,22) for x in range(20,30) if y<= {28:19,29:19}.get(x,21 if x<25 else 20)})
win=lambda x,y: 28<=x<=31 and 9<=y<=17
bad=[(k,v) for k,v in cliffs.to_tiles(up).items() if win(*k) and st["Layer 2"].get(k)!=v]
print("cliff edge cells checked",sum(1 for k in up if win(*k)),"mismatches",bad)
print("corner over face in plan:",cliffs.corner_over_face(up,lo))

for rows in ([38,39,40],[54,55,56]):
    b,c=paths.road_junction(Q,36,rows)
    ok=all(st["Background"][k][0]==v[0] for k,v in b.items())   # caps: Ryan trims rocks by hand
    print("road junction rows",rows,"matches" if ok else "MISMATCH")

# Ryan's favourite: the teal tall-gable house on AldermereCenter (x 54-64, rows 37-46)
parts,door=buildings.tall_gable_house(54,37,3,3,kind="teal")
st2=mapio.read("AldermereCenter",53,36,13,13,["Foreground","Layer 1"])
st2={L:({k:[t.split("@v")[0] for t in v] for k,v in d.items()} if L!="_box" else d) for L,d in st2.items()}
bad=[(L,k) for L in ("Foreground","Layer 1") for k,v in parts[L].items() if (st2[L].get(k) or [None])[-1]!=v[-1]]
print("tall-gable house (AldermereCenter) mismatches",bad)
