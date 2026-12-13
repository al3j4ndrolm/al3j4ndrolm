"""Create a circle in Blender, save it as a .blend file and render a PNG.

Run with:  python3 make_circle.py   (bpy module)
      or:  blender --background --python make_circle.py
"""
import os
import bpy

OUT = os.path.dirname(os.path.abspath(__file__))

# Start from an empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Circle: filled disc mesh (radius 1, 64 vertices)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.0, fill_type='NGON', location=(0, 0, 0))
circle = bpy.context.active_object
circle.name = "Circle"

mat = bpy.data.materials.new("CircleMat")
mat.diffuse_color = (0.1, 0.45, 0.9, 1.0)
if hasattr(mat, "use_nodes"):
    mat.use_nodes = True
# Emission shader = exact flat color, unaffected by lighting
nt = mat.node_tree
nt.nodes.clear()
emit = nt.nodes.new("ShaderNodeEmission")
emit.inputs["Color"].default_value = (0.1, 0.45, 0.9, 1.0)
out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
circle.data.materials.append(mat)

# Top-down orthographic camera
bpy.ops.object.camera_add(location=(0, 0, 5))
cam = bpy.context.active_object
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 2.6
scene.camera = cam

# Light
bpy.ops.object.light_add(type='SUN', location=(0, 0, 5))
bpy.context.active_object.data.energy = 3.0

# World background
world = bpy.data.worlds.new("World")
scene.world = world
if hasattr(world, "use_nodes"):
    world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)

# Render settings
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.device = 'CPU'
scene.render.resolution_x = scene.render.resolution_y = 800
scene.view_settings.view_transform = "Standard"
scene.render.filepath = os.path.join(OUT, "circle.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "circle.blend"))
bpy.ops.render.render(write_still=True)
print("Saved circle.blend and circle.png to", OUT)
