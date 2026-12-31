"""A set extension across the darkened bank, crops built from the
silhouettes of each contributing row of houses. Keep the corners of the
plates on the dark side of a cornice or behind a tree."""
from junction import *
import southbank as sb
def curtain():
    prev=Carpenter.plate
    def place(q,m,x,y,z,w,h,rect,px=(1672,941)):
        l,t,r,b=rect
        if rect==(0,437,667,646):
            top=[(0,565),(60,567),(62,560),(77,561),(78,566),(123,564),(131,567),(158,569),(168,575),(184,574),(191,562),(226,560),(263,565),(267,579),(294,581),(321,575),(333,580),(347,579),(351,575),(375,584),(395,582),(402,580),(403,561),(451,558),(451,548),(483,547),(485,505),(534,505),(546,512),(546,552),(553,552),(554,466),(564,465),(565,452),(578,452),(578,446),(619,444),(634,452),(635,465),(645,472),(645,551),(667,550)]
        elif rect==(134,544,521,640):
            top=[(134,569),(191,566),(207,565),(257,567),(268,581),(293,580),(322,575),(344,582),(371,580),(382,583),(403,580),(404,561),(451,561),(451,547),(496,546),(521,555)]
        elif rect==(991,532,1672,645):
            top=[(991,571),(1006,568),(1021,538),(1086,541),(1086,532),(1095,532),(1096,538),(1114,539),(1114,532),(1122,532),(1124,538),(1127,535),(1137,532),(1394,532),(1396,539),(1425,539),(1426,532),(1435,532),(1436,539),(1466,539),(1466,532),(1476,532),(1476,540),(1488,540),(1488,532),(1497,532),(1497,541),(1552,539),(1576,565),(1587,571),(1643,567),(1672,572)]
        elif rect==(0,0,1139,399):
            # The sky meets the far wall past the side of the reflected frame.
            return prev(q,m,3.414,y-9,z,1383.,h,(0,0,1541,399),px)
        else:return prev(q,m,x,y,z,w,h,rect,px)
        def pt(a,v):
            return(x+((a-l)/(r-l)-.5)*w,y,z+(.5-(v-t)/(b-t))*h)
        for aa,cc in zip(top,top[1:]):
            co=[(aa[0],b),(cc[0],b),cc,aa]
            q.face(m,[pt(*p)for p in co],[(a/px[0],1-c/px[1])for a,c in co])
    Carpenter.plate=place
def simple():
    import openriver
    curtain()
    openriver.control()
