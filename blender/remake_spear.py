"""Rebuild of the user's spear model.

Standard hard-surface workflow:
  * Blade  = 2D outline -> Solidify (thickness) -> Bevel (sharp edge).
  * Shaft  = side profile revolved around the axis (lathe), giving the
             collars, knot and butt spike in one clean mesh.

Units: the outline was traced in pixels from the reference and scaled by S.
Local frame: spear axis = +Z (u), blade width = +X (v).
Run:  python3 remake_spear.py   or   blender --background --python remake_spear.py
"""
import math
import os
import bpy

OUT = os.path.dirname(os.path.abspath(__file__))
S = 0.01  # px -> metres

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- blade
# (u, v) points, counter-clockwise around the outline
arc_c, arc_r = (112, -17), 26           # the crescent cut-out
arc = [(arc_c[0] + arc_r * math.cos(math.radians(a)),
        arc_c[1] + arc_r * math.sin(math.radians(a))) for a in range(60, 351, 15)]

BLADE = (
    [(2, 12), (25, 18), (44, 40), (42, 26), (58, 20),          # side spike
     (85, 24), (115, 30), (138, 26), (128, 16)]                 # upper horn
    + arc                                                       # crescent
    + [(148, -10), (165, 8), (200, 9), (250, 6), (307, -3),     # main blade, tip
       (270, -10), (220, -22), (170, -40), (130, -58), (95, -66),
       (60, -64), (30, -60), (-6, -56),                         # back-swept hook
       (12, -44), (16, -30), (2, -14)]
)

verts = [(v * S, 0.0, u * S) for u, v in BLADE]
mesh = bpy.data.meshes.new("Blade")
mesh.from_pydata(verts, [], [list(range(len(verts)))])
blade = bpy.data.objects.new("Blade", mesh)
scene.collection.objects.link(blade)

sol = blade.modifiers.new("Solidify", 'SOLIDIFY')
sol.thickness, sol.offset = 0.09, 0.0
bev = blade.modifiers.new("Bevel", 'BEVEL')
bev.width, bev.segments, bev.limit_method = 0.04, 1, 'ANGLE'
bpy.context.view_layer.objects.active = blade
blade.select_set(True)
bpy.ops.object.modifier_apply(modifier="Solidify")
bpy.ops.object.modifier_apply(modifier="Bevel")
bpy.ops.object.shade_flat()

# ---------------------------------------------------------------- shaft (lathe)
# (u, radius) from butt tip up to the blade collar
PROFILE = [
    (-376, 0), (-330, 11), (-318, 8), (-310, 5),                # butt spike
    (-300, 9), (-290, 12), (-280, 9), (-272, 5),                # butt collar
    (-185, 5), (-178, 10), (-174, 12), (-170, 10), (-163, 5),   # middle knot
    (-45, 5), (-35, 9), (-24, 16), (-16, 10), (-10, 8),         # top collar
    (-2, 13), (6, 9), (10, 0),
]
SEG = 32
sv, sf, rings = [], [], []
for u, r in PROFILE:
    if r == 0:
        rings.append([len(sv)])
        sv.append((0, 0, u * S))
    else:
        ring = []
        for i in range(SEG):
            a = 2 * math.pi * i / SEG
            ring.append(len(sv))
            sv.append((r * S * math.cos(a), r * S * math.sin(a), u * S))
        rings.append(ring)
for A, B in zip(rings, rings[1:]):
    for i in range(SEG):
        j = (i + 1) % SEG
        if len(A) == 1:
            sf.append([A[0], B[j], B[i]])
        elif len(B) == 1:
            sf.append([A[i], A[j], B[0]])
        else:
            sf.append([A[i], A[j], B[j], B[i]])
smesh = bpy.data.meshes.new("Shaft")
smesh.from_pydata(sv, [], sf)
smesh.validate()
shaft = bpy.data.objects.new("Shaft", smesh)
scene.collection.objects.link(shaft)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = shaft
shaft.select_set(True)
bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- join + material
mat = bpy.data.materials.new("Clay")
mat.use_nodes = True
p = mat.node_tree.nodes["Principled BSDF"]
p.inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1)
p.inputs["Roughness"].default_value = 0.55
for o in (blade, shaft):
    o.data.materials.append(mat)

bpy.ops.object.select_all(action='DESELECT')
blade.select_set(True)
shaft.select_set(True)
bpy.context.view_layer.objects.active = shaft
bpy.ops.object.join()
spear = bpy.context.active_object
spear.name = "Spear"
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
spear.location = (0, 0, 0)
spear.rotation_euler = (0, math.radians(-45), 0)   # tip to the upper-left

# ---------------------------------------------------------------- camera, lights, render
target = bpy.data.objects.new("Target", None)
scene.collection.objects.link(target)
bpy.ops.object.camera_add(location=(1.5, -11, 1.5))
cam = bpy.context.active_object
cam.data.lens = 68
c = cam.constraints.new('TRACK_TO')
c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
scene.camera = cam

bpy.ops.object.light_add(type='AREA', location=(-4, -6, 6))
key = bpy.context.active_object
key.data.energy, key.data.size = 350, 5
key.constraints.new('TRACK_TO').target = target

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

scene.view_settings.view_transform = "Standard"
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 64
scene.render.resolution_x = scene.render.resolution_y = 1000
scene.render.filepath = os.path.join(OUT, "remake_spear.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "remake_spear.blend"))
bpy.ops.object.select_all(action='DESELECT')
spear.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "remake_spear.glb"), use_selection=True)
bpy.ops.render.render(write_still=True)
print("done")
