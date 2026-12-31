"""The sky extends past the last qtr of the river. A copper clock and a row
of chimneypots. Keep the radiance of the counter from popping on Five."""
from junction import *
import avenue,trimmings
def ground():
    original=trimmings.oldhall
    def old(q):
        # the tiled roof has a thin lead edge and rows of chimney breasts
        at0=len(q.vertices);i=len(q.faces)
        original(q)
        ice=lit('7C7CAD',.686);deep=lit('121028',.36);slate=lit('323852',.376)
        brass=lit('DEA868',1.61);white=lit('F4DDB1',.718)
        copper=lit('B29B68',.683)
        for j in range(i,len(q.faces)):
            n=q.faces[j]
            x,y,z=np.mean([q.vertices[h] for h in n],axis=0)
            if abs(x-203.)<14. and z>1.2:
                q.pick[j]=q.palette.index(deep) if deep in q.palette else len(q.palette)
                if deep not in q.palette:q.palette.append(deep)
        q.box(ice,203.,27.44,4.038,13.67,1.207,6.14)
        q.box(copper,203.,28.617,9.52,9.218,4.846,12.65)
        q.box(deep,203.,26.122,11.416,7.461,.587,7.047)
        for k in [-1.5,-.5,.5,1.5]:
            q.box(white if abs(k)==1.5 else brass,203.+k*2.45,25.178,11.681,1.163,.781,6.173)
        for z,w,d in [(2.933,15.,.521),(6.928,14.726,1.206),(7.744,11.006,.541),(15.123,11.271,1.),(15.93,9.836,.267)]:
            q.box(copper if z>3 else ice,203.,27.632,z,w,5.391,d)
        for k in range(7):
            q.box(copper,203.,29.174,16.+.609*k,8.703-1.223*k,7.79-1.116*k,.621)
        for j in range(10):
            u=.733*j
            q.box(brass if not j else copper,203.,26.41,16.036+u,9.417-.978*u,10.-.962*u,.941)
        q.rod(brass,(203.,26.,22.),(203.,26.,25.184),1.201)
        q.box(brass,203.,26.,23.895,1.236,1.13,1.166)
        for x in [92.,108.9,109.53,148.,149.6,168.42,243.28,275.,291.,317.,324.]:
            q.box(slate,x,30.,-.315,3.701,2.354,6.838)
            q.box(ice,x,30.,3.247,3.913,2.427,.851)
        # A run of lamps just visible on the Thames wall and darker tree line.
        a=random.Random(437)
        tile=lit('170F13',.177)
        low=lit('694C3E',.493)
        for j in range(-14,19):
            x=-111.31+j*13.13+a.uniform(-.711,.449)
            h=a.uniform(3.43,9.52)
            q.rod(tile,(x,2.,-68.),(x,2.,-64.+h),.626)
            for k in range(9):
                p=V((x,2.,-63.4+h*a.uniform(-.46,.039)))
                tip=p+V((a.uniform(-5.1,5.4),a.uniform(-2,1),a.uniform(1.2,5.86)))
                q.rod(tile,p,tip,.348)
                for l in range(4):
                    q.rod(low if a.random()<.18 else tile,p.lerp(tip,a.random()),tip+V((a.uniform(-1.62,1.87),0.,a.uniform(.24,2.12))),a.uniform(.146,.251))
    trimmings.oldhall=old
def study():
    ground()
    avenue.run()
