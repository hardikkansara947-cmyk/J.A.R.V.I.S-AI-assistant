#!/usr/bin/env python3
import math, random, time, tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

random.seed(41)

class Particle:
    __slots__ = ("lon","lat","phase","speed","size","bright")
    def __init__(self):
        self.lon = random.random()*math.tau
        self.lat = math.asin(random.uniform(-1,1))
        self.phase = random.random()*math.tau
        self.speed = random.uniform(.35,1.15)
        self.size = random.choice([1,1,1,1,1,2])
        self.bright = random.random()

class Jarvis:
    def __init__(self, root):
        self.root=root
        root.title("JARVIS")
        root.configure(bg="#000106")
        try: root.state("zoomed")
        except: root.geometry("1600x900")
        self.canvas=tk.Canvas(root,bg="#000106",bd=0,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)

        self.particles=[Particle() for _ in range(3400)]
        self.t0=time.perf_counter()
        self.pulse=0.0
        self.mode="idle"
        self.fullscreen=False

        root.bind("<space>",lambda e:self.pulse_now())
        root.bind("<Key-1>",lambda e:self.set_mode("idle"))
        root.bind("<Key-2>",lambda e:self.set_mode("listen"))
        root.bind("<Key-3>",lambda e:self.set_mode("think"))
        root.bind("<Key-4>",lambda e:self.set_mode("speak"))
        root.bind("<F11>",lambda e:self.toggle_fullscreen())
        root.bind("<Escape>",lambda e:root.destroy())
        self.animate()

    def set_mode(self,m):
        self.mode=m
        self.pulse=1.0

    def pulse_now(self): self.pulse=1.0

    def toggle_fullscreen(self):
        self.fullscreen=not self.fullscreen
        self.root.attributes("-fullscreen",self.fullscreen)

    def geometry(self):
        w=max(1100,self.canvas.winfo_width())
        h=max(700,self.canvas.winfo_height())
        t=time.perf_counter()-self.t0
        breathe=1+.018*math.sin(t*.72)+.009*math.sin(t*1.31)
        R=min(w,h)*.35*breathe
        return w,h,w*.50,h*.48,R

    def field(self,lon,lat,t,phase):
        return (.36*math.sin(lon*2-t*.32+phase)
                +.27*math.sin(lon*5+lat*3+t*.51)
                +.21*math.cos(lon*9-lat*4-t*.37+phase)
                +.16*math.sin(lon*13+lat*8+t*.73))

    def project(self,lon,lat,t,R,cx,cy):
        a=lon+t*.045
        cl=math.cos(lat)
        x=cl*math.cos(a); z=cl*math.sin(a); y=math.sin(lat)
        ct,st=math.cos(.10),math.sin(.10)
        yy=y*ct-z*st; zz=y*st+z*ct
        p=1/(1.13-zz*.15)
        return cx+x*R*p, cy-yy*R*p, zz

    def wisp(self,gd,pts,alpha,width=1):
        if len(pts)>1:
            gd.line(pts,fill=(45,165,205,alpha),width=width,joint="curve")

    def render(self,t):
        w,h,cx,cy,R=self.geometry()
        power={"idle":.25,"listen":.55,"think":.90,"speak":.72}[self.mode]
        base=Image.new("RGB",(w,h),(0,1,5))
        dots=ImageDraw.Draw(base)
        glow=Image.new("RGBA",(w,h),(0,0,0,0))
        gd=ImageDraw.Draw(glow)

        for i in range(18,0,-1):
            rr=R*(1+i*.014)
            gd.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),
                       fill=(0,82,122,max(1,int(2.2*(19-i)))))

        visible=[]
        for p in self.particles:
            f=self.field(p.lon,p.lat,t,p.phase)

            # Major change: coherent surface currents.
            flow=(math.sin(p.lat*4+t*.42)
                  +.55*math.sin(p.lon*2-t*.68)
                  +.30*math.cos(p.lon*7+p.lat*3))
            p.lon += .0024*p.speed*(1+.55*f)+.0015*flow
            p.lat += .0026*math.sin(p.lon*2.7-t*.92+p.phase)+.0010*flow

            if p.lat>math.pi/2: p.lat=math.pi-p.lat
            if p.lat<-math.pi/2: p.lat=-math.pi-p.lat

            x,y,z=self.project(p.lon,p.lat,t,R,cx,cy)

            # Moving luminous bands sweep over the surface.
            band_a=math.exp(-(
                (math.sin(p.lon*1.8-t*1.35+p.phase)*.78
                 +math.sin(p.lat*3+t*.58))/.27)**2)
            band_b=math.exp(-(
                (math.sin(p.lon*3.1+p.lat*2+t*1.02)-.30)/.23)**2)

            front=.20+.80*max(0,(z+1)/2)
            e=(.060+.125*(p.bright**2)+.19*max(0,f)
               +.48*band_a+.34*band_b+.07*power+.10*self.pulse)*front
            if e<.095: continue
            visible.append((z,x,y,e,p.size,p.lon,p.lat,p.phase))

        visible.sort(key=lambda q:q[0])

        for z,x,y,e,size,lon,lat,phase in visible:
            r=max(1,int(size*(.65+1.45*e)))
            if e>.63:
                col=(int(55+80*e),int(155+80*e),int(190+60*e))
            elif e>.34:
                col=(int(20+50*e),int(105+95*e),int(145+80*e))
            else:
                col=(9,63,87)
            dots.ellipse((x-r,y-r,x+r,y+r),fill=col)

            # Directional micro-streaks make movement readable.
            if e>.30 and int((lon+phase)*17)%3==0:
                tx=x-math.cos(lon+t*.25)*(2+e*7)
                ty=y+math.sin(lat*2+t*.31)*(1.5+e*5)
                dots.line((tx,ty,x,y),fill=col,width=1)
            if e>.66:
                rr=2+e*2
                gd.ellipse((x-rr,y-rr,x+rr,y+rr),
                           fill=(55,190,235,int(18+55*e)))

        # Large broken energy ribbons: a major motion cue from the reference.
        for j in range(11):
            pts=[]
            for k in range(46):
                q=k/45
                lon=(j*.57+q*2.65+t*(.28+.025*math.sin(j))
                     +.22*math.sin(q*9-t*.9+j))
                lat=(-.52+q*1.04
                     +.16*math.sin(q*6.5+j*1.7+t*.55)
                     +.07*math.sin(q*17-t*.8))
                px,py,pz=self.project(lon,lat,t,R*1.006,cx,cy)
                if pz>-.48 and (k+j)%6 not in (0,1):
                    pts.append((px,py))
            if len(pts)>8:
                self.wisp(gd,pts,14+(j%4)*5)

        # Secondary fragmented flow structures.
        for j in range(22):
            pts=[]
            start=(j/22)*math.tau+t*(.14+j*.003)
            for k in range(22):
                q=k/21
                lon=start+q*(1+.55*math.sin(j*2.7))
                lat=(math.sin(q*math.tau*1.15+j*1.7+t*.78)
                     *(.18+.28*(j%5)/5)+.10*math.sin(q*11+j))
                px,py,pz=self.project(lon,lat,t,R*1.002,cx,cy)
                if (k+j*3)%7 not in (0,1): pts.append((px,py))
            if len(pts)>4: self.wisp(gd,pts,9+(j%5)*3)

        glow=glow.filter(ImageFilter.GaussianBlur(7))
        base=Image.alpha_composite(base.convert("RGBA"),glow)
        photo=ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(0,0,image=photo,anchor="nw")
        self.canvas.image=photo

    def animate(self):
        self.render(time.perf_counter()-self.t0)
        self.pulse*=.955
        self.root.after(16,self.animate)

def main():
    root=tk.Tk()
    Jarvis(root)
    root.mainloop()

if __name__=="__main__":
    main()
