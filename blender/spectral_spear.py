"""Original 'spectral barbed spear' model: builds the mesh, saves a .blend,
exports a .glb and renders a preview PNG.

Run with:  python3 spectral_spear.py   (bpy module)
      or:  blender --background --python spectral_spear.py
"""
import math
import os
import bpy

OUT = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
parts = []


def material(name, color, metallic=0.0, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def add(obj, mat, smooth=True):
    obj.data.materials.append(mat)
    if smooth:
        bpy.ops.object.shade_smooth()
    parts.append(obj)
    return obj


M_SHAFT = material("Shaft", (0.05, 0.07, 0.07), metallic=0.6, rough=0.35)
M_WRAP = material("Wrap", (0.12, 0.18, 0.17), rough=0.8)
M_METAL = material("Metal", (0.35, 0.42, 0.40), metallic=1.0, rough=0.25)
M_GLOW = material("SpectralGlow", (0.05, 0.35, 0.3), metallic=0.2, rough=0.2,
                  emit=(0.15, 0.9, 0.7), strength=2.0)

# Shaft (along +Z)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.045, depth=3.0, location=(0, 0, 1.5))
add(bpy.context.active_object, M_SHAFT)

# Grip wraps
for i in range(10):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.012,
                                     location=(0, 0, 1.1 + i * 0.045))
    add(bpy.context.active_object, M_WRAP)

# Metal collars
for z, r in ((1.05, 0.06), (1.58, 0.06), (2.98, 0.075)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=0.05, location=(0, 0, z))
    add(bpy.context.active_object, M_METAL)

# Socket (tapered cone linking shaft to blade)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.075, radius2=0.035, depth=0.22,
                                location=(0, 0, 3.11))
add(bpy.context.active_object, M_METAL)

# Blade: 4-sided cone flattened into a diamond cross-section
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.16, radius2=0.0, depth=0.9,
                                location=(0, 0, 3.67))
blade = bpy.context.active_object
blade.scale = (1.0, 0.18, 1.0)
blade.rotation_euler = (0, 0, math.radians(45))
bpy.ops.object.transform_apply(rotation=True, scale=True)
add(blade, M_GLOW, smooth=False)

# Barbs: backward-pointing hooks on both sides of the blade base
for side in (1, -1):
    for k, (z, length) in enumerate(((3.38, 0.32), (3.58, 0.24))):
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.035, radius2=0.0, depth=length,
                                        location=(side * (0.13 + 0.03 * (1 - k)), 0, z))
        barb = bpy.context.active_object
        barb.scale = (1.0, 0.35, 1.0)
        # tip points down and outward
        barb.rotation_euler = (0, math.radians(side * 155), 0)
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        add(barb, M_GLOW, smooth=False)

# Spectral rings floating around the socket
for z, r in ((3.0, 0.13), (3.2, 0.10)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.006, location=(0, 0, z))
    add(bpy.context.active_object, M_GLOW)

# Butt spike
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.05, radius2=0.0, depth=0.22,
                                location=(0, 0, -0.11), rotation=(math.pi, 0, 0))
add(bpy.context.active_object, M_METAL)

# Join everything into one object
bpy.ops.object.select_all(action='DESELECT')
for p in parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
spear = bpy.context.active_object
spear.name = "SpectralSpear"
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
spear.location = (0, 0, 0)
spear.rotation_euler = (0, math.radians(50), 0)  # diagonal pose for the render

# Camera aimed at the spear's midpoint
target = bpy.data.objects.new("Target", None)
scene.collection.objects.link(target)
target.location = (0, 0, 0)
bpy.ops.object.camera_add(location=(0, -6.5, 0.4))
cam = bpy.context.active_object
cam.data.lens = 45
c = cam.constraints.new('TRACK_TO')
c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
scene.camera = cam

# Lighting: key + teal rim
bpy.ops.object.light_add(type='AREA', location=(-2, -4, 5))
key = bpy.context.active_object
key.data.energy, key.data.size = 600, 4
key.constraints.new('TRACK_TO').target = target
bpy.ops.object.light_add(type='AREA', location=(4, 3, 2))
rim = bpy.context.active_object
rim.data.energy, rim.data.color = 300, (0.4, 1.0, 0.85)
rim.constraints.new('TRACK_TO').target = target

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.008, 0.015, 0.018, 1)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 64
scene.render.resolution_x, scene.render.resolution_y = 1200, 800
scene.render.filepath = os.path.join(OUT, "spectral_spear.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "spectral_spear.blend"))
bpy.ops.object.select_all(action='DESELECT')
spear.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "spectral_spear.glb"), use_selection=True)
bpy.ops.render.render(write_still=True)
print("done")
