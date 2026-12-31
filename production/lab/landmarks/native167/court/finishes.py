"""Read-only Cycles shader outputs for the original visible building surfaces."""
from plan import verified, require, P
verified()
import bpy
import numpy as np
import OpenImageIO as oi
import coats
from functools import lru_cache

# No whole-scene material selection. In particular the net, lamp holders,
# glass, horn, figures, sky and room photographs are excluded.
MESHES = {
    'Two uneven hooks', 'The next flat', 'Wiring by the old landing',
    'Timber', 'Bronze and rolled steel', 'Little lime parapet',
    'Return of a tiled eave', 'Warm eave opposite', 'Early kitchen light',
    'Rain pipe', 'Fan enclosure', 'Impeller',
    'Blue','Basil','Heart vine','Geraniums',
}
FIELDS = ('Lime165', 'Pine165', 'Iron165', 'Cotton166', 'Leaf166', 'Petal166')
calibration = {}


@lru_cache(None)
def scan(name):
    path = P.cwd() / 'assets/material' / (name + '_2k.jpg')
    image = bpy.data.images.load(str(path), check_existing=True)
    if '_rough' in name:
        image.colorspace_settings.name = 'Non-Color'
    # The same fixed normalisation for every exposure, from the source scan.
    f = oi.ImageInput.open(str(path))
    require(f is not None, 'Missing surface scan ' + name)
    x = f.read_image(format=oi.UINT8)[::6, ::6].astype('f') / 255.
    f.close()
    if name.endswith('_diff'):
        x = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055)**2.4)
    y = x[:, :, 0] if x.shape[-1] == 1 else x[:, :, :3] @ np.array([.2126, .7152, .0722])
    mean, spread = float(y.mean()), max(.009, float(y.std()))
    calibration[name] = dict(mean=mean, spread=spread, colour_space=image.colorspace_settings.name)
    return image, mean, spread


def kind(m):
    if not m or not m.use_nodes:
        return None
    if m.name.startswith('Limed facade ') and m.name != 'Limed facade CFD5C9':
        return FIELDS[0]
    if m.name.startswith('An old window '):
        return FIELDS[1]
    if m.name.startswith('Window finish'):
        bs = m.node_tree.nodes.get('Principled BSDF')
        if bs and bs.inputs['Metallic'].default_value >= .30:
            return FIELDS[2]
    if m.name.startswith('Voile'):
        return FIELDS[3]
    if m.name.startswith('Foliage'):
        return FIELDS[4]
    if m.name.startswith('Petal'):
        return FIELDS[5]
    return None


