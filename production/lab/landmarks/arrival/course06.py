"""Sightline and optical design for the private 99c comparison in metres."""
from guard99 import *
from math import sin,cos,atan2,atan,radians,degrees,tan,hypot
from mathutils import Vector as V
from mathutils import Quaternion as Q
import bpy
from bpy_extras.object_utils import world_to_camera_view
UP=V((0.,0.,1.))
EYE=V((2040.,738.,5.5))
CENTER=V((9.,-37.35,27.45))
F=V((CENTER.x-EYE.x,CENTER.y-EYE.y,0.)).normalized()
R=F.cross(UP)
START=CENTER-14.4*R
TARGET=V((30.,-31.51,23.53))
LENS=257.
FSTOP=9.5

def smoothed(t):
    u=min(1.,max(0.,t))
    return u*u*u*(10.+u*(-15.+6.*u))

def station(k,supported=False):
    if supported:
        return EYE,START,LENS,0.
    t=k/24.
    # Bow is already in motion, swinging toward the House with diminishing surge across.
    # The shutter at 0 sees real travel on both sides of this instant.
    u=min(1.,t/6.)
    forward=1.335*t
    right=.113*t+1.437*(1.-(1.-u)**2)
    # Very small residual vertical motion on the high, stabilized platform.
    up=.018*(sin(1.34*t-.31)-sin(-.31))+.0041*(sin(2.41*t+1.03)-sin(1.03))
    eye=EYE+F*forward+R*right+UP*up
    # Pan across the distant shore, independently of our actual heading.
    # Start in motion and finish with zero angular speed before the last clap.
    phase0=smoothed(1.23/6.12)
    blend=(smoothed((t+1.23)/6.12)-phase0)/(1.-phase0)
    shift=radians(.326)*blend
    target=eye+Q(UP,-shift)@(START-EYE)
    return eye,target,LENS,0.

def projected(scene,xyz):
    t=world_to_camera_view(scene,scene.camera,V(xyz))
    return [round(640*t.x,4),round(360*(1.-t.y),4),round(t.z,4)]

def blur(distance,focus,fn=FSTOP):
    return abs(LENS**2/(fn*(focus*1000.-LENS))*(focus/distance-1.)*640./36.)

def measure(scene,k,supported):
    e,a,l,r=station(k,supported)
    d=scene.camera.data
    return dict(k=k,f=k-144,eye=list(e),aim=list(a),focal=l,roll=r,
                travel=[(e-EYE).dot(v) for v in [F,R,UP]],
                focus=d.dof.focus_distance,aperture=d.dof.aperture_fstop,
                receiving=projected(scene,TARGET),shore=projected(scene,(0.,0.,0.)),
                horizon=projected(scene,e+F*10000.)[1],
                fov_h=degrees(2.*atan(18./l)))
