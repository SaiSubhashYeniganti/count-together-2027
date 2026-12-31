"""Blue display around exposed glass, with a separate terrace circuit.

Paired with gulf.burj5 only. In a fresh scene on the verified Voyager worker,
call install() after burj5.build() and cue(f) after burj5.illuminate().
f=0..23 is the local position at 24 Hz. Retains the fitted Nine, rising
front, mast and afterglow controls from light7. See Light8.md.
"""
from . import burj5 as B
B._cloud()

from math import atan, cos, hypot, pi, radians, sin
import bpy
import numpy as np
from mathutils import Vector, Matrix

# Independent scene-linear trims for the optional new circuits. These do
# not alter the photographed exposure, rooms or the original Nine.
COLOUR=False
TRAVEL=False
RETURNS=False
RELIEF=False
CREST=False
BOOST=False
FLUTES=False
POCKET=False
SEATING=False
RAKE=1.
PINNACLE=1.
UNDERDRIVE=1.
# Two additional trims for the new upper optics only. Leave at 1 for
# matched trials. The original RAKE and PINNACLE remain master controls.
UPPER=1.
LONG_THROW=1.
# Adjustable before install. RIM controls the two terminal runs and
# curved shoulders. TINT controls the passing blue in the white count.
RIM=1.
TINT=1.
# Maximum proportion of the change to play. Fixed at install. The extra
# data remains on the blue diffuser mesh, separate from the active Nine.
RELEASE=1.
# Four optional controls at installation. Set all four to 0 for light7.
LEDGES=1.     # Separate short, curved luminaires on receding wings
GLASS=1.      # Local IGU angles, silver finish, cooler terrace rake
FLOW=1.       # Colour and current on the strips behind the count
POINTS=1.     # Short lit lengths on the turning strip and in the recess
_BOW='BK lites | change of normal'
_WATER='BK media | ripple and cover'
_SPOT='BK media | small lights'
_RETURN='BK residual current'
_KEY=B.bearing(98.)
_WINGS=tuple(B.bearing(a) for a in B.AXES)
_STATE=None


def _ramp(lo,hi,x):
    x=B.norm((x-lo)/(hi-lo))
    return x*x*(3.-2.*x)


def _read(items,name,dtype,columns=1):
    a=np.empty(len(items)*columns,dtype=dtype)
    items.foreach_get(name,a)
    return a if columns==1 else a.reshape((-1,columns))


def _channel(mesh,name,values,domain='FACE'):
    size='FLOAT_VECTOR' if values.ndim==2 else 'FLOAT'
    layer=mesh.attributes.new(name=name,type=size,domain=domain)
    if layer.name!=name or len(layer.data)!=len(values) or not np.isfinite(values).all():
        raise RuntimeError('Invalid surface field '+name)
    prop='vector' if size=='FLOAT_VECTOR' else 'value'
    layer.data.foreach_set(prop,np.ascontiguousarray(values,dtype=np.float32).ravel())


def _vision(rig,mix):
    """Low-order deflection of each existing silver vision unit.

    Interpolate a very small local tilt from the actual four corners,
    separately for each lite. No normals cross a mullion or spandrel.
    Keep the original Fresnel response, transmission and pane extents.
    """
    if mix<=0.:
        return 0
    windows={rig.m.materials[k].name:i for i,k in enumerate(rig.m.glass)}
    total=0
    for obj in rig.collection.objects:
        if obj.type!='MESH' or 'tier' not in obj:
            continue
        mesh=obj.data
        slots=np.asarray([windows.get(m.name,-1) for m in mesh.materials])
        if not (slots>=0).any():
            continue
        index=slots[_read(mesh.polygons,'material_index',np.int32)]
        take=np.flatnonzero(index>=0)
        starts=_read(mesh.polygons,'loop_start',np.int32)
        if not np.all(np.diff(np.append(starts,len(mesh.loops)))[take]==4):
            raise RuntimeError('Registered vision lites must be quadrilaterals.')
        corners=starts[take,None]+np.arange(4)
        ptr=_read(mesh.loops,'vertex_index',np.int32)
        xyz=_read(mesh.vertices,'co',np.float32,3)[ptr[corners]].astype(float)
        across=xyz[:,1]-xyz[:,0]
        up=xyz[:,3]-xyz[:,0]
        centre=xyz.mean(axis=1)
        if np.any(np.linalg.norm(across,axis=1)<.05) or np.any(up[:,2]<.15):
            raise RuntimeError('Unexpected glass course or winding.')
        # Equivalent centre-to-edge changes in metres. Stable at all
        # times, correlated across a course, with a small unit difference.
        u,v,z=centre.T
        depth=(.00147*np.sin(.139*z+.212*u-.082*v)+
               .00108*np.cos(.537*z+.54*v+.41*u+1.8*index[take]))*mix
        def slope(d):
            return d*(4.*depth/np.sum(d*d,axis=1))[:,None]
        a,b=slope(across),slope(up)
        delta=np.zeros((len(mesh.loops),3),dtype=np.float32)
        delta[corners]=np.stack((-a-b,a-b,a+b,b-a),axis=1)
        _channel(mesh,_BOW,delta,'CORNER')
        mesh.update()
        total+=len(take)
    if not total:
        raise RuntimeError('No vision glass was registered.')
    for i,k in enumerate(rig.m.glass):
        tree=rig.m.materials[k].node_tree
        n,w=tree.nodes.new,tree.links.new
        fresnel=next(node for node in tree.nodes if node.bl_idname=='ShaderNodeFresnel')
        mirror=next(node for node in tree.nodes
                    if node.bl_idname in ('ShaderNodeBsdfAnisotropic','ShaderNodeBsdfGlossy')
                    and node.outputs[0].is_linked)
        attr=n('ShaderNodeAttribute')
        attr.attribute_type='GEOMETRY'
        attr.attribute_name=_BOW
        add=n('ShaderNodeVectorMath')
        add.operation='ADD'
        w(n('ShaderNodeNewGeometry').outputs['Normal'],add.inputs[0])
        w(attr.outputs['Vector'],add.inputs[1])
        unit=n('ShaderNodeVectorMath')
        unit.operation='NORMALIZE'
        w(add.outputs[0],unit.inputs[0])
        for node in (fresnel,mirror):
            w(unit.outputs[0],node.inputs['Normal'])
        rough=mirror.inputs['Roughness']
        rough.default_value+=mix*((.041+.0045*(i%4))-rough.default_value)
    return total


