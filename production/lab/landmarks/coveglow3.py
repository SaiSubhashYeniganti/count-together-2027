"""Visible shell illumination study. Uncalibrated incident powers."""
import sys,os
from pathlib import Path
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not Path('/dev/nvidiactl').exists():raise SystemExit('Cloud GPU required')
import studio as st
from math import radians
import house4 as house

def build(strength=1.,scale=1.):
    lamps=[]
    for i,(tr,sz,heights,depths) in enumerate([
        (house.A,1.,[42.,52.,66.,40.],[7.,27.,49.,107.]),
        (house.B,.752,[34.,43.,58.,33.],[6.,19.,37.,81.]),
        (house.C,.447,[26.,26.],[6.,32.])]):
        for k,(z,y) in enumerate(zip(heights,depths)):
            for sign in (-1,1):
                power=[5911.,6316.,10716.,5164.][k]*(.71 if sign==-1 else 1.)
                outside=(40.1 if k!=2 else 47.41)*sz
                p=tr(sign*outside,y+3.8*sz,max(16.8,18.98-i*1.26) if sz>.5 else 13.43)
                q=tr(sign*10.1*sz,y+4.8,.845*z+4.1)
                a=st.area('Sails from terraces',p,q,power*strength*sz**1.68,'FFF1DE' if sign<0 else 'FFF0E2',.78)
                a.data.shape='DISK'
                a.data.spread=radians(49)
                lamps.append(a)
                if k<3:
                    s=tr(sign*24.7*sz,y-14.3*sz,20.1 if sz>.5 else 11.05)
                    dest=tr(sign*6.26*sz,y-8.1*sz,z-.92)
                    a=st.area('Edge light',s,dest,power*.143*strength*sz**1.5,'FFF0CB',.47)
                    a.data.spread=radians(47)
                    lamps.append(a)
        a=st.area('Foyer ambient',tr(0,15.7*sz,22.46*sz+6.58),tr(0,7.71*sz,15.78*sz+3.7),580.*scale*sz,'FFD19F',3.26)
        lamps.append(a)
        for sign in (-1,1):
            a=st.area('Northern soffit',tr(sign*25.*sz,-2.2,18.51 if sz>.5 else 11.86),tr(sign*3.1*sz,5.6,heights[0]-6.),761*sz*scale,'FFD596',.62)
            a.data.spread=radians(58)
            lamps.append(a)
        for k,(y,z,watts) in enumerate(zip(depths,heights,[1385.,2098.,4313.,871.])):
            # Narrow cold kick on the lips above the eastern launch.
            if k>2:continue
            s=tr(9.8*sz,y-19.8*sz,z-14.15*sz)
            a=st.area('Northern edge',s,tr(8.*sz,y-8.*sz,z-6.*sz),watts*.605*sz*strength,'EDEEFF',.69)
            a.data.spread=radians(29)
            lamps.append(a)
    for east,north,alt,power in [(51.,19.,21.,3852.),(40.,25.,19.,1807.),(51.,-58.,19.,7165.),(17.,-80.,14.,3166.),(-34.,54.,15.,3582.)]:
        lamps.append(st.point('Bounced front',(east,north,alt),power*scale,'FFD299',4.41))
    # Long grazing light softens the shadow crossing the terminal vault.
    for p,q,energy,size,c in [
            ((67.,-13.,32.),(31.,-38.,27.),4421.,12.,'F7F6FA'),
            ((43.,-80.,15.),(36.,-29.,17.),2293.,6.,'FFE09A'),
            ((42.,-29.,28.),(11.,-7.,38.),1236.,6.9,'FFE0AF'),
            ((10.,31.,21.),(-3.,-8.,49.),1398.,8.7,'F3D7AD'),
            ((49.,38.,15.),(17.,10.,20.),886.,3.3,'FFE4CC'),
            ((-15.,61.,16.),(-28.,23.,24.),1917.,6.1,'FFC886'),
            ((50.,56.,9.),(-21.,41.,10.),3173.,19.2,'FFE3AC')]:
        a=st.area('Terrace bounce',p,q,energy*strength,c,size)
        a.data.spread=radians(67)
        lamps.append(a)
    # Hidden lines in the lower service and foyer bays.
    for i,(pos,aim,watts) in enumerate([
        ((10.,-56.,11.5),(28.,-64.,4.7),421.),
        ((44.,-13.,13.9),(32.,-7.,16.),517.),
        ((55.,-20.,7.1),(38.,-18.,16.),615.),
        ((29.,-52.,10.9),(19.,-34.,11.),346.),
        ((26.,-103.,10.),(12.,-126.,10.),452.),
        ((25.,29.,14.41),(31.,25.,8.8),469.),
        ((47.,21.,13.2),(32.,-4.,22.),317.),
        ((-35.,55.,13.2),(-34.,39.,24.),644.)]):
        lamps.append(st.area('Foyer reveal',pos,aim,watts*scale,'FFB866' if i%3 else 'E0EAFF',(3.6,.53)))
    return lamps

