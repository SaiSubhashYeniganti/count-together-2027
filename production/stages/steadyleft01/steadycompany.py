"""Keep the comedy in the paper while the camera stays with the windows."""
from junction import *
import answer,headturn,downstairs,edgecatch
house=answer.house
base=headturn.ca
def reduce(f):
    if 177.72<f<206.53:
        p=bell(f,193.27,7.32)*(1.-e(f,196,212))
        taper=e(f,177.72,184.93)*(1.-e(f,201.331,206.53))
        blend=e(f,163.113,185.71)
        c=st.S.camera
        c.rotation_quaternion=c.rotation_quaternion@Quaternion((1.,0.,0.),.0207*p*taper*blend)
def near(f):
    house(f)
    reduce(f)
def wide(f):
    base(f)
    reduce(f)
def first():
    answer.house=near
    edgecatch.test()
def second():
    headturn.ca=wide
    downstairs.test()

