"""Realistic version of the user's spear: sharpened steel blade, wood shaft,
blackened-iron fittings, leather grip wrap, HDRI-lit studio render on black.

Techniques (standard Blender hard-surface / look-dev practice):
  * Blade edge: outline face -> two insets with depth (bmesh) -> Mirror on Y.
    The outline stays at zero thickness, so the blade has a real cutting edge
    and a raised centre.
  * Shaft: lathe (revolved profile); faces tagged wood / metal per segment.
  * Grip: helix curve with bevel depth, converted to mesh.
  * Materials: Principled BSDF with procedural noise/wave for roughness
    variation, grain and bump (no image textures needed).
  * Lighting: HDRI for reflections + area rim lights; camera rays see black.
Run:  python3 realistic_spear.py   or   blender --background --python realistic_spear.py
"""
import math
import os
import bpy  # must come before bmesh
import bmesh

OUT = os.path.dirname(os.path.abspath(__file__))
S = 0.01  # px -> metres
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ------------------------------------------------------------------ materials
def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]


def noise_ramp(nt, scale, lo, hi, detail=8.0, stretch=(1, 1, 1)):
    """Noise -> ColorRamp(lo..hi). Returns the ramp's Color output."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (lo, lo, lo, 1)
    rp.color_ramp.elements[1].color = (hi, hi, hi, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    return rp.outputs["Color"], nz


def add_bump(nt, bsdf, height_socket, strength):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = 0.002
    nt.links.new(height_socket, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


# Steel: brushed along the blade (noise stretched on Z) + fine pitting bump
STEEL, nt, b = principled("Steel")
b.inputs["Base Color"].default_value = (0.62, 0.62, 0.64, 1)
b.inputs["Metallic"].default_value = 1.0
rough, _ = noise_ramp(nt, 60, 0.14, 0.32, stretch=(6, 6, 0.4))
nt.links.new(rough, b.inputs["Roughness"])
_, pit = noise_ramp(nt, 900, 0, 1, detail=2)
add_bump(nt, b, pit.outputs["Fac"], 0.08)

# Blackened iron fittings
IRON, nt, b = principled("BlackenedIron")
b.inputs["Base Color"].default_value = (0.16, 0.15, 0.14, 1)
b.inputs["Metallic"].default_value = 1.0
rough, nz = noise_ramp(nt, 25, 0.3, 0.6)
nt.links.new(rough, b.inputs["Roughness"])
add_bump(nt, b, nz.outputs["Fac"], 0.15)

# Wood shaft: wave bands across X give grain running along the shaft
WOOD, nt, b = principled("Wood")
tc = nt.nodes.new("ShaderNodeTexCoord")
wv = nt.nodes.new("ShaderNodeTexWave")
wv.bands_direction = 'X'
wv.inputs["Scale"].default_value = 18
wv.inputs["Distortion"].default_value = 6
wv.inputs["Detail"].default_value = 6
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (0.045, 0.022, 0.010, 1)
cr.color_ramp.elements[1].color = (0.16, 0.085, 0.038, 1)
nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.5
add_bump(nt, b, wv.outputs["Fac"], 0.05)

# Leather wrap
LEATHER, nt, b = principled("Leather")
b.inputs["Base Color"].default_value = (0.055, 0.03, 0.018, 1)
rough, nz = noise_ramp(nt, 400, 0.5, 0.8, detail=4)
nt.links.new(rough, b.inputs["Roughness"])
add_bump(nt, b, nz.outputs["Fac"], 0.25)


def shade_by_angle(obj, deg=30):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))


# ------------------------------------------------------------------ blade
arc_c, arc_r = (112, -17), 26
arc = [(arc_c[0] + arc_r * math.cos(math.radians(a)),
        arc_c[1] + arc_r * math.sin(math.radians(a))) for a in range(60, 351, 10)]
BLADE = (
    [(2, 12), (25, 18), (44, 40), (42, 26), (58, 20),
     (85, 24), (115, 30), (138, 26), (128, 16)]
    + arc
    + [(148, -10), (165, 8), (200, 9), (250, 6), (307, -3),
       (270, -10), (220, -22), (170, -40), (130, -58), (95, -66),
       (60, -64), (30, -60), (-6, -56),
       (12, -44), (16, -30), (2, -14)]
)
bm = bmesh.new()
face = bm.faces.new([bm.verts.new((v * S, 0.0, u * S)) for u, v in BLADE])
bm.normal_update()
# inset_individual (not inset_region): a lone face has no neighbours, so
# inset_region would only move it instead of building the bevel faces.
bmesh.ops.inset_individual(bm, faces=[face], thickness=0.022, depth=0.022, use_even_offset=True)  # edge bevel
bmesh.ops.inset_individual(bm, faces=[face], thickness=0.018, depth=0.010, use_even_offset=True)  # centre rise
bmesh.ops.triangulate(bm, faces=[face])   # concave n-gon -> clean triangles
mesh = bpy.data.meshes.new("Blade")
bm.to_mesh(mesh)
bm.free()
blade = bpy.data.objects.new("Blade", mesh)
scene.collection.objects.link(blade)
mir = blade.modifiers.new("Mirror", 'MIRROR')
mir.use_axis = (False, True, False)
mir.use_mirror_merge, mir.merge_threshold = True, 0.0005
bpy.context.view_layer.objects.active = blade
blade.select_set(True)
bpy.ops.object.modifier_apply(modifier="Mirror")
blade.data.materials.append(STEEL)
shade_by_angle(blade, 25)

# ------------------------------------------------------------------ shaft (lathe)
PROFILE = [
    (-376, 0), (-330, 11), (-318, 8), (-310, 5),
    (-300, 9), (-290, 12), (-280, 9), (-272, 5),
    (-185, 5), (-178, 10), (-174, 12), (-170, 10), (-163, 5),
    (-45, 5), (-35, 9), (-24, 16), (-16, 10), (-10, 8),
    (-2, 13), (6, 9), (10, 0),
]
SHAFT_R = 5
SEG = 48
sv, sf, smat, rings = [], [], [], []
for u, r in PROFILE:
    if r == 0:
        rings.append([len(sv)])
        sv.append((0, 0, u * S))
    else:
        rings.append(list(range(len(sv), len(sv) + SEG)))
        sv += [(r * S * math.cos(2 * math.pi * i / SEG),
                r * S * math.sin(2 * math.pi * i / SEG), u * S) for i in range(SEG)]
for k, (A, B) in enumerate(zip(rings, rings[1:])):
    wood = PROFILE[k][1] == SHAFT_R and PROFILE[k + 1][1] == SHAFT_R
    for i in range(SEG):
        j = (i + 1) % SEG
        if len(A) == 1:
            sf.append([A[0], B[j], B[i]])
        elif len(B) == 1:
            sf.append([A[i], A[j], B[0]])
        else:
            sf.append([A[i], A[j], B[j], B[i]])
        smat.append(0 if wood else 1)
smesh = bpy.data.meshes.new("Shaft")
smesh.from_pydata(sv, [], sf)
smesh.validate()
for poly, mi in zip(smesh.polygons, smat):
    poly.material_index = mi
shaft = bpy.data.objects.new("Shaft", smesh)
scene.collection.objects.link(shaft)
shaft.data.materials.append(WOOD)
shaft.data.materials.append(IRON)
shade_by_angle(shaft, 50)

# ------------------------------------------------------------------ leather grip (helix)
GRIP_START, GRIP_END, TUBE_R, PITCH = -150 * S, -60 * S, 0.011, 0.024
turns = (GRIP_END - GRIP_START) / PITCH
n = int(turns * 24)
curve = bpy.data.curves.new("Grip", 'CURVE')
curve.dimensions = '3D'
curve.bevel_depth, curve.bevel_resolution = TUBE_R, 3
sp = curve.splines.new('POLY')
sp.points.add(n)
hr = SHAFT_R * S + TUBE_R * 0.8
for i in range(n + 1):
    t = i / n
    a = t * turns * 2 * math.pi
    sp.points[i].co = (hr * math.cos(a), hr * math.sin(a), GRIP_START + t * (GRIP_END - GRIP_START), 1)
grip = bpy.data.objects.new("Grip", curve)
scene.collection.objects.link(grip)
grip.data.materials.append(LEATHER)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = grip
grip.select_set(True)
bpy.ops.object.convert(target='MESH')
grip = bpy.context.active_object
shade_by_angle(grip, 60)

# ------------------------------------------------------------------ join
bpy.ops.object.select_all(action='DESELECT')
for o in (blade, shaft, grip):
    o.select_set(True)
bpy.context.view_layer.objects.active = shaft
bpy.ops.object.join()
spear = bpy.context.active_object
spear.name = "Spear"
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
spear.location = (0, 0, 0)
spear.rotation_euler = (math.radians(8), math.radians(-45), math.radians(-12))

# ------------------------------------------------------------------ world: HDRI reflections, black to camera
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(
    bpy.utils.system_resource('DATAFILES', path='studiolights/world'), "studio.exr"))
bg_hdri = wn.new("ShaderNodeBackground")
bg_hdri.inputs["Strength"].default_value = 1.2
bg_black = wn.new("ShaderNodeBackground")
bg_black.inputs["Color"].default_value = (0, 0, 0, 1)
lp = wn.new("ShaderNodeLightPath")
mix = wn.new("ShaderNodeMixShader")
out = wn.new("ShaderNodeOutputWorld")
wl.new(env.outputs["Color"], bg_hdri.inputs["Color"])
wl.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
wl.new(bg_hdri.outputs["Background"], mix.inputs[1])
wl.new(bg_black.outputs["Background"], mix.inputs[2])
wl.new(mix.outputs["Shader"], out.inputs["Surface"])

# ------------------------------------------------------------------ camera + lights
target = bpy.data.objects.new("Target", None)
scene.collection.objects.link(target)
bpy.ops.object.camera_add(location=(1.2, -11, 1.0))
cam = bpy.context.active_object
cam.data.lens = 68
c = cam.constraints.new('TRACK_TO')
c.target, c.track_axis, c.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
scene.camera = cam


def area(name, loc, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.active_object
    L.name = name
    L.data.energy, L.data.size, L.data.color = energy, size, color
    L.constraints.new('TRACK_TO').target = target


area("Key", (-4, -6, 5), 500, 3, (1.0, 0.96, 0.9))        # warm key
area("RimL", (-5, 4, 3), 700, 1.5, (0.8, 0.9, 1.0))       # cool rims define
area("RimR", (5, 4, -2), 600, 1.5, (0.8, 0.9, 1.0))       # the silhouette on black
area("Fill", (6, -5, 0), 120, 6)
area("Softbox", (-2.5, -9, 4), 900, 5)                     # big front softbox: gradient reflection on the blade

# ------------------------------------------------------------------ render
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 128
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.render.resolution_x = scene.render.resolution_y = 1200
scene.render.filepath = os.path.join(OUT, "realistic_spear.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "realistic_spear.blend"))
bpy.ops.object.select_all(action='DESELECT')
spear.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "realistic_spear.glb"), use_selection=True)
bpy.ops.render.render(write_still=True)
print("done")
