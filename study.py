"""Build an editable two-second Blender study. No rendering or network access."""
import sys
from pathlib import Path
import bpy
from math import pi, tau, sin, cos
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from countdown import FPS, CUT, cells

target = ROOT / "countdown.blend"
if target.exists():
    raise FileExistsError("Move countdown.blend before building again")
scene = bpy.data.scenes.new("Eight into seven")
bpy.context.window.scene = scene
scene.frame_start, scene.frame_end = 1, 2*FPS
scene.render.fps = FPS
scene.render.resolution_x = scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Night")
scene.world.color = (.002, .003, .009)
camera = bpy.data.objects.new("Front", bpy.data.cameras.new("Front"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (0, -10, 0)
camera.rotation_euler = (pi/2, 0, 0)
camera.data.type = "ORTHO"
camera.data.ortho_scale = 5.3

# One mesh with a face for each crystal. Store both light levels per face.
verts, faces, levels = [], [], []
for xyz, tier, eight, seven in cells():
    point = Vector(xyz)
    normal = point.normalized()
    u = normal.cross(Vector((0, 0, 1))).normalized()
    v = normal.cross(u)
    radius = (.0381, .0762, .1016)[tier] / 2
    faces.append(tuple(range(len(verts), len(verts)+12)))
    for step in range(12):
        angle = tau * step / 12
        verts.append(tuple(point + radius*(cos(angle)*u + sin(angle)*v)))
    levels.append((eight, seven))

mesh = bpy.data.meshes.new("Crystal addresses")
mesh.from_pydata(verts, [], faces)
mesh.update()
for i, name in enumerate(("Eight", "Seven")):
    attr = mesh.attributes.new(name, "FLOAT", "FACE")
    attr.data.foreach_set("value", [pair[i] for pair in levels])
ball = bpy.data.objects.new("5280 crystals", mesh)
scene.collection.objects.link(ball)
mat = bpy.data.materials.new("Count")
mesh.materials.append(mat)
mat.use_nodes = True
tree = mat.node_tree
tree.nodes.clear()
new, link = tree.nodes.new, tree.links.new
mix = new("ShaderNodeMixRGB")
mix.location = (-300, 0)
for i, name in enumerate(("Eight", "Seven")):
    node = new("ShaderNodeAttribute")
    node.attribute_name = name
    node.location = (-560, 100-240*i)
    link(node.outputs["Fac"], mix.inputs[i+1])
for frame, value in [(CUT, 0.), (CUT+1, 1.)]:
    mix.inputs[0].default_value = value
    mix.inputs[0].keyframe_insert(data_path="default_value", frame=frame)
palette = new("ShaderNodeValToRGB")
palette.location = (-60, 0)
palette.color_ramp.elements[0].color = (.035, .065, .18, 1)
palette.color_ramp.elements[1].color = (5, 4.2, 3.2, 1)
link(mix.outputs[0], palette.inputs[0])
emission = new("ShaderNodeEmission")
emission.location = (250, 0)
link(palette.outputs[0], emission.inputs[0])
output = new("ShaderNodeOutputMaterial")
output.location = (470, 0)
link(emission.outputs[0], output.inputs["Surface"])
# Opaque core hides the rear hemisphere.
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.83)
core = bpy.context.object
core.parent = ball
for frame in range(1, 2*FPS+1):
    ball.location.z = .4572 * ((2*FPS+1)/2 - frame) / FPS
    ball.keyframe_insert(data_path="location", frame=frame)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(target), check_existing=False)
