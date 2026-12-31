"""The far wall of the lane and a roof someone actually used.
A damp cotton jersey, a tea towel, a striped bath sheet and a sock."""
from builders import *
from surface import stage,grid
def domestic():
    A=proj(285.,248.91,8.73);B=proj(395.4,262.94,9.801)
    q=Carpenter(None,'Extending rails at the chimney')
    metal=local('423833',.417,.582)
    for u,v in [(A,proj(281.9,289.5,7.14)),(B,proj(390.8,299.2,7.94))]:
        q.rod(metal,u,v,.0216)
        q.rod(metal,u,v+V((.03,.016,.003)),.008)
    def pos(x):
        return np.array(A)+(np.array(B)-np.array(A))*x[...,None]+(4*x*(1-x))[...,None]*np.array([.018,.026,-.412])
    cord=local('58402A',.437,.243)
    line('Washing line',pos(np.linspace(0.,1.,61)),.0084,cord)
    wood=local('EAB876',.6,.016)
    ivory=pbr('Cotton','F1EBDD',.83,sheen=.361,translucent=.206,glow=.072)
    faded=pbr('Dye from the last wash','5E7990',.79,sheen=.273,translucent=.26,glow=.059)
    warm=pbr('Kitchen linen','CE7957',.74,sheen=.24,translucent=.219,glow=.072)
    navy=pbr('Knitted cuff','31465C',.8,sheen=.229,translucent=.117,glow=.053)
    # A pair of clips at the shoulders. Sleeves, inset collar and cuffs are cut
    # from the same grid. No topology changes or painted arm silhouettes.
    def piece(i,x,length,H,mats,policy,pins):
        X,Y=35,41
        u,v=np.meshgrid(np.linspace(0,1,X),np.linspace(0,1,Y))
        for pin in pins:
            loc=V(pos(np.asarray(x+pin*length)))
            q.rod(wood,loc-V((.012,.014,.033)),loc+V((.019,-.012,.069)),.0337)
        def shape(f):
            t=f/24.
            w=t*3.18+i*1.1
            issue=.561*np.sin(w+1.16*u-4.133*v)+.372*np.sin(t*4.21+.81*u-2.19*v+1.211*i)
            stripe=np.sin(u*17.31+i*.752+v*.59+.491*issue)
            if i==0:
                sleeve=np.clip(np.abs(u-.5)*7.32-2.1,0.,1.)
                s=x+length*(u-.014*v+.07*sleeve*issue*v-.047*v**2)
                hang=v*(1.01+issue*.071+.024*stripe)+.085*sleeve*(1.+issue*.215)
            else:
                s=x+length*(u-.035*issue*v-.013*stripe*v**1.7)
                hang=v*(.966+.117*u+.072*issue+.022*stripe)
            a=pos(s)
            a[:,:,0]+=(.048*issue+.013*stripe-.044*np.sin(t*2.67-v))*hang
            a[:,:,1]+=(.227+.103*issue+.042*stripe)*hang+.019*stripe*v**.5
            a[:,:,2]-=H*hang
            return a
        faces=[];fabrics=[]
        for j,face in enumerate(grid(Y,X)):
            a,b=divmod(j,X-1)
            c=policy(a,b)
            if c is not None:
                faces.append(face);fabrics.append(c)
        ob=stage('Wash '+str(i),shape,shape(240),mats,faces,smooth=True)
        ob.data.polygons.foreach_set('material_index',np.array(fabrics,dtype='i'))
    def jersey(a,b):
        j=min(b,33-b)
        if j<6 and a>12:return
        if 13<=b<=20 and a<3:return
        if 14<=b<=19 and a<4:return
        return int((a==3 and j==13) or (a==4 and j>=14) or (j<6 and a==11))
    def stripe(a,b):return int(a in [4,5,24,25,26,30,31,32])
    def sock(a,b):
        if b>17 and a<29:return
        return int(a<3)
    piece(0,.041,.199,1.04,[ivory,navy],jersey,(.216,.78))
    piece(1,.263,.116,.762,[faded,ivory],stripe,(.13,.87))
    piece(2,.73,.068,.566,[warm,ivory],sock,(.21,))
    piece(3,.822,.131,1.187,[ivory,faded],stripe,(.125,.912))
    q.done()
    # Warm light bleeding from the room above the line. At midnight
    # the cuff and translucent collar catch the same light as the iron.
    a=area('On the line',proj(283,194,6.79),proj(329,264,8.37),11.28,'FFE6C7',1.536)
    a.visible_glossy=False
    def fire(f,sh):a.data.energy=1.814+1.89*blaze.heat(f)
    pellicle.frameset.append(fire)