def _after(p,blade,lane,tier,ends):
    """Programme on a fin after the front has passed. World metres.

    Follow each scalloped bay toward the shoulder. Keep more current
    on the roll facing the nominated side of the lake. The receiver is
    the actual fin mounting, not the steered LED's optical axis. Its
    radiance still uses B.stick_response for every ray.
    """
    key=_ramp(.605,.967,B.dot(blade,_KEY))
    if tier<12:
        # Wing with the largest positive axial projection. The distance
        # back from its end is taken on this particular tier. Its tip
        # continues on several slabs while the neighbouring wing retires.
        projection,j=max((B.dot(p,u),i) for i,u in enumerate(_WINGS))
        cap=1.-_ramp(1.1,10.45,ends[j]-projection)
        bevel=_ramp(-.305,.392,B.dot(blade,_WINGS[j]))
        depth=.396+.604*_ramp(10.3,22.5,projection)
        drive=.049+depth*(.051+.155*bevel+.239*cap+key*(.083+.527*bevel))
    else:
        # Above the final long wing the shrinking core turns through
        # six arcs. Measure the roll relative to the local radial line.
        radial=B.unit(p)
        bevel=_ramp(-.38,.37,B.dot(blade,B.ccw(radial)))
        drive=.145+.194*bevel+key*(.174+.351*bevel)
    # Static variation along the same fitted columns that carry Nine.
    # No sample noise, on/off masks or new phase in any of the lanes.
    field=B.norm(drive*(.636+.441*lane))
    lip=.245+.262*bevel+.332*key+.102*lane
    return field,lip


def _projection(origin,direction,ring):
    """First plan boundary on a ray. A common wall gives zero."""
    nearest=1.e6
    for a,b in B.edges(ring):
        e=B.minus(b,a)
        denom=B._cross(direction,e)
        if abs(denom)<1.e-7:
            continue
        diff=B.minus(a,origin)
        t=B._cross(diff,e)/denom
        s=B._cross(diff,direction)/denom
        if t>=-.003 and -.00001<=s<=1.00001:
            nearest=min(nearest,t)
    return nearest


def _colour(a,b,k):
    return tuple(x+(y-x)*k for x,y in zip(a,b))


def _slope(q,p):
    return hypot(*B.minus(p,q))


def _separation(p,ring):
    """Distance from a given receiving chord to a later footprint."""
    best=1.e6
    for a,b in B.edges(ring):
        v=B.minus(b,a)
        t=B.norm(B.dot(B.minus(p,a),v)/max(1.e-9,B.dot(v,v)))
        best=min(best,_slope(B.mix(a,b,t),p))
    return best


