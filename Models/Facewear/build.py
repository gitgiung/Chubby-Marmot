from pathlib import Path
from mathutils import Vector
asset='Faces'
origin=Vector((0,0,0))
helpers=Path(__file__).resolve().parents[1]/'wearable.py'
exec(compile(helpers.read_text(),str(helpers),'exec'))

# Positive X is the nose. Wrap the rims around the tapered muzzle.
def face(y,z,depth=0):
    return (466-.42*(abs(y)-62)-.21*(z-327)+depth,y,z)

def frame(c,y,w,h,r,depth=0):
    tube(c,[face(y+w*cos(t),327+h*sin(t),depth) for t in ring(56)],r,10,True)

def bridge(c,r):
    tube(c,[(480, -26,327),(487,-12,333),(488,0,335),(487,12,333),(480,26,327)],r,12)

def arms(c,r):
    for side in (-1,1):
        tube(c,[(446,side*102,328),(436,side*114,329),(410,side*126,333),
                (362,side*120,341),(325,side*102,349),(310,side*90,338)],r,10)
        ball(c,(441,side*110,329),(7,7,7))

for sign in [-1,1]:
    frame(9,sign*63,42,42,4.4)
    frame(10,sign*63,39,39,1.1,2)
bridge(9,3.8);arms(9,3)
finish('01_0_Scholar')

def lens(c,contour,depth=0):
    cy=sum(y for y,z in contour)/len(contour)
    cz=sum(z for y,z in contour)/len(contour)
    grid(c,[[face(cy+(y-cy)*f,cz+(z-cz)*f,depth+d) for y,z in contour]
            for f,d in [(0,-4),(.98,-4),(1,0),(.98,4),(.76,6),(0,8)]])

def power(x):return math.copysign(abs(x)**.65,x)
for sign in [-1,1]:
    shape=[(sign*(64+51*power(cos(t))*(1+.09*sin(t))),328+35*power(sin(t))) for t in ring(56)]
    lens(30,shape)
    tube(16,[face(y,z) for y,z in shape],6,10,True)
    for k in [0,12]:
        tube(15,[face(sign*(56+k),350,8),face(sign*(78+k),326,8)],2.7)
    ball(10,face(sign*111,347,5),(4,4,4))
bridge(16,7);arms(16,6)
finish('02_0_Shades')

frame(9,64,45,45,6,-16);frame(10,64,39,39,1.8,-12)
ball(10,face(102,301,-16),(9,9,9))
for i in range(12):
    a=i/11
    p=(433-31*a,106+44*a+9*sin(pi*a),302-99*a)
    tube(9,[V(p)+V((4*sin(t)*(i%2),4*sin(t)*(1-i%2),6*cos(t))) for t in ring(12)],1.6,6,True)
ball(10,(402,150,193),(8,8,11))
finish('03_0_Monocle')

for sign in [-1,1]:
    shape=[(sign*65+52*sin(t)**3,334+2.75*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))) for t in ring(72)]
    lens(11,shape);tube(13,[face(y,z,2) for y,z in shape],5.5,10,True)
    ball(26,face(sign*65-24,350,9),(3,7,4))
bridge(12,5);arms(12,4)
finish('04_0_Hearts')

for sign in [-1,1]:
    y=sign*64
    frame(1,y,48,34,12,-7);frame(2,y,47,33,6,4);frame(0,y,43,29,4,8)
    ball(4,face(sign*117,327),(9,13,13))
bridge(1,9);arms(0,9)
tube(1,[(414,134,278),(405,139,306),(401,144,384),(402,152,413),(404,170,425)],12,16)
tube(21,[(401,144,385),(402,152,413),(404,170,425),(404,180,425)],13,16)
ball(0,(404,180,425),(11,4,11))
finish('05_0_Diver')

for sign in [-1,1]:
    tube(25,[(446,sign*16,340),(441,sign*33,344),(429,sign*58,355),
             (400,sign*83,365),(376,sign*100,360),(363,sign*109,350)],[4,14,17,12,6,1],16)
finish('06_0_Frown')

for sign in [-1,1]:
    points=[(494,3,232),(498,17,235),(500,35,227),(495,58,217),(489,80,217),(482,99,227),
            (478,106,244),(478,101,256),(480,90,259),(482,84,254),(482,86,248)]
    tube(25,[(x,sign*y,z) for x,y,z in points],[5,13,18,16,12,10,8,6,4,3,1],16)
finish('07_0_Moustache')

ball(12,(499,0,271),(34,36,33),32)
ball(26,(527,-14,288),(4,8,6))
for sign in [-1,1]:
    star=[(sign*101+26*cos(t)*r,251+26*sin(t)*r) for j in range(10) for t,r in [(pi/2+j*pi/5,1 if j%2==0 else .5)]]
    lens(4,star,-29)
finish('08_0_Clown')

for sign in [-1,1]:
    shape=[(sign*66+54*cos(t)*(1+.08*sin(5*t)),327+41*sin(t)*(1+.1*cos(4*t))) for t in ring(64)]
    lens(26,shape)
    tube(19,[face(y,z,-1) for y,z in shape],2.5,8,True)
    ball(4,face(sign*66,327,10),(17,25,25),24)
    ball(2,(face(sign*66,327,10)[0]+15,sign*66-7,336),(4,6,4))
bridge(18,6);arms(18,4)
finish('09_0_SunnySide')
export()
rows,cols,dx,dz,width,rx,ry=3,3,.53,.54,1.65,1440,1440
render()
