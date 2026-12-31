"""Real railing with a small run of old tungsten lights. The bent top pipe
runs on past the corner to a projecting canopy. Practical lamps light the iron."""
from junction import *
def strand(g,start,end,N,sag,sway,scale=1,rng=14,lights=True):
    ink=local('13222C',.45,.096)
    band=local('89664D',.277,.672)
    base=[lit('FFB25C',19.),lit('FFCD76',36.),lit('FFD7A4',15.),lit('FC7D39',11.),lit('FFCD87',41.)]
    r=random.Random(rng)
    def cord(u):
        return V(start).lerp(V(end),u)+V((0,0,-4.*sag*u*(1-u)))+V(sway)*(4.*u*(1.-u))
    line('Line',[cord(u)for u in np.linspace(0,1,73)],.00413*scale,ink,g)
    for i in range(N):
        u=(i+.431+r.uniform(-.08,.08))/N
        tip=cord(u)
        long=scale*r.uniform(.038,.108)
        tilt=r.uniform(-.58,.58)
        place=tip+V((sin(tilt)*long,.014*scale*cos(i*.85),-long))
        line('Tail',[tip,place],.00413*scale,ink,g)
        cylinder('Socket',place,.0171*scale,.034*scale,ink,g,n=7)
        cylinder('Band',place-V((0,0,.013*scale)),.016*scale,.009*scale,band,g,n=7)
        light=place-V((0,0,.049*scale))
        vel=scale*r.uniform(.0214,.031)
        sphere('Bulb',light,vel,r.choice(base)if i!=N-2 else band,g,scale=(1.,1.,1.33),n=11)
        if lights and i%4==2:point('Amber bulb',light-V((0,.031*scale,.02*scale)),.72*scale*scale,'FF972E',.098*scale,g)
def roof():
    g=group('The neighbouring roof')
    q=Carpenter(g,'Under the balcony')
    b=q.box;iron=local('183135',.391,.563);copper=local('8C5632',.381,.624)
    dark=local('212633',.44,.506);masonry=lime('AD7653')
    stone=lime('C49A72')
    for x in (-19.506,-16.881,-14.131):
        b(copper,x,9.494,30.33,.116,.106,6.915)
        for k in range(3):
            b(iron,x,9.494,33.57-3.263*k,.136,.148,.219)
    # A thin permeable ledge and its awning. Avoid printing a line across the date.
    x=-3.825;y=2.232;z=6.243;w=2.752
    b(masonry,x,y+.48,z,w,1.03,.153)
    b(stone,x,y-.056,z+.073,w+.052,.11,.131)
    b(iron,x,y-.088,z-.034,w+.036,.094,.09)
    b(masonry,x,2.851,4.806,w,.262,2.665)
    b(dark,x,2.699,5.22,w-.231,.089,1.86)
    b(copper,x,y,z+.873,w,.093,.084)
    for z0 in [.259,.745]:
        b(iron,x,y,z+z0,w,.043,.052)
        b(iron,x+.5*w,y+.266,z+z0,.051,.531,.043)
    for j in range(21):
        a=x+w*(j/20-.5)
        d=.039 if j%5==0 else .021
        b(iron,a,y,z+.426,d,.047,.861)
    for j in range(3):
        a=x+w*(j/2-.5)
        b(iron,a,y+.343,z-.124,.097,.871,.159)
        q.rod(iron,(a,y,z-.16),(a,y+.585,z-.833),.076)
    q.done()
    strand(g,(-5.07,2.208,7.12),(-2.403,2.201,7.14),13,.168,(0,-.172,.02),.84,15)
    strand(g,(-2.403,2.201,7.14),(.728,7.034,8.257),8,.41,(.372,0,.0),.936,601)
    garden.shrub(g,(-3.126,2.117,6.798),.493,seed=288,drape=True,bush=13,wind=.43)
    garden.shrub(g,(-4.165,2.179,6.839),.691,seed=215,drape=True,bush=10,wind=.45)
    area('Out the window',(-3.726,2.39,5.897),(-3.91,2.019,6.171),4.53,'FF873A',(1.07,.341))

