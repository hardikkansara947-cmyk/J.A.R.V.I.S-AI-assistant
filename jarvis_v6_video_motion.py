#!/usr/bin/env python3
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk
import math, random, time

W,H=1280,800
N=3600
random.seed(17)

class P:
    __slots__=('lat','lon','r','seed','size','speed')
    def __init__(self):
        self.lat=random.uniform(-math.pi/2,math.pi/2)
        self.lon=random.uniform(-math.pi,math.pi)
        # shell + interior, with more particles near shell
        self.r=0.72 + (random.random()**2)*0.30
        if random.random()<0.22: self.r=random.uniform(0.20,0.72)
        self.seed=random.random()*1000
        self.size=random.choice([1,1,1,1,2,2,2,3])
        self.speed=random.uniform(.45,1.35)

ps=[P() for _ in range(N)]

class Jarvis:
    def __init__(self,root):
        self.root=root
        root.title('JARVIS')
        root.configure(bg='#000205')
        try: root.state('zoomed')
        except: root.geometry('1600x900')
        self.label=tk.Label(root,bg='#000205',bd=0,highlightthickness=0)
        self.label.pack(fill='both',expand=True)
        self.t0=time.perf_counter(); self.mode='idle'; self.pulse=0
        root.bind('<1>',lambda e:self.bump())
        root.bind('<space>',lambda e:self.bump())
        root.bind('<F11>',lambda e:self.full())
        root.bind('<Escape>',lambda e:root.destroy())
        self.fullscreen=False
        self.frame()
    def full(self):
        self.fullscreen=not self.fullscreen; self.root.attributes('-fullscreen',self.fullscreen)
    def bump(self): self.pulse=1.0
    def noise(self,a,b,t,s):
        return (math.sin(a*3.0+b*2.0+t*.55+s)*.5+
                math.sin(a*7.0-b*3.0-t*.91+s*1.7)*.28+
                math.cos(a*11.0+b*4.0+t*.33+s*.37)*.15+
                math.sin(b*5.0-t*1.3+s*.61)*.07)
    def render(self,t):
        w=max(900,self.label.winfo_width()); h=max(600,self.label.winfo_height())
        img=Image.new('RGB',(w,h),(0,2,5))
        # target: large sphere, not a ball of dust
        R=min(w,h)*.315; cx=w*.50; cy=h*.46
        glow=Image.new('RGBA',(w,h),(0,0,0,0)); gd=ImageDraw.Draw(glow)
        particles=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(particles)
        energy=.5+.5*math.sin(t*.42)
        # moving deformation fields
        for p in ps:
            p.lon += .0024*p.speed
            # latitude wave creates living surface motion
            wave=self.noise(p.lat*1.7,p.lon,t,p.seed*.01)
            rr=p.r + .055*wave + .028*math.sin(t*1.7+p.seed)
            rr*=1.0 + .035*math.sin(t*.9+p.seed*.3)
            # rotate 3D sphere
            x=math.cos(p.lat)*math.cos(p.lon)*rr
            y=math.sin(p.lat)*rr
            z=math.cos(p.lat)*math.sin(p.lon)*rr
            yaw=t*.035
            x,z=x*math.cos(yaw)-z*math.sin(yaw),x*math.sin(yaw)+z*math.cos(yaw)
            # subtle camera tilt
            pitch=.10; y,z=y*math.cos(pitch)-z*math.sin(pitch),y*math.sin(pitch)+z*math.cos(pitch)
            persp=1/(1.28-z*.18)
            sx=cx+x*R*persp; sy=cy-y*R*.88*persp
            if sx<-5 or sx>w+5 or sy<-5 or sy>h+5: continue
            # rim and moving energy bands
            rim=max(0,min(1,(rr-.73)/.27))
            band=0.5+0.5*math.sin(p.lat*5.0+p.lon*4.0-t*1.15+p.seed)
            central=math.exp(-((x/.58)**2+(y/.52)**2))
            horizontal=math.exp(-((y+.04*math.sin(t*.8))/.20)**2)
            vertical=math.exp(-((x-.06*math.sin(t*.7))/.25)**2)
            front=max(0,(z+.35)/1.35)
            flick=.5+.5*math.sin(t*(1.4+p.speed)+p.seed)
            b=.10+.25*rim+.18*band+.16*central+.12*horizontal+.08*vertical+.08*flick+.10*front
            b*=.72+.28*(1-energy)
            if self.pulse: b+=self.pulse*.12*central
            if b<.20: continue
            # dark blue -> cyan-white
            if b>.82: col=(165,245,255,235)
            elif b>.66: col=(74,201,226,205)
            elif b>.49: col=(31,133,160,175)
            elif b>.33: col=(14,77,99,145)
            else: col=(5,42,56,110)
            sz=p.size*(1.0+max(0,b-.55)*1.6)
            d.ellipse((sx-sz,sy-sz,sx+sz,sy+sz),fill=col)
            if b>.68:
                gd.ellipse((sx-2.2*sz,sy-2.2*sz,sx+2.2*sz,sy+2.2*sz),fill=(24,177,213,int(30+80*b)))
        # broad atmospheric glow, then crisp particles
        glow=glow.filter(ImageFilter.GaussianBlur(max(5,int(R*.025))))
        img=Image.alpha_composite(img.convert('RGBA'),glow)
        img=Image.alpha_composite(img,particles)
        # very subtle luminous core, no hard rings
        core=Image.new('RGBA',(w,h),(0,0,0,0)); cd=ImageDraw.Draw(core)
        c=8+5*(.5+.5*math.sin(t*2.2))+self.pulse*8
        cd.ellipse((cx-c,cy-c,cx+c,cy+c),fill=(120,235,250,150))
        core=core.filter(ImageFilter.GaussianBlur(int(c*1.6)))
        img=Image.alpha_composite(img,core)
        return img.convert('RGB')
    def frame(self):
        t=time.perf_counter()-self.t0
        img=self.render(t)
        self.tk=ImageTk.PhotoImage(img)
        self.label.configure(image=self.tk)
        self.pulse*=.96
        self.root.after(30,self.frame)

root=tk.Tk(); Jarvis(root); root.mainloop()
