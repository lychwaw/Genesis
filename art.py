"""Generate original pixel artwork. Only regeneration needs Pillow."""
from PIL import Image, ImageDraw
from random import Random
r=Random(3)
im=Image.new('RGB',(400,240),'#99c969')
d=ImageDraw.Draw(im)
def box(x,y,w,h,c):
    d.rectangle((x,y,x+w-1,y+h-1),fill='#'+c)
def oval(x,y,w,h,c):
    d.ellipse((x,y,x+w-1,y+h-1),fill='#'+c)
def poly(points,c):
    d.polygon(points,fill='#'+c)
for i in range(2400):
    x,y=r.randrange(400),r.randrange(240)
    box(x,y,r.randint(1,5),2,r.choice(['a9d477','89bf61','94c765']))
    if i%14==0:
        box(x,y,1,3,'669c52');box(x,y,2,1,r.choice(['fff2a5','fff8df','f38e73']))
for route in [[(-5,125),(100,125),(190,117),(302,125),(405,125)],[(60,68),(60,125),(60,186)],[(169,68),(169,119),(169,185)],[(255,65),(255,121),(255,187)],[(345,61),(345,184)]]:
    for width,c in [(17,'c4b269'),(14,'edd18f')]:
        d.line(route,fill='#'+c,width=width)
for y in range(240):
    import math
    x=294+int(math.sin(y/26)*7)
    for w,c in [(19,'76a255'),(16,'e5c485'),(14,'76c7c8'),(11,'479bbb')]:
        box(x-w,y,2*w,1,c)
    if y%4==0: box(x+r.randrange(-10,6),y,5,1,'9edfde')
box(267,115,41,22,'694937')
for x in range(268,307,4):
    box(x,116,3,19,'ce9056');box(x,117,3,1,'fadd83')
for y in (114,133):
    box(265,y,44,2,'805238')
    for x in (266,305): box(x,y-3,4,6,'694131'); box(x,y-3,4,2,'edb477')
def tree(x,y):
    oval(x-10,y-3,23,6,'75ab54')
    box(x-2,y-14,5,15,'714831');box(x-1,y-9,2,9,'aa693e')
    for dx,dy,w in [(0,-20,21),(-5,-13,15),(6,-13,14)]:
        for a,b,c in [(0,0,'32684b'),(0,-2,'43834d'),(-1,-5,'69a849')]:
            oval(x+dx-w//2+a,y+dy-w//2+b,w,w-2,c)
    box(x-5,y-29,6,2,'9ecb52');box(x-7,y-27,3,3,'9ecb52')
for x in range(0,400,13):
    if not 270<x<320: tree(x,r.randrange(8,28))
for y in range(35,235,17):
    if abs(y-125)>22:
        tree(r.randrange(4,17),y);tree(r.randrange(381,401),y)
for x,y in [(107,54),(125,60),(100,75),(204,44),(218,59),(323,50),(108,175),(119,193),(103,205),(205,185),(218,196),(323,205)]:
    tree(x,y)
def house(x,y,i):
    dark,mid,light=[('803f35','cc5940','f68b53'),('304d60','427492','6ba1ac'),('774731','b97137','efaa43')][i%3]
    oval(x-25,y-5,54,11,'76aa55')
    box(x-19,y-26,39,27,'643f36');box(x-17,y-24,35,22,'ffe1a2')
    for a in (-15,8):
        box(x+a,y-16,8,10,'925438');box(x+a+1,y-15,6,7,'486473')
        box(x+a+3,y-15,1,7,'ffe69e');box(x+a,y-12,8,1,'ffe69e')
        box(x+a-1,y-6,10,2,'b76744')
    box(x-5,y-16,10,16,'844935');box(x-3,y-14,6,14,'ac6539');box(x+1,y-9,1,2,'fff19b')
    box(x-7,y,14,2,'af8860');box(x-5,y+2,10,2,'ecd6a7')
    box(x+10,y-44,6,17,'834d37');box(x+9,y-44,8,3,'e2b073')
    for j in range(8):
        w=14+j*3
        box(x-w//2,y-41+j*3,w+2,5,dark)
        box(x-w//2+1,y-41+j*3,w,3,mid)
        for k in range(0,w-3,6): box(x-w//2+k+2,y-41+j*3,3,1,light)
    box(x-21,y-19,44,3,dark);box(x-20,y-19,42,1,light)
    box(x-5,y-34,11,10,dark);box(x-4,y-33,9,8,'ffe2ab');box(x-2,y-32,5,6,'436073')
    box(x,y-32,1,6,'fff0ad')
for i,x in enumerate([60,169,251,345]):
    house(x,67,i);house(x,188,i+2)
for x in (43,141,225,334):
    box(x,207,39,27,'b77c43')
    for j in range(4):
        box(x+2,209+j*6,35,4,'845239')
        for k in range(6):
            a,b=x+4+6*k,208+j*6
            box(a,b,3,4,'588641');box(a-1,b,2,2,'b4d652');box(a+2,b-1,2,2,'e9cf4d')
for x in [80,185,248,339]:
    for j in range(5):
        box(x+j*6,198,2,7,'905c3d');box(x+j*6,198,2,2,'f9dfac')
    box(x,200,26,2,'d8a066')
for x,y in [(116,116),(216,113)]:
    box(x-15,y-18,3,19,'844939');box(x+12,y-18,3,19,'844939')
    box(x-16,y-7,32,7,'aa6237');box(x-17,y-8,34,2,'ffda80')
    for i in range(7):
        box(x-17+i*5,y-22,5,10,'fdf1ce' if i%2 else 'd44e38')
        box(x-17+i*5,y-14,5,3,'ebc997' if i%2 else 'a33632')
        oval(x-16+i*5,y-11,4,4,r.choice(['eeae34','9eb43a','d54835']))
im.save('village.png')