class _House:
    def __init__(self,original):
        # Keep the original rig data, mesh counts and material list intact.
        self.b=original
        self.root=original.root
        self.collection=bpy.data.collections.new('BK | Terraces and pinnacle')
        original.collection.children.link(self.collection)
        self.vertices=self.polygons=0
        self.arch=[]
        self.m=B.Finishes.__new__(B.Finishes)
        self.m.rig=self
        self.m.materials=list(original.m.materials)
        for name in ('dark','alu'):
            setattr(self.m,name,getattr(original.m,name))
        self.front=[]
        self.boards=[]
        self.heads=[]
        self.instances=0
        self.poles=0
        self.rods=0
        self.rims=0
        self.caps=0
        self.extent=0.
        self.release=B.norm(float(RELEASE))
        self.return_values=[]
        self.flow=B.norm(float(FLOW))
        self.glass=B.norm(float(GLASS))
        self.points=B.norm(float(POINTS))
        self.ledges=B.norm(float(LEDGES))
        self.rail_m=0.
        self.rail_sections=0
        self.lit_levels=[]
        self.ripple=[]
        self.sparks=[]
        self.panes=0
        self.rank={}
        self.rings=[B.trunk(k) for k in range(27)]
        self.fans={}
        self.longest=0.
        self.diffusers={}
        self.shell=B.Facets(self,'BK | Optical brackets and luminaires')
        self.warm=self.m.solid('Hooded return','746959',.33,.28,glow=('FFE1AC',4.4))
        self.cold=self.m.solid('Dichroic face','73797A',.26,.34,glow=('D3E7FF',5.7))

    def _beam(self,name,point,hit,E,col,normal,radius,width,kind=0,angle=None,radial=None):
        # Peak incident level requested at this particular receiving chord.
        # No normalization by camera position or screen coordinates.
        direction=Vector(hit)-Vector(point)
        d=direction.length
        nx,ny=normal
        incidence=max(.041,-(nx*direction.x+ny*direction.y)/d)
        power=4.*pi*d*d*E/incidence
        if self.glass and name in ('Sill','Throw','Rim','Sweep','Reach') and hit[2]>44.:
            # Preserve the more distant grazing light. Pull the short
            # white pools back from the tops of the silver cassettes.
            lobe=_ramp(.15,.91,B.dot(normal,_KEY))
            facing=.42+.58*lobe
            flood=name in ('Sill','Rim')
            setting=(.37 if flood else .73)*(.73+.5*facing)
            power*=1.+self.glass*(setting-1.)
            cool=_colour((.066,.217,1.),(.217,.674,1.),lobe)
            col=_colour(col,cool,self.glass*(.83 if flood else .67))
        theta=2.*atan(width/d) if angle is None else radians(angle)
        limit=1.32 if radial else 1.47 if kind==1 else 2.85
        theta=max(radians(limit),min(theta,radians(68.)))
        light=bpy.data.lights.new('BK Optic | '+name,'SPOT')
        light.energy=0.
        light.color=col
        light.shadow_soft_size=radius
        light.spot_size=theta
        light.spot_blend=.687 if kind==1 else .759 if radial else .835
        if hasattr(light,'normalize'):
            light.normalize=True
        obj=bpy.data.objects.new('BK Optic | '+name,light)
        self.collection.objects.link(obj)
        obj.parent=self.root
        obj.location=point
        if radial is None:
            obj.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        else:
            # Cycles transforms the cone ray into lamp-local space. Align
            # local X along the target chord and contract the other axis
            # for a separate radial spread. Keep centre intensity fixed.
            axis=-direction.normalized()
            across=Vector((-ny,nx,0.))
            up=axis.cross(across).normalized()
            along=up.cross(axis).normalized()
            obj.rotation_euler=Matrix((along,up,axis)).transposed().to_euler()
            obj.scale=(1.,min(3.28,max(.238,radial/width)),1.)
            self.longest=max(self.longest,d)
        self.heads.append((light,power,kind))
        self.rank[name]=self.rank.get(name,0)+1

    def _housing(self,q,n,z,h,size,colour):
        o,m=self.shell,self.m
        t=B.ccw(n)
        # Independent mast with a folded hood. The top lens is just below
        # the source centre, so it cannot mask its own upward throw.
        u=size
        z1=z+h
        o.box(q,t,.18*u,.144*u,z,z+.109*u,m.dark)
        o.box(q,t,.064*u,.075*u,z+.096*u,z1-.17*u,m.alu)
        o.box(q,t,.431*u,.284*u,z1-.215*u,z1-.018*u,m.dark)
        o.box(q,t,.355*u,.235*u,z1-.028*u,z1,colour)
        # A narrow optical return in the shield is visible at oblique angles.
        c=B.shift(q,n,.143*u)
        o.box(c,t,.312*u,.012*u,z1-.054*u,z1-.022*u,colour)
        self.instances+=1
        return B.at(q,z1+.171*u)


    def _upper_head(self,q,t,z,h,small):
        # Narrow RGBW fixture seated at the top of the existing railing.
        # The lighting design account gives a 135 mm housing width. Body
        # depth, aperture, short bracket and angle adjustment are inferred.
        n=B.cw(t)
        o,m=self.shell,self.m
        scale=.77 if small else 1.
        base=z+h
        o.box(q,t,.047,.063,z+.066,base-.116,m.alu)
        o.box(q,t,.135,.207*scale,base-.158,base-.012,m.dark)
        o.box(q,t,.111,.176*scale,base-.015,base,self.cold)
        o.box(B.shift(q,n,.104*scale),t,.105,.008,
              base-.064,base-.046,self.cold)
        self.instances+=1
        return B.at(q,base+.081*scale)

    def _upper(self,i):
        """A lens group follows each retreating wall to its own next
        setback. The short, middle and far receivers can belong to the
        same wing even when a different wing has already stepped back.
        """
        wall=self.rings[i]
        before=self.rings[i-1]
        z=B.Z[i]
        roof=i>=16
        small=i>=21
        h=3.072 if not roof else 1.215 if not small else .679
        used=[]
        stations=[0,0,0]
        for j,(a,b) in enumerate(B.edges(wall)):
            t=B.unit(B.minus(b,a))
            n=B.cw(t)
            mid=B.mix(a,b,.5)
            gap=_projection(mid,n,before)
            threshold=.52 if small else .74 if roof else .91
            if not threshold<=gap<=13.3:
                continue
            end=B.Z[27]
            for k in range(i+1,27):
                if _separation(mid,self.rings[k])>.265:
                    end=B.Z[k]
                    break
            run=end-z-h-.12
            if run<2.9:
                continue
            if run>=36.:
                levels=((.264,min(11.45,.243*run),24.6,0),
                        (.50,min(30.3,.484*run),10.2,1),
                        (.736,.79*run,2.63 if run>78. else 4.25,2))
            elif run>=15.:
                levels=((.318,.345*run,15.3,0),(.682,.806*run,8.15,1))
            else:
                levels=((.5,.604*run,9.65,0),)
            for s,reach,irr,zone in levels:
                q=B.mix(a,b,s)
                gap=_projection(q,n,before)
                if not threshold*.81<=gap<=13.3:
                    continue
                p=B.shift(q,n,gap-min(.246,.214*gap))
                if _projection(B.shift(q,n,.023),n,wall)<gap-.021:
                    continue
                if any(_slope(p,prev)<.222 for prev in used):
                    continue
                used.append(p)
                pos=self._upper_head(p,t,z,h,small)
                # Gentle taper onto the sides of the curved prows. The
                # steel, glass and railings still determine where light
                # actually reaches. All dimensions are in the world.
                cap=B.norm(B.dot(n,B.unit(mid)))
                spread=B.norm((gap-.45)/(2.94 if roof else 5.33))
                trim=(.50+.50*cap)*(.51+.49*spread)
                if roof:
                    trim*=.83 if small else .89
                # Silver nearest the lip. A cooler throw travels around
                # the turning wing and dies out in the deep saddle.
                temperature=.56+.26*cos(.63*i+.152*j)
                col=_colour((.421,.653,1.),(1.,.930,.80),temperature)
                if zone==2:
                    col=_colour(col,(.198,.437,1.),.63)
                elif zone==1:
                    col=_colour(col,(.354,.598,1.),.33)
                # A longer grazing throw is most sensitive to radial
                # spread. Maintain a narrower transverse spread around
                # individual shell edges and overlap neighbouring heads.
                width=(.58 if small else .83 if roof else 1.315)
                width*=1.+.157*zone
                radial=max(.30,min(3.42,(.584-.093*zone)*_slope(p,q)))
                # The near and intermediate overlaps were blowing out
                # the tops of the cassettes. Long grazers keep direction.
                trim*=(1.09 if zone==2 else .876 if zone else .827)
                if i>=21:
                    trim*=.68
                target=B.at(B.shift(q,n,.072 if not roof else .044),
                            pos[2]+reach)
                self._beam(('Rim','Sweep','Reach')[zone],pos,target,irr*trim,col,n,
                           .038,width,kind=3 if zone==2 else 2,radial=radial)
                stations[zone]+=1
        self.fans[i]=tuple(stations)

    def terrace(self,i):
        if i>=8:
            self._upper(i)
            return
        # i indexes the newly rising tier. The outer windscreen belongs
        # to the previous roof, and lights only the wall above that roof.
        outer=B.trunk(i-1) if i>-2 else list(B.PLINTH)
        wall=B.trunk(i)
        z=22. if i==-2 else 30. if i==-1 else B.Z[i]
        top=30. if i==-2 else B.Z[i+1]
        hh=top-z
        roof=i>=16
        small=i>=21
        pitch=.83 if small else 1.41 if roof else 1.97
        used=[]
        for j,(a,b) in enumerate(B.edges(wall)):
            q=B.mix(a,b,.5)
            t=B.unit(B.minus(b,a))
            n=B.cw(t)
            span=_projection(q,n,outer)
            if span<(.68 if small else 1.17) or span>(23. if i==-2 else 12.8):
                continue
            if i==-2 and B.exposed(q,outer):
                continue
            # Avoid crossing a different rising arm in a concave saddle.
            p=B.shift(q,n,span-min(.249,.133*span))
            check=B.shift(q,n,.027)
            if _projection(check,n,wall)<span-.024:
                continue
            if any(_slope(p,u)<pitch or _slope(q,v)<pitch*.79 for u,v in used):
                continue
            used.append((p,q))
            nearroof=i<1
            h=.69 if small else 1.26 if roof else 1.47 if nearroof else 3.03
            size=.52 if small else .74 if roof else .94
            colour=self.warm if i<1 or j%9<3 else self.cold
            pos=self._housing(p,n,z,h,size,colour)
            # Slight warm variation between sides of a prow, cooler return
            # at distance. Expose the interrupted arms and keep the central
            # trough dark. The fixture bank itself is static.
            warmth=.48+.28*cos(.63*i+.152*j)
            short=_colour((.53,.76,1.),(1.,.87,.663),warmth)
            long=_colour((.341,.605,1.),(.79,.886,1.),warmth)
            calm=.87+.11*cos(.373*j+1.7*i)
            # In the occupied display range the screen already supplies
            # extra flux. Give those two prows a lower fixture setting.
            trim=.59 if 155.<z<290. else 1.
            e=calm*trim
            if nearroof:
                short=(1.,.807,.588) if i<0 else (.782,.876,1.)
                e*=.42 if i<0 else .68
            if roof:
                e*=.69 if small else .80
            reach=(min(11.9,.32*hh+1.23) if not roof else .37*hh)
            width=1.38 if small else 1.86 if roof else 2.71
            sc=B.at(B.shift(q,n,.069),pos[2]+reach)
            self._beam('Sill',pos,sc,(45. if not roof else 26.)*e,short,n,
                       .091*size,width)
            if hh>12. or small:
                # A second optic in the same housing casts a narrower
                # blue-silver rake up the grid of metal and vision glass.
                high=pos[2]+min(.81*hh,33.2 if not roof else 15.2)
                q1=B.shift(q,n,.132,t,.075*cos(j*.66))
                long_width=(1.84 if small else 2.36 if roof else 3.42)
                E=(18.4 if i<16 else 14.7)*e
                self._beam('Throw',pos,B.at(q1,high),E,long,n,.092*size,long_width)

    def lower(self):
        # Brackets under the first two ceiling returns of the outer lobby.
        # Small, warm sources at the base and a cooler wash above.
        m,out=self.m,self.shell
        for a,b in B.edges(list(B.PLINTH)):
            t=B.unit(B.minus(b,a))
            n=B.cw(t)
            length=_slope(a,b)
            if length<3.:
                continue
            count=max(1,round(length/5.43))
            for k in range(count):
                q=B.mix(a,b,(k+.5)/count)
                for h in (5.76,10.):
                    p=B.shift(q,n,.655)
                    foot=h-.165
                    out.beam(q,p,foot-.105,foot+.016,.12,m.alu)
                    out.box(p,t,.332,.196,foot-.07,foot+.07,m.dark)
                    out.box(p,t,.285,.151,foot+.07,foot+.089,self.warm)
                    point=B.at(p,foot+.199)
                    target=B.at(B.shift(q,n,.032),h+3.79)
                    col=(1.,.725,.449) if h<8. else (.993,.871,.741)
                    self._beam('Lobby',point,target,6.50,col,n,.085,2.38)

    def crown(self):
        # Six upper-gallery projectors on brackets outside the last
        # full six-lobed plan. Four shorter units and two longer units.
        # Each aim is radial. Preserve the air gap around the steel shaft.
        deck=B.trunk(24)
        z=B.Z[25]
        for i in range(6):
            az=6.+60.*i
            n=B.bearing(az)
            r=_projection((0.,0.),n,deck)
            if not 2.5<r<5.2:
                raise ValueError('Upper gallery does not match nominated fixture plan.')
            # The previous shallow bracket overlaps a later plan along
            # some azimuths. Stand out far enough for the long throw to
            # clear the intervening parapet and the raised blade tips.
            p=B.mul(n,max(4.94,r+.842))
            foot=B.mul(n,r-.52)
            self.shell.beam(foot,p,z+.033,z+.224,.389,self.m.dark)
            self.shell.longbar(B.at(foot,z+.20),B.at(p,z+.819),.106,self.m.alu)
            pos=self._housing(p,n,z+.21,1.003,1.54,self.cold)
            # The narrow cone has to clear the steel section immediately
            # above the gallery. All obstruction is left to real geometry.
            # Offset alternate axes by less than half the pipe radius.
            # The projected diameters are subpixel in this full view.
            # Keep the real dimensions and separate the six receivers.
            if i in (1,4):
                height,radius,peak,aperture=823.1,.584,55.2,2.19
                tint=(.413,.673,1.)
            elif i in (2,5):
                height,radius,peak,aperture=812.1,.582,35.1,2.65
                tint=(.916,.947,1.)
            else:
                height,radius,peak,aperture=796.45,.705,24.4,4.43
                tint=(.283,.478,1.)
            target=B.at(B.shift(B.mul(n,radius),B.ccw(n),.144 if i%2 else -.181),height)
            self._beam('Xenon',pos,target,peak,tint,n,.108,2.15,kind=1,angle=aperture)
            self.poles+=1
        # Parapet uplights on the needle's own service deck reach the
        # lower pipe and the flared joint where the first diameter changes.
        for i in range(3):
            az=66.+120.*i
            n=B.bearing(az)
            p=B.mul(n,1.551)
            pos=self._housing(p,n,B.Z[27],.46,.56,self.cold)
            target=B.at(B.mul(n,1.058),B.Z[27]+5.37)
            self._beam('Lower mast',pos,target,13.8,(.509,.688,1.),n,
                       .048,.646,kind=1)

    def blue_rails(self):
        """Linear housings set into the outer return of an exposed slab.

        Each bay stops short of the fins. The cap turns with the actual
        curved wall. The channel has a down-facing and a forward part,
        and a dark reveal. No luminous material on the glazing or slab.
        """
        if not self.ledges:
            return
        m,out=self.m,self.shell
        rails={}
        for tier in range(-1,20):
            ring=self.rings[tier] if tier>=0 else B.trunk(-1)
            above=self.rings[tier+1]
            z=B.Z[tier+1]
            h=1. if tier<13 else .833 if tier<16 else .689
            # Restrict a cove to a genuine setback. End each chord
            # before its bracket. The full perimeter is considered,
            # including turns away from the lake and the far side.
            count=0
            for j,a,b,u,v in B._joints(ring,B._mitres(ring)):
                mid=B.mix(a,b,.5)
                if not B.exposed(mid,above) or _separation(mid,above)<.59*h:
                    continue
                length=_slope(a,b)
                if length<.37:
                    continue
                margin=min(.27,.104/length)
                a1,b1=B.mix(a,b,margin),B.mix(b,a,margin)
                u1,v1=B.mix(u,v,margin),B.mix(v,u,margin)
                # Light this group from the same RGBW setting. The cove
                # itself holds steady while display light rises past it.
                normal=B.cw(B.unit(B.minus(b,a)))
                side=B.dot(normal,_KEY)
                grade=2 if side>.674 else 1 if side>-.08 else 0
                bank=(grade,tier>=12)
                if bank not in rails:
                    tone=('345BFE','1D8BFF','1DAFFE')[grade]
                    drive=(26.,39.,48.)[grade]*self.ledges
                    if tier>=12:
                        drive*=.844
                    elif RELIEF:
                        drive*=3.55
                    rails[bank]=m.solid('Cove %d %d'%bank,'63829A',.281,.152,
                                        glow=(tone,drive))
                live=rails[bank]
                # A folded sleeve in front of the fascia, opening
                # slightly downward. Dimensions are in metres.
                section=((-.023,-.199),(.193,-.199),(.210,-.181),
                         (.253,-.147),(.253,-.094),(.243,-.080),
                         (.216,-.048),(-.023,-.048))
                out.fold(a1,b1,u1,v1,[(h*x,z+h*y) for x,y in section],
                         (m.dark,m.alu,live,live,m.alu,m.dark,m.dark))
                self.rail_m+=_slope(a1,b1)
                self.rail_sections+=1
                count+=1
            if count:
                self.lit_levels.append(tier)
        if not self.rail_sections:
            raise RuntimeError('No receding rails found.')

    def diffuser(self,step):
        # One programme along both exposed and sheltered runs of sticks.
        # A cobalt body, an advancing blue crest, and a narrower silver
        # return at the last brackets. Hold actual current on the dark side.
        if step not in self.diffusers:
            m=self.m.solid('Carrier glass %02d'%step,'385169',.36,.29)
            mat=self.m.materials[m]
            t=mat.node_tree
            n=t.nodes.new;lk=t.links.new
            ps=t.nodes['Principled BSDF']
            pos=n("ShaderNodeNewGeometry")
            y=n("ShaderNodeSeparateXYZ")
            lk(pos.outputs['Position'],y.inputs[0])
            z=y.outputs['Z']
            def fn(op,*args):
                x=n('ShaderNodeMath');x.operation=op
                for j,a in enumerate(args):
                    if isinstance(a,(float,int)):x.inputs[j].default_value=a
                    else:lk(a,x.inputs[j])
                return x.outputs[0]
            def smooth(o,lo,hi):
                x=n('ShaderNodeMapRange')
                x.interpolation_type='SMOOTHERSTEP'
                x.inputs['From Min'].default_value=lo
                x.inputs['From Max'].default_value=hi
                lk(o,x.inputs['Value'])
                return x.outputs[0]
            add=lambda a,b:fn('ADD',a,b)
            mul=lambda a,b:fn('MULTIPLY',a,b)
            sub=lambda a,b:fn('SUBTRACT',a,b)
            # Measured across a folded wing in metres, retaining count contrast.
            offset=mul(fn('ABSOLUTE',fn('ADD',mul(y.outputs['X'],.53),mul(y.outputs['Y'],.848))),.921)
            wheel=n('ShaderNodeValue').outputs[0]
            self.front.append(wheel)
            centre_offset=offset
            if TRAVEL:
                # Stagger the two facades on a common one-second pulse.
                wide=add(mul(y.outputs['X'],.53),mul(y.outputs['Y'],.848))
                crossing=sub(mul(smooth(wide,-56.,68.),2.),1.)
                drag=add(mul(52.,crossing),mul(1.86,offset))
                fade=mul(smooth(wheel,0.,178.),smooth(wheel,802.,520.))
                offset=add(offset,mul(drag,fade))
                if POCKET:
                    # Each return catches the rising crest at its own height.
                    turn=mul(smooth(z,16.,52.),smooth(z,188.,128.))
                    wings=add(mul(smooth(wide,6.,46.),39.),mul(smooth(wide,-12.,-48.),-24.))
                    base=add(mul(offset,.42),wings)
                    offset=add(offset,mul(turn,sub(base,offset)))
            d=sub(add(z,offset),wheel)
            trail=smooth(d,109.,-7.)
            hot=mul(smooth(d,-156.,-9.),smooth(d,78.,14.))
            lip=mul(smooth(d,-36.,7.),smooth(d,52.,15.))
            # Keep some blue on both sides of the rising event. Short
            # transitions change colour with the same continuous cue.
            body=add(.321,mul(trail,.624))
            body=add(body,add(mul(hot,.649),mul(lip,.533)))
            high=add(.503,mul(smooth(z,670.,136.),.497))
            rim=B.field(t)
            edge=mul(rim,float(RIM))
            colour=n('ShaderNodeMixRGB')
            colour.inputs[1].default_value=B.srgb('0526FE')
            colour.inputs[2].default_value=B.srgb('145BFF')
            lk(add(mul(hot,.707),mul(lip,.244)),colour.inputs[0])
            rim_colour=n('ShaderNodeMixRGB')
            lk(mul(edge,.774),rim_colour.inputs[0])
            lk(colour.outputs[0],rim_colour.inputs[1])
            rim_colour.inputs[2].default_value=B.srgb('69ACFF')
            light=rim_colour.outputs[0]
            drive=n('ShaderNodeValue').outputs[0]
            self.boards.append((drive,step*2.31))
            # Edge current is steadier than the peak and still keys off
            # the front. Keep the centre of the count predominantly white.
            glint=mul(edge,add(1.27,mul(hot,.767)))
            gain=mul(high,add(body,glint))
            if self.release>0.:
                # No change in front of or within 22 m behind the crest.
                # Beyond it a darker crease settles before a lit return.
                # Keep the same curved wave in world space for all rays.
                channel=n('ShaderNodeAttribute')
                channel.attribute_type='GEOMETRY'
                channel.attribute_name=_RETURN
                hold=channel.outputs['Fac']
                lag=sub(wheel,add(z,offset))
                span=add(118.,mul(hold,88.))
                phase=fn('DIVIDE',sub(lag,22.),span)
                opened=smooth(phase,0.,1.)
                dim=mul(mul(opened,self.release),sub(1.,hold))
                gain=mul(gain,sub(1.,dim))
            if self.flow:
                # Continuous phases on fixed brackets. At this clock
                # the two offsets change by less than 0.33 rad/sample.
                wave=n('ShaderNodeAttribute')
                wave.attribute_type='GEOMETRY'
                wave.attribute_name=_WATER
                parts=n('ShaderNodeSeparateXYZ')
                lk(wave.outputs['Vector'],parts.inputs[0])
                a,b,metal=(parts.outputs[k] for k in range(3))
                r1=mul(.286,fn('SINE',sub(a,mul(wheel,.00436))))
                r2=mul(.214,fn('SINE',add(b,mul(wheel,.00727))))
                wavelet=add(.5,add(r1,r2))
                peak=smooth(wavelet,.552,.978)
                # Let the dim and brighter portions shift independently
                # up the real strips. Reduce the extra colour in the
                # central bank of the controller occupied by the count.
                centre=mul(smooth(z,143.,182.),smooth(z,316.,276.))
                protected=mul(centre,smooth(centre_offset,24.,11.))
                maximum=sub(1.,mul(.812,protected))
                variation=add(mul(.659,wavelet),mul(.48,peak))
                amplitude=add(.904,mul(maximum,sub(variation,.409)))
                field=mul(metal,amplitude)
                gain=mul(gain,add(1.,mul(self.flow,sub(field,1.))))
                def tint(socket,weight,rgb):
                    blend=n('ShaderNodeMixRGB')
                    lk(weight,blend.inputs[0])
                    lk(socket,blend.inputs[1])
                    blend.inputs[2].default_value=B.srgb(rgb)
                    return blend.outputs[0]
                colourmix=mul(maximum,mul(self.flow,sub(1.,mul(rim,.6))))
                light=tint(light,mul(.193,mul(colourmix,sub(1.,wavelet))),'390CEC')
                light=tint(light,mul(.317,mul(colourmix,peak)),'12B5FF')
            if BOOST:
                # Graded boost on the actual flight of the band. Keep
                # the number's address columns at full normal contrast.
                flight=mul(smooth(d,-57.,-2.),smooth(d,93.,32.))
                below=mul(smooth(z,166.,120.),.93)
                above=mul(smooth(z,284.,382.),.72)
                extra=mul(flight,add(below,above))
                if FLUTES:
                    extra=mul(extra,add(.57,mul(.43,smooth(z,275.,442.))))
                gain=mul(gain,add(1.,mul(extra,2.14)))
            if COLOUR:
                # Match per-stick linear Y before camera optics.
                def depart(socket,to,weight):
                    m=n('ShaderNodeMixRGB')
                    lk(weight,m.inputs[0])
                    lk(socket,m.inputs[1])
                    m.inputs[2].default_value=B.srgb(to)
                    return m.outputs[0]
                def luma(socket):
                    line=n('ShaderNodeVectorMath')
                    line.operation='DOT_PRODUCT'
                    lk(socket,line.inputs[0])
                    line.inputs[1].default_value=(.2126,.7152,.0722)
                    return line.outputs['Value']
                wake=mul(smooth(d,-204.,-73.),smooth(d,86.,31.))
                turn=mul(smooth(d,-64.,-14.),smooth(d,38.,20.))
                yellow=mul(smooth(d,5.,27.),smooth(d,81.,43.))
                keep=sub(1.,mul(.37,rim))
                original=light
                shifted=depart(original,'6714E9',mul(.723,trail))
                shifted=depart(shifted,'0478CE',mul(.76,mul(wake,keep)))
                shifted=depart(shifted,'12E7BC',mul(.92,mul(turn,keep)))
                shifted=depart(shifted,'FCDFA0',mul(.973,mul(yellow,keep)))
                if CREST:
                    # White gold on each turning shoulder and a cool
                    # body as it climbs. Preserve actual linear Y.
                    heel=mul(smooth(d,-144.,-51.),smooth(d,39.,-8.))
                    gold=mul(smooth(d,-36.,8.),smooth(d,117.,64.))
                    mouth=mul(smooth(d,-18.,5.),smooth(d,39.,15.))
                    keep=sub(1.,mul(.184,rim))
                    shifted=depart(original,'4E10F2',mul(.536,trail))
                    shifted=depart(shifted,'0CBBF2',mul(.914,mul(heel,keep)))
                    shifted=depart(shifted,'FFD896',mul(gold,keep))
                    shifted=depart(shifted,'FFEDCA',mul(mouth,.843))
                    if FLUTES:
                        # Leave the count over a cool ridge at crossing.
                        # Keep warm on the other bends.
                        protect=mul(smooth(z,145.,194.),smooth(z,296.,255.))
                        gate=mul(protect,smooth(centre_offset,48.,15.))
                        fade=n('ShaderNodeMixRGB')
                        lk(mul(gate,.749),fade.inputs[0])
                        lk(shifted,fade.inputs[1])
                        lk(original,fade.inputs[2])
                        shifted=fade.outputs[0]
                rescale=n('ShaderNodeVectorMath')
                rescale.operation='SCALE'
                lk(shifted,rescale.inputs[0])
                lk(fn('DIVIDE',luma(original),fn('MAXIMUM',.001,luma(shifted))),rescale.inputs['Scale'])
                light=rescale.outputs['Vector']
            if self.points:
                # Infrequent short groups of cool-white addresses stay
                # on while blue runs across the rest of the same strip.
                # Sum RGB radiance before applying the angular response.
                parts=n('ShaderNodeAttribute')
                parts.attribute_type='GEOMETRY'
                parts.attribute_name=_SPOT
                glint=mul(parts.outputs['Fac'],self.points*41./(step*2.31))
                gain=add(gain,glint)
                part=fn('DIVIDE',glint,fn('MAXIMUM',.00001,gain))
                combined=n('ShaderNodeMixRGB')
                lk(part,combined.inputs[0])
                lk(light,combined.inputs[1])
                combined.inputs[2].default_value=B.srgb('9AD7FF')
                light=combined.outputs[0]
            if RETURNS:
                # Overlapping occupied storeys, no artificial extra plinth.
                # Delay the end runs on one flank. Keep individual guides
                # alive between the lowest fins, grazing the glass.
                w=add(mul(y.outputs['X'],.53),mul(y.outputs['Y'],.848))
                left=smooth(w,-11.,-41.)
                right=smooth(w,9.,49.)
                gate=add(40.8,add(mul(left,18.4),mul(right,9.7)))
                bank=add(gate,mul(8.5,smooth(centre_offset,54.,78.)))
                rise=smooth(sub(z,bank),-3.,9.)
                dim=add(.071,add(mul(.228,rim),mul(.074,left)))
                gain=mul(gain,add(dim,mul(sub(1.,dim),rise)))
            if POCKET:
                # Taper only the underlay at the low central setback.
                trough=mul(smooth(centre_offset,17.,2.),smooth(z,163.,112.))
                gain=mul(gain,sub(1.,mul(.698,trough)))
            if SEATING:
                # Hold the background illumination behind the white turn.
                crossing=mul(smooth(z,132.,183.),smooth(z,309.,262.))
                shoulder=mul(smooth(centre_offset,46.,24.),crossing)
                clamp=add(.22,mul(.42,smooth(d,127.,38.)))
                gain=mul(gain,sub(1.,mul(shoulder,clamp)))
            lk(light,ps.inputs['Emission Color'])
            lk(B.stick_response(t,mul(gain,drive),pos),ps.inputs['Emission Strength'])
            self.diffusers[step]=m
        return self.diffusers[step]

    def address(self,p,n,tier,ends,z0,z1,terminal,cap,lip,edge):
        """Program one finite optical run, using tower coordinates only.

        Hold neighbouring groups in related colours across a level but
        let a different portion of each rounded wing carry the glint.
        """
        z=.5*(z0+z1)
        x,y=B.dot(p,B.ACROSS),B.dot(p,B.LAKE)
        # Correlated in z, slower in depth than along the waterfront.
        # Each section is only 3.2 m. A single value per section keeps
        # all filtered samples on it steady at each instant.
        a=.121*z+.326*x-.149*y+1.13*sin(.062*z+.245*y+.18*x)
        b=.259*z-.465*x+.103*y+.89*cos(.217*x-.133*z-.21*y)
        face=B.norm(B.dot(n,B.LAKE))
        rise=_ramp(272.,483.,z)
        if tier<12:
            reach,index=max((B.dot(p,u),i) for i,u in enumerate(_WINGS))
            turn=1.-_ramp(1.86,11.4,ends[index]-reach)
        else:
            turn=.84*(1.-face)
        # Let the outer glazing read as metal and silver vision panels.
        # Leave a short darker section just below an exposed terrace.
        # A side that continues through the same level is not masked.
        back=B.Z[tier+1]-z
        shade=(1.-_ramp(2.9,18.7 if tier<12 else 10.8,back)) if cap else 0.
        open_side=1.-turn*(.245+.428*(1.-face))
        metal=(1.054+.576*rise)*open_side
        metal*=1.-.764*shade
        metal*=1.-.46*edge
        if lip:
            metal*=.45
        # Leave the broad blue at the foot of the tower, with a deeper
        # recess inside the saddle between the two lake-facing lobes.
        if tier<11:
            metal*=.54+.46*_ramp(2.4,13.5,abs(x))
        if RELIEF and tier<12:
            # Independent setback pockets and a narrow crescent of
            # polished rounding that turns in front of each recess.
            axial=ends[index]-reach
            band=1.-_ramp(1.3,14.,axial)
            light_side=_ramp(-.24,.79,B.dot(n,_WINGS[index]))
            lip_gain=.361+1.62*light_side*light_side
            bulb=band*(1.-_ramp(333.,465.,z))
            metal*=1.-bulb+bulb*lip_gain
            if cap and not lip:
                metal*=.22+.78*_ramp(3.22,15.4,back)
        if FLUTES and RELIEF and tier<8:
            # Two lake-facing tips face different banks. On each, retain
            # a pale bracket facing towards the wing's tip, hold the
            # saddle and the windward return back, taper this accent
            # before the white flight. Same grouping for paired cues.
            collar=(1.-_ramp(122.,172.,z))
            if index==1:faceKey=B.bearing(99.)
            elif index==2:faceKey=B.bearing(164.)
            else:faceKey=B.bearing(130.)
            plane=B.dot(n,faceKey)
            turn_fill=.235+1.07*_ramp(.41,.972,plane)
            ridge=.16+.84*_ramp(3.85,16.,abs(x))
            # Vary by wing respond along each course without imposing
            # light cutouts in projection, or changing the seating of 9.
            lead=.61 if index==1 else 1.17
            if index==2 and axial>3.:lead*=.39+.61*(1.-_ramp(3.,16.,axial))
            glint=.284*(1.-_ramp(1.6,5.1,axial))*_ramp(.365,.70,plane)
            face_gain=max(.033,ridge*(turn_fill*lead+glint))
            metal*=1.+collar*(face_gain-1.)
        self.ripple.append((a,b,metal))
        # Mark a few short, existing V-stick runs. The outside runs
        # repeat with the stack of the fin. Inside, use isolated groups
        # with a fixed, non-periodic-looking distribution. None strobes.
        glint=0.
        if z1-z0>2.15 and not (161.<z<296. and abs(x)<28.):
            if terminal:
                plane=int((z-B.Z[tier])/3.2)
                if (plane+2*tier+(1 if x<0 else 0))%4==1:
                    glint=.52+.33*(.5+.5*cos(.558*z+.181*x))
            else:
                select=sin(1.87*x+.773*y+.64*z)*cos(.948*z-.785*x+.44*y)
                if select>.985:
                    glint=.33+.47*_ramp(.985,1.,select)
        self.sparks.append(glint)

    def carriers(self):
        """Recover actual bracket locations from the built housing mesh.

        Each m.screen block in burj.fin is a single six-sided extrusion.
        The first wall of that prism is always the front, with a 71 mm
        outside edge. Build the diffuser in that local orientation just
        behind the original count. Do not duplicate the active 25 mm rows.
        """
        original=self.b.m.materials[self.b.m.screen]
        for obj in self.b.collection.objects:
            if obj.type!='MESH' or 'tier' not in obj:
                continue
            tier=int(obj['tier'])
            plant=[(lo,hi) for lo,hi,f in B.courses(tier) if f in B.PLANT]
            mesh=obj.data
            slots=[k for k,item in enumerate(mesh.materials) if item==original]
            if not slots:
                continue
            slots_idx=np.empty(len(mesh.polygons),dtype=np.int32)
            mesh.polygons.foreach_get('material_index',slots_idx)
            indices=np.flatnonzero(slots_idx==slots[0])
            if len(indices)%6:
                raise RuntimeError('Unexpected carrier grouping. Check the source tower.')
            stops=self.b.facing[tier]
            rails=self.b.stations[tier]
            if len(stops)!=len(indices)//6 or len(rails)!=len(stops):
                raise RuntimeError('Mismatch between bracket sequence and oriented receivers.')
            # Brackets repeat in each 3.2 m section. The end at each side
            # is an installed fin, measured across the commissioned frontage.
            # Bring its adjoining rail up gently on the way round the curve.
            row={station for station,_,_ in rails}
            edgeA=min(row,key=lambda u:B.dot(u,B.ACROSS))
            edgeB=max(row,key=lambda u:B.dot(u,B.ACROSS))
            ends=tuple(max(B.dot(p,u) for p in self.rings[tier]) for u in _WINGS)
            following=self.rings[tier+1] if tier<26 else None
            setback={p:B.exposed(p,following) for p in row} if following else {}
            for seq,face in enumerate(indices[::6]):
                ia,ib,ic,_=mesh.polygons[int(face)].vertices
                a,b,c=(mesh.vertices[k].co for k in (ia,ib,ic))
                z0,z1=a.z+.019,c.z-.019
                if z1-z0<.065:
                    continue
                if abs(_slope(a,b)-.071)>.0008:
                    raise RuntimeError('Wrong diffuser edge. Check the extrusion orientation.')
                tangent=B.unit(B.minus(b,a))
                normal=B.cw(tangent)
                middle=B.mix(a,b,.5)
                midz=.5*(z0+z1)
                # The first plane lies 22.5 mm ahead of the centre. The
                # count apertures lie 23.16 mm ahead. Stay below those.
                side=B.shift(middle,normal,.000278)
                left=B.shift(side,tangent,-.0244)
                right=B.shift(side,tangent,.0244)
                # Preserve the centre and both wings. The white addresses
                # on this carrier use the same anchored column programme.
                p,blade,lane=rails[seq]
                radial=hypot(*middle)
                projection=max(B.dot(middle,B.bearing(az)) for az in B.AXES)
                strength=.683+.317*B.norm((projection-11.)/18.)
                if tier>=12:
                    strength=.406+.291*B.norm((radial-5.)/12.)
                if tier>=18:
                    strength=.355
                if tier>=23:
                    strength=.275
                # The apparent pitch contracts as a prow turns. Trim the
                # crowded runs before adding the edge, never their spacing.
                strength*=.449+.551*stops[seq]**1.39
                grain=.427+.687*lane
                height=.954+.046*cos(midz*.103+.214*radial)
                if any(lo<=midz<=hi for lo,hi in plant):
                    height*=.837
                step=max(1,int(round(13.*strength*grain*height)))
                dist=min(_slope(p,edgeA),_slope(p,edgeB))
                reach=2.37 if tier<18 else 1.61 if tier<22 else 1.08
                roll=B.norm(1.-dist/reach)
                # Actual rails under the last slab at a retreating wing.
                # Break the return at the end of the light array, 770 m.
                cap=(tier>=3 and following is not None and setback[p])
                top=B.Z[tier+1]
                crest=top-(1.32 if tier<18 else .924)
                ridge=(.815+.185*B.norm(B.dot(blade,B.unit(p))))*roll**1.43
                body_hold,lip_hold=_after(p,blade,lane,tier,ends)
                if ridge>.2:
                    self.rims+=1
                def section(lo,hi,edge,head):
                    if hi-lo<.0001:
                        return
                    # Only a few rows advance at each ledge. One emitting
                    # face on the carrier for each region. No duplicate wall.
                    boost=max(edge,head)
                    minimum=(8.9 if tier<12 else 7.8 if tier<18 else
                             5.42 if tier<23 else 3.35)
                    output=max(step,int(round(minimum*boost*RIM)))
                    self.shell.wall(left,right,lo,hi,self.diffuser(output))
                    self.shell.drive(boost)
                    self.return_values.append(max(body_hold,lip_hold*B.norm(boost*RIM)))
                    self.address(p,blade,tier,ends,lo,hi,p==edgeA or p==edgeB,
                                 cap,head>0.,edge)
                    self.rods+=1
                    self.extent=max(self.extent,hi)
                if cap and z1>crest:
                    section(z0,min(z1,crest),ridge,0.)
                    # Let the lit ends of the actual ledge go round the
                    # front. Cut back the faces toward the recessed core.
                    cap_level=.53+.44*B.norm(B.dot(blade,B.unit(p)))
                    section(max(z0,crest),z1,ridge,cap_level)
                    self.caps+=1
                else:
                    section(z0,z1,ridge,0.)


    def fit(self):
        self.panes=_vision(self.b,self.glass)
        self.lower()
        for i in range(-2,27):
            self.terrace(i)
        self.crown()
        self.blue_rails()
        prefix=len(self.shell.ids)
        self.carriers()
        assembly=self.shell.finish()
        if self.poles!=6 or not self.rods:
            raise RuntimeError('Incomplete optional light assembly.')
        # The diffuser faces come last. Verify their complete run before
        # attaching the programme. Never touch the separate tower meshes.
        mesh=assembly.data
        if len(self.return_values)!=self.rods or len(mesh.polygons)!=prefix+self.rods:
            raise RuntimeError('Blue controller count does not match the optical assembly.')
        data=np.asarray(self.return_values,dtype=np.float32)
        if not np.isfinite(data).all() or data.min()<=0. or data.max()>1.:
            raise RuntimeError('Invalid residual current.')
        if self.release>0.:
            attribute=mesh.attributes.new(name=_RETURN,type='FLOAT',domain='FACE')
            if attribute.name!=_RETURN or len(attribute.data)!=len(mesh.polygons):
                raise RuntimeError('Cannot assign per-face blue falloff.')
            values=np.ones(len(mesh.polygons),dtype=np.float32)
            values[prefix:]=data
            attribute.data.foreach_set('value',values)
            mesh.update()
        if self.flow:
            ripple=np.zeros((len(mesh.polygons),3),dtype=np.float32)
            ripple[prefix:]=self.ripple
            _channel(mesh,_WATER,ripple)
        if self.points:
            sparks=np.zeros(len(mesh.polygons),dtype=np.float32)
            sparks[prefix:]=self.sparks
            _channel(mesh,_SPOT,sparks)
        if self.flow or self.points:
            mesh.update()
        self.collection['point_runs']=int(np.count_nonzero(self.sparks)) if self.points else 0
        self.collection['ripple_runs']=len(self.ripple) if self.flow else 0
        self.collection['release_mix']=self.release
        self.collection['vision_units_angled']=self.panes
        self.collection['cove_sections']=self.rail_sections
        self.collection['cove_levels']=str(self.lit_levels)
        self.collection['cove_length_m']=self.rail_m
        self.collection['ledge_setting']=self.ledges
        self.collection['glass_setting']=self.glass
        self.collection['ripple_setting']=self.flow
        self.collection['point_setting']=self.points
        self.collection['release_faces']=self.rods
        self.collection['release_hold_p10_median_p90']=list(map(float,np.percentile(data,[10,50,90])))
        self.collection['release_intervals_m']=[22.,140.,228.]
        self.collection['fixtures']=str(self.rank)
        self.collection['physical_brackets']=self.instances
        self.collection['aimed_terraces']=str(self.fans)
        self.collection['longest_elliptical_throw_m']=self.longest
        self.collection['low_drive_housings']=self.rods
        self.collection['active_front_top_m']=self.extent
        self.collection['turned_edge_runs']=self.rims
        self.collection['setback_turns']=self.caps
        self.collection['edge_lighting']=float(RIM)
        self.collection['new_faces']=self.polygons
        self.collection['new_vertices']=self.vertices
        print('GULF OPTICS',dict(self.collection.items()),flush=True)


