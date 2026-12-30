from pathlib import Path
from mathutils import Vector
asset='Hats'
origin=Vector((.31,0,.405))
helpers=Path(__file__).resolve().parents[1]/'wearable.py'
exec(compile(helpers.read_text(),str(helpers),'exec'))
# Panelled baseball cap, curved bill and alpine patch.
lathe(0,[(101,-28),(105,-28),(106,-20),(103,5),(95,26),(80,44),(61,55),(37,62),(0,65),(0,60),(50,53),(89,24)],scale=.92)
welt(1,105,-23,2,.92)
for t in ring(6):
    t+=pi/6
    tube(1,[(r*cos(t),.92*r*sin(t),z) for r,z in [(105,-21),(103,5),(95,26),(80,44),(61,55),(37,62),(0,65)]],1.3)
ball(1,(0,0,65),(10,10,6))
ball(0,(89,0,-25),(77,96,6),32)
for i,v in enumerate(verts):
    x,y,z=v
    if x>105 or (z<-18 and x>0 and abs(y)>60):verts[i]=(x,y,z-.0016*y*y)
tube(1,[(89+75*cos(t),94*sin(t),-25-.0016*(94*sin(t))**2) for t in [i*pi/48 for i in range(-24,25)]],2.4)
for sign in [-1,1]:
    tube(2,[(102,sign*32,-2),(94,sign*12,30),(106,-sign*7,-1)],3.6)
finish('01_0_Cap')

lathe(3,[(95,-28),(109,-27),(111,5),(103,33),(86,59),(55,79),(0,91),(0,82),(67,57),(93,16)],scale=.94)
for t in ring(44):
    tube(4,[(r*cos(t),.94*r*sin(t),z) for r,z in [(110,0),(104,33),(86,59),(55,79),(10,90)]],2.8,6)
lathe(4,[(104,-32),(114,-32),(117,-26),(117,4),(113,12),(104,12)],scale=.94)
for t in ring(66):
    tube(4,[(r*cos(t),.94*r*sin(t),z) for r,z in [(112,-31),(117,-25),(117,4),(112,10)]],4.1,7)
finish('02_0_Beanie')
ball(5,(0,0,113),(36,36,35))
for i in range(60):
    t=i*2.4;z=i/30-1;d=31*sqrt(1-z*z)
    ball(5,(d*cos(t),d*sin(t),113+z*31),(9,9,10),8)
finish('02_1_Pom')

lathe(6,[(100,-17),(146,-45),(150,-41),(109,-6),(98,48),(94,55),(82,58),(0,57),(0,51),(90,49)],scale=.94)
welt(7,149,-43,3,.94)
for i in range(3):welt(8,139-i*9,-31+i*7.6,1,.94)
lathe(7,[(105,-6),(111,-6),(107,12),(101,12)],scale=.94)
welt(8,93,55,1.8,.94)
finish('03_0_Daisy')
for t in ring(10):
    ball(26,(94,54+17*cos(t),14+17*sin(t)),(6,6,12),12,Matrix.Rotation(t-pi/2,3,'X'))
ball(4,(101,54,14),(9,11,11))
finish('03_1_Flower')

def crown(r,t,z):return (r*cos(t),r*sin(t)+12,z-.23*r*sin(t))
grid(9,[[crown(r,t,z+h*(.5+.5*cos(5*t))**3) for t in ring(80)] for r,z,h in
        [(40,-6,0),(43,-6,0),(45,12,0),(59,27,38),(54,26,36),(40,11,0)]],True)
for t in ring(5): ball(10,crown(59,t,65),(8,8,8))
for z in [0,10]:tube(10,[crown(44,t,z) for t in ring(48)],3.5,8,True)
ball(10,(48,12,25),(7,14,17));ball(11,(53,12,25),(7,11,14))
finish('04_0_Crown')

lathe(2,[(92,-10),(103,-27),(136,-32),(174,-22),(187,-8),(180,0),(95,1)])
for t in ring(52):
    tube(5,[(r*cos(t),r*sin(t),z) for r,z in [(98,-18),(114,-31),(138,-33),(172,-23),(181,-14)]],[1,3,4,3,1],6)