def write_aov(m, field):
    tree = m.node_tree
    new, link = tree.nodes.new, tree.links.new
    surface = tree.nodes['Material Output'].inputs['Surface']
    original = surface.links[0].from_socket

    def mathnode(op, *terms, clamp=False):
        n = new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for s, value in zip(n.inputs, terms):
            if isinstance(value, (int, float)):
                s.default_value = value
            else:
                link(value, s)
        return n.outputs[0]

    def normalise(x, mean, sigma):
        scale = .5 / (2.32 * sigma)
        return mathnode('MULTIPLY_ADD', x, scale, .5 - mean * scale, clamp=True)

    def mapped(coord, scale, offset):
        n = new('ShaderNodeMapping')
        link(coord, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Location'].default_value = offset
        return n.outputs[0]

    def measured(name, vector):
        if name in (coats.RED,coats.BLUE,coats.SKIM,coats.STONE,coats.YARN):
            img,info=coats.plate(name,'diff')
            mean, sigma=info['mean'], max(.006,info['spread'])
        else:
            img, mean, sigma = scan(name)
        n = new('ShaderNodeTexImage')
        n.image = img
        n.interpolation = 'Linear'
        link(vector, n.inputs['Vector'])
        grey = new('ShaderNodeRGBToBW')
        link(n.outputs['Color'], grey.inputs[0])
        return normalise(grey.outputs[0], mean, sigma)

    def deposit(vector, strength):
        n = new('ShaderNodeTexNoise')
        link(vector, n.inputs['Vector'])
        n.inputs['Scale'].default_value = 1.
        n.inputs['Detail'].default_value = strength
        n.inputs['Roughness'].default_value = .525
        return normalise(n.outputs[0], .5, .087)

    def interpolate(a, b, weight):
        return mathnode('ADD', mathnode('MULTIPLY', a, 1. - weight), mathnode('MULTIPLY', b, weight))

    coords = new('ShaderNodeTexCoord')
    if field in FIELDS[:2]:
        # The Carpenter's UVs are in local metres on the actual returns.
        # Retain the old random offset across all lighting and camera setups.
        mapping = next(n for n in tree.nodes if n.type == 'MAPPING')
        u, v, _ = mapping.inputs['Location'].default_value
        uv = coords.outputs['UV']
        if field == FIELDS[0]:
            hue=m.name.split()[-1].split('.')[0]
            red=measured(coats.holder(hue),mapped(uv,*coats.wall_uv(hue,u,v)))
            green=measured(coats.SKIM,mapped(uv,(.3125,.3125,1.),(.241-u,v+.223,0.)))
        else:
            # Anisotropic grain follows the original joinery, including each
            # leaf of the old moving door. Roughness shares the same UV sample.
            red = measured('coated_pine_diff', mapping.outputs[0])
            finer = mapped(uv, (.798, .392, 1.), (v+.16, .131-u, 0.))
            fibre = measured('coated_pine_diff', finer)
            lacquer = measured('coated_pine_rough', finer)
            green = interpolate(fibre, mathnode('SUBTRACT', 1., lacquer), .316)
    elif field == 'Cotton166':
        uv = coords.outputs['UV']
        red = measured(coats.YARN,mapped(uv,(2.235/.2636,2.199/.2638,1.),(.237,.721,0.)))
        green = deposit(mapped(uv,(16.4,1.71,1.),(.42,.18,.1)),1.13)
    elif field in ('Leaf166','Petal166'):
        attr = new('ShaderNodeAttribute')
        attr.attribute_name = 'Midrib166'
        split = new('ShaderNodeSeparateXYZ')
        link(attr.outputs['Vector'], split.inputs[0])
        green = split.outputs[2]
        red = interpolate(split.outputs[1], green, .19)
    else:
        # Subtle oxidation in local metres on the old bars and rain pipes.
        space = coords.outputs['Object']
        red = deposit(mapped(space, (11.1, 9.8, 7.92), (.43, .625, .17)), 3.2)
        green = deposit(mapped(space, (33.2, 27.4, 4.82), (.19, .28, .33)), 2.4)

    # Only the camera's first opaque hit is eligible. Glass, reflected
    # views, all secondary bounce paths and every light are ineligible.
    path = new('ShaderNodeLightPath')
    direct = mathnode('MULTIPLY', path.outputs['Is Camera Ray'],
                      mathnode('LESS_THAN', path.outputs['Transparent Depth'], .5))
    values = new('ShaderNodeCombineXYZ')
    link(mathnode('MULTIPLY', red, direct), values.inputs[0])
    link(mathnode('MULTIPLY', green, direct), values.inputs[1])
    link(direct, values.inputs[2])
    aov = new('ShaderNodeOutputAOV')
    if hasattr(aov, 'aov_name'):
        aov.aov_name = field
    else:
        aov.name = field
    link(values.outputs[0], aov.inputs['Color'])
    require(surface.links[0].from_socket == original, 'Beauty shader changed.')


def install():
    layer = bpy.context.view_layer
    for field in FIELDS:
        a = layer.aovs.add()
        a.name = field
        a.type = 'COLOR'
    # Separate slots prevent a shared alloy from reaching the count assembly.
    old_objects = {o.name for o in bpy.data.objects}
    selected, copies = {}, {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.name.split('.')[0] not in MESHES:
            continue
        require(ob.data.users == 1, 'Unexpected linked mesh ' + ob.name)
        if ob.name.split('.')[0] in ('Heart vine','Basil','Geraniums'):
            coats.blade_coordinates(ob)
        for j, material in enumerate(ob.data.materials):
            field = kind(material)
            if not field:
                continue
            if material not in copies:
                copy = material.copy()
                write_aov(copy, field)
                coats.coat(copy, material.name, field)
                copies[material] = copy
            ob.data.materials[j] = copies[material]
            selected.setdefault(ob.name, []).append((material.name, field))
    found = {a for items in selected.values() for _, a in items}
    require(old_objects == {o.name for o in bpy.data.objects}
            and set(FIELDS[:5]).issubset(found)
            and {'The next flat', 'The next flat.001', 'Two uneven hooks'}.issubset(selected),
            'Unexpected scene or a finish was missing.')
    bpy.context.view_layer.update()
    return dict(surfaces=selected, scans=calibration, photography=coats.stocks, copied_materials=len(copies),
                coated=coats.materials, fields=sorted(found))
