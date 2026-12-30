"""Back accessories for the Marmot08 rig. Coordinates in mm, +X toward the nose."""
from pathlib import Path
from mathutils import Vector
asset='Backs'
origin=Vector((-.014,0,.383))
helpers=Path(__file__).resolve().parents[1]/'wearable.py'
exec(compile(helpers.read_text(),str(helpers),'exec'))

def rounded(c,p,size,k=.36,rot=None):
    def q(t):return math.copysign(abs(t)**k,t)
    R=rot if rot is not None else Matrix.Identity(3)
    x,y,z=size
    grid(c,[[V(p)+R@V((x*q(cos(a))*q(cos(t)),y*q(cos(a))*q(sin(t)),z*q(sin(a)))) for t in ring(32)]
            for a in [pi*(j/16-.5) for j in range(17)]])

def straps(c=24):
    for d in (-1,1):
        tube(c,[(93,d*49,18),(118,d*70,-1),(112,d*112,-28),(64,d*143,-58),
                (-25,d*144,-50),(-84,d*108,-20),(-80,d*56,5)],12,12)

def loops(c,center,r,w,axis='X',short=1):
    R=Matrix.Rotation(pi/2,3,axis)
    tube(c,[V(center)+R@V((r*cos(a),r*short*sin(a),0)) for a in ring(40)],w,10,True)

def flower(x,y,z):
    for t in ring(12):
        ball(4,(x+29*cos(t),y+29*sin(t),z),(19,9,7),12,Matrix.Rotation(t,3,'Z'))
    ball(24,(x,y,z+4),(20,20,9))
    for t in ring(8):ball(28,(x+12*cos(t),y+12*sin(t),z+12),(3,3,2),8)

straps(11)
rounded(11,(0,0,39),(108,100,54))
rounded(12,(37,0,81),(77,103,23))
tube(11,[(102,46,57),(136,42,67),(145,21,70),(145,-21,70),(136,-42,67),(102,-46,57)],9,12)
for d in [-1,1]:
    rounded(24,(-70,d*65,94),(38,11,6))
    rounded(9,(-64,d*65,100),(12,15,4))
    for j in range(6):ball(5,(-31-j*8,d*91,96),(2,1.5,1.5),8)
flower(-4,0,107)
finish('01_0_Sunflower')

straps()
rounded(7,(0,0,43),(123,96,62))
rounded(6,(-42,0,98),(66,78,28))
rounded(8,(-16,0,125),(30,80,8))
rounded(24,(-44,0,128),(24,11,6))
rounded(9,(-52,0,135),(10,14,4))
for d in (-1,1):
    rounded(6,(-14,d*91,47),(65,25,37))
    rounded(8,(11,d*105,66),(34,18,21))
rounded(3,(77,0,118),(43,138,43),.75)
for d in (-1,1):
    loops(24,(77,d*67,118),44,8)
    tube(18,[(77+(4+2.2*t)*cos(t),d*137,118+(4+2.2*t)*sin(t)) for t in [j*.24 for j in range(58)]],3)
finish('02_0_Trek')

# Wings open about mirrored roots along the spine.
for j,d in enumerate((-1,1)):
    ball(2,(8,d*59,34),(74,46,45),20)
    for i in range(5):
        start=V((61-25*i,d*52,35))
        end=V((21-45*i,d*(245-24*i),160-24*i))
        delta=end-start
        ball(26,(start+end)/2,(27,26,delta.length/2),20,delta.to_track_quat('Z','X').to_matrix())
    for i in range(4):
        ball(2,(44-i*31,d*(110-7*i),85-i*9),(27,67,21),16,Matrix.Rotation(d*.6,3,'X'))
    finish(f'03_{j}_Wing')

ball(7,(0,0,1),(173,157,96),36)
welt(5,170,2,13,.91)
welt(8,168,12,8,.91)
for i in range(6):
    t=tau*i/6
    points=[]
    for j in range(10):
        r=.47+.054*j
        points.append((171*r*cos(t),155*r*sin(t),1+96*sqrt(1-r*r)))
    tube(8,points,4)
tube(8,[(81*cos(t),74*sin(t),86) for t in ring(6)],4,10,True)
for t in ring(6):
    a=t+pi/6
    ball(6,(114*cos(a),104*sin(a),67),(21,29,5),16,Matrix.Rotation(a,3,'Z')@Matrix.Rotation(.52,3,'Y'))
finish('04_0_Shell')