def install():
    """Call once after burj.build(). The default cue holds from frame 0.

    Returns the new collection. The assembly is independent of the original
    light controls. Omit this module entirely for the unmodified comparison.
    """
    global _STATE
    B._cloud()
    rig=B._CURRENT
    if rig is None:
        raise RuntimeError('Build the tower before installing its lights.')
    if _STATE is not None and _STATE.b is rig:
        return _STATE.collection
    state=_House(rig)
    state.fit()
    _STATE=state
    return cue(0)


def cue(f):
    """Apply after burj.illuminate, at local Nine exposure f=0..23.

    The architectural setting remains steady. The integer or subframe
    position drives the original rising crest unaltered. The original night
    control gates all new lights. Original display off also extinguishes
    the dim background. Only the new circuit multipliers above are read.
    """
    B._cloud()
    s=_STATE
    if s is None or s.b is not B._CURRENT:
        raise RuntimeError('Install these lights on the current tower first.')
    night=float(s.root['night'])
    media=float(s.root['display_drive'])
    settings=(RAKE,PINNACLE,RAKE*UPPER,RAKE*UPPER*LONG_THROW)
    for lamp,power,index in s.heads:
        lamp.energy=power*night*settings[index]
    for owner,prop,power in s.arch:
        setattr(owner,prop,power*night*RAKE)
    progress=max(0.,min(1.,(f+3.6)/27.6))
    toe=862.*(progress**1.288)-7.
    for wall in s.front:wall.default_value=toe
    for socket,power in s.boards:
        socket.default_value=power*night*media*UNDERDRIVE
    # The blocks within the count share the programme. A cold front
    # advances through the white channels as the blue travels up the
    # same fitted sticks. No second numeral or change in registered shape.
    for mix,bank,base,high in s.b.palette:
        z=146.+(bank+.5)*10.5
        d=z+10.-toe
        pulse=B.norm((d+156.)/147.)*B.norm((78.-d)/64.)
        pulse=pulse*pulse*(3.-2.*pulse)
        tint=B.norm(TINT*night*media*UNDERDRIVE/1.24)
        wash=pulse*tint
        for node,value in ((mix.inputs[1],base),(mix.inputs[2],high)):
            node.default_value=(value[0]*(1.-.288*wash),
                                value[1]*(1.-.138*wash),
                                value[2]*(1.+.381*wash),1.)
    s.collection['local_time_s']=float(f)/24.
    s.collection['architectural_drive']=night*RAKE
    s.collection['mast_drive']=night*PINNACLE
    s.collection['upper_drive']=night*RAKE*UPPER
    s.collection['upper_long_drive']=night*RAKE*UPPER*LONG_THROW
    s.collection['diffuser_drive']=night*media*UNDERDRIVE
    s.collection['count_tint']=float(TINT)
    return s.collection
