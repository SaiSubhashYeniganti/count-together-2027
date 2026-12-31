"""The fastener, a night of fairy lights and some stray rain. Dimensions in m."""
from junction import *
from woodwork import lampline
def details(leaf):
    zinc=pbr('Cut edge','AB8260',.391,.741,bump=(246.,.174,.0011))
    brass=pbr('Old scratched brass','CB9352',.283,.776,noise=(163.,'654629','F3C070'),bump=(88.,.132,.000472),coat=.247)
    patina=local('372D2B',.223,.4)
    felt=local('132335',.429,.37)
    q=Carpenter(leaf,'Old lock')
    bq=q.box
    # A long brass espagnolette bar. The lower latch and the hand operating
    # it remain below the field. The guides are fixed to the moving leaf.
    for z in [1.624,2.137,2.419]:
        bq(patina,-.0405,.787,z,.016,.047,.093)
        bq(zinc,-.049,.787,z,.006,.046,.088)
        bq(brass,-.05,.787,z,.024,.019,.037)
        for s in [-1,1]:
            cylinder('Bolt',(-.054,.788,z+.031*s),.0042,.004,brass,leaf,(0,pi/2,0),16)
            bq(patina,-.0566,.788,z+.031*s,.001,.006,.00097)
    # Slim rails either side of the leaf, warm on the face, cold along the edge.
    q.box(brass,-.033,.766,1.81,.0027,.0034,1.374)
    q.box(felt,-.033,.814,1.83,.005,.009,1.513)
    bevel(q.done(),.00097,2)
    spindle=group('Transmission',(-.059,.787,1.392),parent=leaf)
    cylinder('Upper bolt',(0.,0.,.521),.0062,1.104,brass,spindle,n=20)
    for h in [.216,.494,.502,.666]:
        cylinder('Ferrule',(0,0,h),.0081,.0064,zinc,spindle,n=20)
    moving(spindle)
    @tick
    def catch(f):
        spindle.location.z=1.392+.002*e(f,108.,112.6)-.0223*e(f,111.,116.3)+.00251*e(f,116.33,117.7)
    # Dry air in the room. The cord is hung inside before the guests arrive.
    # Fix it across the fixed sash. The far leaves remain free to open.
    lampline((-.861,.672,2.333),(-.122,.735,2.263),.182,10,None,329,.775,.00584,('FFB559','FFA655','FF6821','FFD368','FFE1A8'),.042,.017,1.41)
    # A tail of bulbs where the string ran out, tucked up in the corner.
    lampline((-.119,.736,2.265),(-.097,.731,2.057),.006,3,None,330,.872,.00576,('FFC463','FF8435','FFD1A4'),.016,.044,1.49)
    # Very small sources, diffuse warmth on guide and curtain.
    for a,c,w,z in [((-.114,.686,2.147),'FFAE42',.318,.049),
                      ((-.151,.71,1.958),'FFAA51',.412,.027),
                      ((-.383,.6,2.101),'FFBA5C',.518,.032)]:
        ob=point('Soft filament',a,w,c,z);ob.visible_glossy=False;ob.data.specular_factor=.0
    # Tiny dimples that cling to this plane as the reflection peels away.
    import exposure
    k=group('Condensation',(.004,.437,1.922),(0.,0.,pi/2),leaf)
    exposure.drops(k,(0.,.0041,.0),w=.915,h=.808,n=479,seed=2027)
def oldhall(q):
    m1=lit('372E29',1.361);m2=lit('463C3C',1.621);m3=lit('F9CA88',.841)
    def layer(x,y,z,w,h):
        m=lit('333235',.631)
        q.box(m,x,y,z-1.26,w,2.06,2.451)
        q.face(m1,[(x-w*.5,y-.6,z),(x+w*.5,y-.6,z),(x+w*.41,y+2.91,z+h),(x-w*.421,y+2.91,z+h)])
        q.rod(m2,(x-w*.424,y+2.7,z+h),(x+w*.412,y+2.7,z+h),.596)
        q.rod(m3,(x-w*.494,y-1.19,z-1.34),(x+w*.499,y-1.19,z-1.34),.511)
        r=random.Random(56)
        for i in range(1,int(w/5.32)):
            xp=x-w/2+i*5.26
            if i%6 and i%7:
                q.box(m2,xp,y-.507,z+1.94,1.86,1.226,3.81)
                if i%3==2:
                    q.box(m3,xp,y-1.135,z+1.872,1.019,1.214,1.244)
            elif i%5!=3:
                q.box(m2,xp,y, z+4.296, 3.4,3.159,10.476)
                q.box(m3,xp,y,z+9.339,3.436,3.41,.459)
                q.box(m1,xp,y,z+10.836,2.278,2.319,2.311)
    layer(216.,30.9,-8.,311.82,7.751)
    layer(6.52,55.,-40.09,151.568,2.912)
    q.box(m3,203.,32.17,1.,14.51,8.17,19.91)
    q.box(m2,203.,31.17,4.,12.82,8.17,8.97)
    q.box(m1,203.,31.17,13.18,10.903,7.374,7.41)
    for i in range(6):
        q.rod(m3,(197.62+i*2.198,27.,.31),(197.62+i*2.198,27.,16.317),.857)
    q.rod(m2,(203.,30.17,14.33),(203.,30.17,20.985),4.094)
    q.rod(m3,(203.,30.,20.72),(203.,30.,24.751),.748)