for d in (-1,1):
    grid(12,[[(r*cos(t),d*y,46+.23*y+.6*r*sin(t)) for t in ring(36)]
        for y,r in [(0,2),(45,53),(117,95),(137,91),(152,69),(156,0)]])
    for x,y in [(15,105),(-45,124),(42,72),(-14,63),(64,125)]:
        z=46+.23*y+.6*sqrt(max(0,(27+y*.55)**2-x*x))
        ball(2,(x,d*y,z-4),(10,10,6),12)
    rounded(11,(-91,d*57,21),(92,34,10),.38,Matrix.Rotation(-d*.48,3,'Z'))
rounded(11,(0,0,54),(50,39,54),.65)
ball(10,(0,0,107),(20,20,9))
finish('05_0_Bow')

straps()
rounded(24,(0,0,5),(105,85,16))
R=Matrix.Rotation(.55,3,'Z')
rounded(18,(0,0,51),(224,58,56),.74,R)
for i in [-138,-47,47,138]:
    ball(20,R@V((i,0,104-abs(i)*.067)),(13,43,6),20,R@Matrix.Rotation(-.55,3,'Z'))
for x in [-92,92]:
    loops(24,R@V((x,0,51)),58,10,'Y')
    rounded(9,R@V((x,0,114)),(14,20,4),.4,R)
    rounded(24,R@V((x,0,117)),(8,13,3),.4,R)
finish('06_0_Baguette')

straps(0)
rounded(0,(0,0,34),(101,91,43))
for d in [-1,1]:
    p=V((0,d*77,62))
    rounded(14,p,(110,48,48),.64)
    ball(12,p+V((94,0,0)),(59,47,47),20)
    for x in [-81,62]:loops(0,p+V((x,0,0)),48,7,'Y')
    loops(15,p+V((-111,0,0)),36,12,'Y')
    ball(30,p+V((-112,0,0)),(10,33,33))
    ball(21,p+V((-120,0,0)),(7,23,23))
    tube(12,[(0,d*112,51),(-86,d*163,31),(-58,d*113,61)],13)
rounded(4,(0,0,80),(42,29,12))
for i in [-20,0,20]:rounded(16,(i,0,93),(5,17,2))
finish('07_0_Rockets')

rounded(2,(0,0,31),(144,81,47),.49)
for d in [-1,1]:
    for x in range(-110,130,26):ball(26,(x,d*78,32+rng.uniform(-9,9)),(13,9,9),12)
for i in range(6):
    x=112-i*42
    ball(13,(x,0,76),(44,92-6*i,32),20)
    ball(21,(x-6,0,82),(32,91-6*i,30),20)
rounded(16,(7,0,44),(21,94,69),.39)
finish('08_0_Nigiri')
for d in [-1,1]:
    ball(12,(-157,d*27,107),(74,28,14),20,Matrix.Rotation(.45,3,'Y')@Matrix.Rotation(-d*.42,3,'Z'))
finish('08_1_Tail')

lathe(24,[(0,-17),(88,-17),(83,14),(68,25),(0,25)])
welt(9,74,21,7)
for t in ring(8):ball(10,(56*cos(t),56*sin(t),25),(6,6,4),10)
lathe(9,[(0,17),(34,17),(34,47),(21,51),(21,139),(0,139)])
welt(10,32,43,5)
finish('09_0_Spring')
for d in [-1,1]:loops(9,(0,d*57,160),56,16,'Y')
ball(10,(0,0,134),(25,28,29))
finish('09_1_Key')

welt(1,119,23,43,.93)
for i in range(4):
    tube(26,[(119*cos(a),111*sin(a),23) for a in [i*pi/2+j*.05 for j in range(-4,5)]],44,16)
finish('10_0_Pool')
ball(4,(7,0,81),(111,94,78),28)
ball(4,(-57,0,167),(68,67,65),24)
for d in [-1,1]:
    ball(30,(-107,d*39,181),(9,8,10))
    ball(26,(-114,d*40,185),(3,3,3),8)
    ball(3,(16,d*81,98),(68,21,31),20,Matrix.Rotation(-.2,3,'Y'))
ball(21,(-120,0,144),(40,42,14),20)
ball(18,(-119,0,131),(32,35,7))
ball(4,(112,0,110),(37,34,19),16,Matrix.Rotation(-.6,3,'Y'))
finish('10_1_Duck')

frame=Matrix.Translation(origin)@Matrix.Rotation(-pi/2,4,'Z')
export('Spine',frame)
exec(compile((out/'preview.py').read_text(),'preview.py','exec'))
