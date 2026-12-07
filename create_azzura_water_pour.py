import math
import os
import random

import bpy
from mathutils import Vector


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(PROJECT_DIR, "azzura_water_pour.png")
FRAME_DIR = "/tmp/azzura_water_pour_frames"
os.makedirs(FRAME_DIR, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 96
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.world.color = (0.008, 0.022, 0.038)


def principled(name, color, roughness=0.3, metallic=0.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in shader.inputs:
        shader.inputs["Transmission Weight"].default_value = transmission
    return mat


glass_mat = principled("Clear blue glass", (0.08, 0.30, 0.42), 0.12, 0.03, 0.42)
glass_shader = glass_mat.node_tree.nodes.get("Principled BSDF")
glass_shader.inputs["Alpha"].default_value = 0.14
glass_mat.surface_render_method = "DITHERED"
water_mat = principled("Fresh clear blue water", (0.002, 0.10, 0.34), 0.13, 0.02, 0.0)
water_surface_mat = principled("Visible clear blue water surface", (0.002, 0.12, 0.40), 0.20, 0.04)
ripple_mat = principled("Water ripple highlight", (0.12, 0.62, 0.88), 0.16, 0.12)
label_mat = principled("Deep ocean label", (0.012, 0.095, 0.19), 0.3, 0.12)
gold_mat = principled("Warm gold detail", (0.84, 0.55, 0.19), 0.23, 0.72)
floor_mat = principled("Midnight teal backdrop", (0.012, 0.043, 0.065), 0.42)


def lathe(name, profile, segments, material, location=(0, 0, 0), rotation=None, close=True):
    verts = []
    faces = []
    for z, radius in profile:
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            verts.append((radius * math.cos(angle), radius * math.sin(angle), z))
    for ring in range(len(profile) - 1):
        for i in range(segments):
            a = ring * segments + i
            b = ring * segments + (i + 1) % segments
            c = (ring + 1) * segments + (i + 1) % segments
            d = (ring + 1) * segments + i
            faces.append((a, b, c, d))
    if close:
        faces.append(tuple(reversed(range(segments))))
        last = (len(profile) - 1) * segments
        faces.append(tuple(last + i for i in range(segments)))
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = location
    if rotation:
        obj.rotation_euler = rotation
    for face in mesh.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def cylinder(name, radius, depth, location, material, vertices=96, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Soft polished edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


# Bottle body and neck point down-right; an open mouth and raised lip catch the light.
bottle_profile = [
    (0.000, 0.036), (0.006, 0.043), (0.018, 0.046),
    (0.105, 0.046), (0.128, 0.043), (0.145, 0.031),
    (0.157, 0.020), (0.164, 0.014), (0.207, 0.014),
    (0.213, 0.017), (0.219, 0.017), (0.222, 0.014),
]
tilt = math.radians(124)
bottle_pos = (-0.125, 0.0, 0.345)
bottle_rot = (0.0, tilt, 0.0)
bottle = lathe(
    "Azzura glass bottle", bottle_profile, 96, glass_mat,
    bottle_pos, bottle_rot, close=False
)


def parent_keep_world_transform(child, parent):
    bpy.context.view_layer.update()
    world_matrix = child.matrix_world.copy()
    child.parent = parent
    child.matrix_world = world_matrix


# Small blue wrap label around the bottle's broad body.
label_profile = [(0.052, 0.0467), (0.054, 0.047), (0.096, 0.047), (0.098, 0.0467)]
label = lathe("Ocean-blue bottle label", label_profile, 96, label_mat, bottle_pos, bottle_rot, True)
parent_keep_world_transform(label, bottle)

# Gold bands and neck finish details.
for z, radius in [(0.047, 0.0468), (0.102, 0.0468), (0.216, 0.0173)]:
    band = lathe(
        "Fine gold bottle ring",
        [(z, radius), (z + 0.0015, radius)],
        96,
        gold_mat,
        bottle_pos,
        bottle_rot,
        False,
    )
    parent_keep_world_transform(band, bottle)

# Label text floats just above the front of the bottle label, oriented with the bottle.
font = bpy.data.fonts.get("Bfont")
text_curve = bpy.data.curves.new("Azzura label lettering", "FONT")
text_curve.body = "AZZURA"
text_curve.align_x = "CENTER"
text_curve.align_y = "CENTER"
text_curve.size = 0.010
text_curve.extrude = 0.00015
text_curve.materials.append(gold_mat)
text = bpy.data.objects.new("AZZURA lettering", text_curve)
scene.collection.objects.link(text)
text.parent = bottle
text.location = (0.0, -0.0472, 0.075)
text.rotation_euler = (math.pi / 2, 0.0, 0.0)

# Glass tumbler and visible water surface.
cup_x, cup_y = 0.130, 0.0
cup_bottom, cup_top = 0.012, 0.116
cup_profile = [
    (0.0, 0.035), (0.004, 0.039), (0.008, 0.040),
    (0.109, 0.044), (0.114, 0.045), (0.116, 0.044),
]
cup = lathe(
    "Crystal tumbler", cup_profile, 96, glass_mat,
    (cup_x, cup_y, cup_bottom), close=False
)
water_profile = [(0.006, 0.037), (0.008, 0.038), (0.073, 0.040), (0.076, 0.040)]
water_volume = lathe(
    "Water in tumbler", water_profile, 96, water_mat,
    (cup_x, cup_y, cup_bottom), close=True
)
water_surface = cylinder(
    "Visible water surface", 0.037, 0.0025,
    (cup_x, cup_y, cup_bottom + 0.076 * 0.28),
    water_surface_mat, bevel=0.0007
)
ripple = None
bpy.ops.mesh.primitive_torus_add(
    major_segments=64, minor_segments=12, major_radius=0.019,
    minor_radius=0.0007,
    location=(cup_x, cup_y, cup_bottom + 0.076 * 0.28 + 0.0015),
)
ripple = bpy.context.object
ripple.name = "Water surface ripple"
ripple.data.materials.append(ripple_mat)
lathe(
    "Tumbler bright rim",
    [(0.111, 0.0445), (0.114, 0.0455), (0.116, 0.0445)],
    96,
    glass_mat,
    (cup_x, cup_y, cup_bottom),
    False,
)

# Flowing stream with subtle changes in width along its curved path.
curve = bpy.data.curves.new("Pouring water stream", "CURVE")
curve.dimensions = "3D"
curve.resolution_u = 12
curve.bevel_depth = 0.0035
curve.bevel_resolution = 6
spline = curve.splines.new("BEZIER")
spline.bezier_points.add(17)
stream_controls = [
    (0.056, -0.001, 0.218),
    (0.072, -0.003, 0.201),
    (0.091, -0.004, 0.171),
    (0.110, -0.003, 0.120),
]


def bezier_point(controls, t):
    a, b, c, d = (Vector(p) for p in controls)
    u = 1.0 - t
    return u**3 * a + 3 * u**2 * t * b + 3 * u * t**2 * c + t**3 * d


for i, point in enumerate(spline.bezier_points):
    t = i / (len(spline.bezier_points) - 1)
    position = bezier_point(stream_controls, t)
    position.y += 0.0012 * math.sin(t * math.pi * 3.0)
    point.co = position
    point.handle_left_type = "AUTO"
    point.handle_right_type = "AUTO"
    point.radius = 0.82 + 0.16 * math.sin(t * math.pi * 5.0) + 0.07 * math.sin(t * math.pi * 13.0)
stream = bpy.data.objects.new("Clear stream of water", curve)
scene.collection.objects.link(stream)
curve.materials.append(water_mat)

# Fine drops detach from the irregular stream and fall into the tumbler.
random.seed(27)
for i in range(10):
    t = 0.18 + i * 0.071
    position = bezier_point(stream_controls, t)
    position.y += random.uniform(-0.006, 0.006)
    size = random.uniform(0.0014, 0.0027)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24, ring_count=12, radius=size, location=position
    )
    drop = bpy.context.object
    drop.name = "Water droplet %02d" % (i + 1)
    drop.data.materials.append(water_mat)
    for poly in drop.data.polygons:
        poly.use_smooth = True
    start_frame = 19 + i * 6
    drop.location = position + Vector((0.0, 0.0, 0.018))
    drop.scale = (0.001, 0.001, 0.001)
    drop.keyframe_insert(data_path="location", frame=1)
    drop.keyframe_insert(data_path="scale", frame=1)
    drop.scale = (0.8, 0.8, 1.35)
    drop.location = position
    drop.keyframe_insert(data_path="location", frame=start_frame)
    drop.keyframe_insert(data_path="scale", frame=start_frame)
    drop.location = (cup_x + random.uniform(-0.012, 0.012), position.y, 0.089)
    drop.keyframe_insert(data_path="location", frame=start_frame + 14)
    drop.scale = (0.001, 0.001, 0.001)
    drop.keyframe_insert(data_path="scale", frame=start_frame + 14)

# A few fine splash droplets lift from the point where the stream meets the water.
for i in range(6):
    angle = 2.0 * math.pi * i / 6.0
    origin = Vector((cup_x + 0.014 * math.cos(angle), -0.015, 0.119))
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=20, ring_count=10, radius=0.0018 + (i % 2) * 0.0005,
        location=origin,
    )
    splash = bpy.context.object
    splash.name = "Splash droplet %02d" % (i + 1)
    splash.data.materials.append(water_surface_mat)
    for poly in splash.data.polygons:
        poly.use_smooth = True
    start_frame = 40 + i * 3
    splash.scale = (0.001, 0.001, 0.001)
    splash.keyframe_insert(data_path="scale", frame=1)
    splash.scale = (1.0, 1.0, 1.25)
    splash.keyframe_insert(data_path="scale", frame=start_frame)
    splash.location = origin + Vector((0.0, 0.0, 0.018))
    splash.keyframe_insert(data_path="location", frame=start_frame)
    splash.location = origin + Vector((0.0, 0.0, -0.018))
    splash.scale = (0.001, 0.001, 0.001)
    splash.keyframe_insert(data_path="location", frame=start_frame + 12)
    splash.keyframe_insert(data_path="scale", frame=start_frame + 12)
# Stage and camera.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Studio ground"
floor.data.materials.append(floor_mat)

camera_data = bpy.data.cameras.new("Product camera")
camera = bpy.data.objects.new("Product camera", camera_data)
scene.collection.objects.link(camera)
camera.location = (0.02, -0.95, 0.38)
target = Vector((0.045, 0.0, 0.19))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 0.53
scene.camera = camera


def area_light(name, location, energy, color, size, target_point):
    light_data = bpy.data.lights.new(name, "AREA")
    light_data.energy = energy
    light_data.color = color
    light_data.shape = "DISK"
    light_data.size = size
    light = bpy.data.objects.new(name, light_data)
    scene.collection.objects.link(light)
    light.location = location
    light.rotation_euler = (Vector(target_point) - light.location).to_track_quat("-Z", "Y").to_euler()


area_light("Cool softbox", (-0.28, -0.34, 0.48), 48, (0.44, 0.76, 1.0), 0.32, (0.02, 0, 0.20))
area_light("Warm glass edge", (0.36, 0.12, 0.38), 62, (1.0, 0.64, 0.30), 0.22, (0.05, 0, 0.18))
area_light("Top water glint", (0.02, 0.05, 0.58), 70, (0.40, 0.88, 1.0), 0.20, (0.10, 0, 0.12))

scene.camera.data.lens = 55
scene.render.filepath = OUT
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.render.filepath = os.path.join(FRAME_DIR, "frame_")

# Grow the pouring stream into view and gradually fill the tumbler.
curve.bevel_factor_end = 0.0
curve.keyframe_insert(data_path="bevel_factor_end", frame=1)
curve.bevel_factor_end = 0.0
curve.keyframe_insert(data_path="bevel_factor_end", frame=18)
curve.bevel_factor_end = 1.0
curve.keyframe_insert(data_path="bevel_factor_end", frame=36)

# The bottle travels toward the glass before pouring, then settles gently.
bottle.location.x = bottle_pos[0] - 0.020
bottle.rotation_euler.y = math.radians(121)
bottle.keyframe_insert(data_path="location", frame=1)
bottle.keyframe_insert(data_path="rotation_euler", frame=1)
bottle.keyframe_insert(data_path="location", frame=8)
bottle.keyframe_insert(data_path="rotation_euler", frame=8)
bottle.location.x = bottle_pos[0]
bottle.rotation_euler.y = tilt
bottle.keyframe_insert(data_path="location", frame=20)
bottle.keyframe_insert(data_path="rotation_euler", frame=20)
bottle.location.x = bottle_pos[0] + 0.0015
bottle.rotation_euler.y = tilt + math.radians(0.7)
bottle.keyframe_insert(data_path="location", frame=64)
bottle.keyframe_insert(data_path="rotation_euler", frame=64)
bottle.location.x = bottle_pos[0]
bottle.rotation_euler.y = tilt
bottle.keyframe_insert(data_path="location", frame=96)
bottle.keyframe_insert(data_path="rotation_euler", frame=96)

water_volume.scale.z = 0.28
water_volume.keyframe_insert(data_path="scale", frame=1)
water_volume.scale.z = 0.28
water_volume.keyframe_insert(data_path="scale", frame=40)
water_volume.scale.z = 0.92
water_volume.keyframe_insert(data_path="scale", frame=96)
water_surface.location.z = cup_bottom + 0.076 * 0.28
water_surface.keyframe_insert(data_path="location", frame=1)
water_surface.keyframe_insert(data_path="location", frame=40)
water_surface.location.z = cup_bottom + 0.076 * 0.92
water_surface.keyframe_insert(data_path="location", frame=96)
ripple.location.z = cup_bottom + 0.076 * 0.28 + 0.0015
ripple.keyframe_insert(data_path="location", frame=1)
ripple.keyframe_insert(data_path="location", frame=40)
ripple.location.z = cup_bottom + 0.076 * 0.92 + 0.0015
ripple.keyframe_insert(data_path="location", frame=96)

scene.frame_set(1)
scene.frame_set(72)
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
scene.render.filepath = os.path.join(FRAME_DIR, "frame_")
scene.frame_set(1)
bpy.ops.render.render(animation=True)
print("Rendered frames:", FRAME_DIR)