lathe(12,[(0,0),(178,-15),(187,-10),(186,3),(168,40),(135,73),(95,101),(56,117),(0,125)])
for r,z,num,angle in [(171,34,11,1),(115,88,8,.62),(49,119,4,.25)]:
    for t in ring(num):
        t+=angle
        ball(2,(r*cos(t),r*sin(t),z),(21,23,4),16,Matrix.Rotation(t,3,'Z')@Matrix.Rotation(angle,3,'Y'))
finish('05_0_Toadstool')

lathe(14,[(107,-33),(113,-34),(114,-31),(113,49),(109,58),(102,61),(0,61),(0,54),(103,53)])
welt(15,113,-29,3);welt(14,114,-25,3)
tube(15,[(0,109,23),(0,135,30),(0,165,62)],12,16)
tube(16,[(0,145,42),(0,152,49),(0,239,136),(0,246,143)],[14,19,21,15],20)
ball(16,(0,244,141),(19,18,18))
for x in [-18,18]:ball(15,(x,111,23),(6,5,6))
finish('06_0_Saucepan')

lathe(21,[(93,-27),(100,-26),(102,-20),(91,-15),(84,13),(68,35),(50,46),(29,50),(26,72),(0,72),(0,39),(74,5)])
welt(22,99,-23,3);welt(21,27,65,3)
finish('07_0_Plunger')
lathe(23,[(0,58),(16,58),(16,235),(14,239),(0,240)],n=32)
welt(24,16,223,1.3)
finish('07_1_Stick')

ball(26,(0,0,54),(81,116,65),32)
for j in range(3):
    ball(26,(0,102+j*8,115-j*18),(29,24,53),16,Matrix.Rotation(-.6-j*.23,3,'X'))
finish('08_0_Hen')
for sign in [-1,1]:
    ball(2,(sign*60,15,64),(25,76,39),20,Matrix.Rotation(.16,3,'X'))
    for j in range(3):
        ball(26,(sign*76,28+j*4,41+17*j),(11,48,13),14,Matrix.Rotation(.19,3,'X'))
    finish('08_1_Wing' if sign<0 else '08_2_Wing')
ball(26,(7,-74,111),(51,48,60),24)
for sign in [-1,1]:
    ball(30,(sign*41+7,-102,124),(6,6,7))
    ball(26,(sign*45+7,-105,127),(2,2,2),8)
for j in range(3):
    ball(12,(7,-96+j*20,166),(10,15,16+7*(j%2)))
ball(12,(7,-118,83),(12,13,21))
tube(4,[(7,-115,110),(7,-129,109),(7,-154,102)],[16,13,1],12)
finish('08_3_Peck')

def mini(scale,z,index):
    def part(c,x,y,h,a,d,e):
        ball(c,(x*scale,y*scale,z+h*scale),(a*scale,d*scale,e*scale),16)
    part(28,-26,0,46,127,99,63)
    part(27,42,0,43,75,91,52)
    part(28,46,0,68,67,78,49)
    for sign in [-1,1]:
        part(27,76,sign*36,51,44,44,37)
        part(28,60,sign*56,96,14,14,15)
        part(30,108,sign*29,74,6,6,8)
        part(27,58,sign*78,8,37,20,17)
        for j in range(3):part(29,92,sign*(70+j*8),6,7,3,4)

    part(27,105,0,45,21,26,16)
    part(29,126,0,51,9,13,8)
    finish(f'09_{index}_Mini')
    part(29,117,0,34,9,15,5)
    for sign in [-1,1]:part(2,123,sign*4,36,3,4,6)
    part(27,111,0,27,13,20,9)
    finish(f'09_{index+1}_Jaw')
mini(1,-6,0);mini(.52,106,2)

export()
rows,cols,dx,dz,width,rx,ry=3,3,.62,.74,2.26,1400,1400
render()
