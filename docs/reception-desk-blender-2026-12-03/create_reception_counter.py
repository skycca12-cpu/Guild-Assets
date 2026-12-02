"""Run with Blender 4.3+ in background mode. Outputs an editable model and render plates."""

import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--angle", type=int, choices=(30, 45, 60), default=45)
    parser.add_argument("--plates", choices=("studies", "all"), default="all")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def linear(hex_value):
    srgb = bytes.fromhex(hex_value)
    return tuple(v / 12.92 if v < .04045 else ((v + .055) / 1.055) ** 2.4
                 for v in (c / 255 for c in srgb)) + (1,)


def new_material(name, shade, roughness, metallic=0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = linear(shade)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = material.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material, shader


def oak(name, tones, roughness):
    material, shader = new_material(name, tones[1], roughness)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Oak Grain (metres)"
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (2.3, 43, 1)
    links.new(uv.outputs["UV"], scale.inputs[0])
    figure = nodes.new("ShaderNodeTexNoise")
    figure.inputs["Scale"].default_value = 1.3
    figure.inputs["Detail"].default_value = 2
    figure.inputs["Roughness"].default_value = .42
    links.new(scale.outputs["Vector"], figure.inputs["Vector"])
    fibre = nodes.new("ShaderNodeTexWave")
    fibre.bands_direction = "Y"
    fibre.wave_profile = "SIN"
    fibre.inputs["Scale"].default_value = 2.5
    fibre.inputs["Distortion"].default_value = 2.4
    fibre.inputs["Detail Scale"].default_value = 1.1
    links.new(uv.outputs["UV"], fibre.inputs["Vector"])
    pattern = nodes.new("ShaderNodeMixRGB")
    pattern.blend_type = "MIX"
    pattern.inputs[0].default_value = .16
    links.new(figure.outputs["Fac"], pattern.inputs[1])
    links.new(fibre.outputs["Color"], pattern.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .13
    ramp.color_ramp.elements[0].color = linear(tones[0])
    ramp.color_ramp.elements.new(.52).color = linear(tones[1])
    ramp.color_ramp.elements[-1].position = .87
    ramp.color_ramp.elements[-1].color = linear(tones[2])
    links.new(pattern.outputs["Color"], ramp.inputs[0])
    tint = nodes.new("ShaderNodeObjectInfo")
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = .54
    links.new(ramp.outputs["Color"], mix.inputs[1])
    links.new(tint.outputs["Color"], mix.inputs[2])
    links.new(mix.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .075
    bump.inputs["Distance"].default_value = .004
    links.new(figure.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def group(name, parent):
    collection = bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


def place(obj, collection):
    for old in tuple(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def directional_uv(obj, axis):
    mesh = obj.data
    uv = mesh.uv_layers.new(name="Oak Grain (metres)")
    for face in mesh.polygons:
        normal_axis = max(range(3), key=lambda n: abs(face.normal[n]))
        tangent = [n for n in range(3) if n != normal_axis]
        length_axis = axis if axis in tangent else tangent[0]
        cross_axis = next(n for n in tangent if n != length_axis)
        for idx in face.loop_indices:
            point = mesh.vertices[mesh.loops[idx].vertex_index].co
            uv.data[idx].uv = (
                point[length_axis] + obj.location[length_axis] + .08 * obj.location.z,
                point[cross_axis] + obj.location[cross_axis] + .13 * obj.location.x,
            )


def board(name, center, dims, material, collection, *, grain=0, bevel=.006, tint=(1, 1, 1)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    place(obj, collection)
    obj.data.materials.append(material)
    obj.color = (*tint, 1)
    directional_uv(obj, grain)
    if bevel:
        modifier = obj.modifiers.new("Edge wear and router bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2 if bevel >= .012 else 1
        modifier.harden_normals = True
    return obj


def peg(name, center, radius, depth, normal, material, collection, sides=8):
    rotation = (math.pi / 2, 0, 0) if normal == 1 else (0, math.pi / 2, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=depth,
                                       location=center, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    place(obj, collection)
    obj.data.materials.append(material)
    return obj


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, yaw, elevation, collection):
    a, b = map(math.radians, (yaw, elevation))
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = 3.06
    data.shift_y = .20
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * 6
    aim(obj, (0, 0, 0))
    return obj


def area(name, location, energy, tint, size, collection):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = energy, tint, "DISK", size
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = location
    aim(obj, (0, 0, .5))


def build(scene):
    root = group("COUNTER | 2.40 × 0.85 × 1.05 m", scene.collection)
    top = group("01 | Five long worktop boards", root)
    frame = group("02 | Posts, rails and plinth", root)
    face = group("03 | Customer face and three raised panels", root)
    sides = group("04 | Side panel joinery", root)
    staff = group("05 | Staff drawers, dividers and shelf", root)
    hardware = group("06 | Brass, iron and oak pegs", root)
    studio = group("STUDIO | fixed light rig and orthographic cameras", scene.collection)

    light = oak("Wood_Top", ("92613d", "bc8d57", "d3aa73"), .59)
    medium = oak("Wood_Frame", ("66422c", "97663e", "ad8050"), .65)
    warm = oak("Wood_Panel", ("65412b", "a36e43", "ba8653"), .68)
    dark = oak("Wood_Dark", ("35261f", "5c3d2b", "785336"), .74)
    brass, _ = new_material("Brass", "b88b43", .35, .74)
    iron, _ = new_material("Iron", "48494a", .55, .72)
    clay, _ = new_material("QA Clay", "a2a3a9", .79)

    tints = ((.91, .79, .69), (.99, .95, .89), (1, 1, 1), (.97, .92, .84), (.96, .85, .73))
    y_positions = (-.342, -.171, 0, .171, .342)
    for i, (y, tint) in enumerate(zip(y_positions, tints), 1):
        board(f"Top plank {i}", (0, y, 1.005), (2.4, .166 if i in (1, 5) else .165, .09),
              light, top, bevel=.015 if i in (1, 5) else .004, tint=tint)
    board("Worktop seam substrate", (0, 0, .981), (2.365, .802, .044), dark, top, bevel=.008)

    for x in (-1.054, 1.054):
        for y in (-.272, .272):
            mark = ("L" if x < 0 else "R") + (" front" if y < 0 else " rear")
            board("Oak post " + mark, (x, y, .503), (.142, .154, .914), medium, frame,
                  grain=2, bevel=.014)
            board("Foot " + mark, (x, y, .060), (.196, .198, .12), dark, frame,
                  grain=2, bevel=.012)
            board("Post cap " + mark, (x, y, .879), (.168, .171, .052), light, frame, grain=0)
            if y < 0:
                for z in (.215, .79):
                    peg("Exposed oak mortise peg " + mark, (x, -.35, z), .014, .008,
                        1, dark, hardware, sides=8)
    for y in (-.296, .296):
        edge = "Front" if y < 0 else "Rear"
        board(edge + " upper tenon rail", (0, y, .883), (2.03, .115, .116), medium, frame,
              bevel=.014)
        board(edge + " setback plinth", (0, y * .93, .064), (2.14, .118, .122), dark,
              frame, bevel=.012)
    for x in (-1.045, 1.045):
        board("Side plinth return", (x, 0, .061), (.16, .565, .114), dark, frame)
    board("Front lower rail", (0, -.312, .188), (2.038, .102, .103), medium, face, bevel=.012)
    board("Front recessed backing boards", (0, -.275, .525), (2.03, .06, .64), dark, face)
    for i, x in enumerate((-.686, 0, .686), 1):
        label = f"Panel {i}"
        board(label + " perimeter", (x, -.314, .527), (.624, .064, .56), medium, face,
              grain=2, bevel=.016)
        board(label + " sunk bead", (x, -.350, .527), (.550, .028, .479), dark, face,
              grain=2, bevel=.012)
        board(label + " raised field", (x, -.367, .527), (.484, .036, .406), warm, face,
              grain=2, bevel=.024, tint=tints[i])
        board(label + " lower molding lip", (x, -.355, .276), (.58, .035, .025), light,
              face, bevel=.006)
    for x in (-.344, .344):
        board("Narrow front mullion", (x, -.343, .528), (.067, .096, .624), medium,
              face, grain=2, bevel=.013)
    peg("Octagonal guild badge", (0, -.391, .55), .082, .016, 1, brass, hardware, sides=8)
    peg("Recess in guild badge", (0, -.402, .55), .055, .01, 1, dark, hardware, sides=8)
    peg("Small brass boss", (0, -.41, .55), .023, .009, 1, brass, hardware, sides=8)

    for sign in (-1, 1):
        mark = "Left" if sign < 0 else "Right"
        for z in (.23, .806):
            board(mark + " side rail", (sign * 1.074, 0, z), (.119, .527, .092),
                  medium, sides, grain=1, bevel=.011)
        board(mark + " side joint backing", (sign * 1.056, 0, .516), (.09, .50, .53),
              dark, sides, grain=2)
        for i, y in enumerate((-.124, .124), 1):
            board(f"{mark} endboard {i}", (sign * 1.108, y, .515), (.079, .238, .478),
                  warm, sides, grain=2, bevel=.013, tint=tints[i])
            peg("Side iron pin", (sign * 1.145, y, .765), .012, .008, 0,
                iron, hardware, sides=6)

    board("Continuous rear lower shelf", (0, .027, .242), (1.99, .554, .052), medium, staff)
    board("Recessed interior backing", (0, -.219, .536), (1.97, .029, .53), dark, staff)
    for x in (-.358, .36):
        board("Staff compartment divider", (x, .013, .532), (.057, .566, .59),
              medium, staff, grain=2)
    board("Rear right open shelf", (.68, .059, .505), (.566, .477, .045), light, staff, grain=0)
    for i, (x, z, width, height) in enumerate((
        (-.682, .735, .571, .143), (-.682, .543, .571, .143),
        (-.682, .347, .571, .143), (0, .735, .598, .143), (.68, .735, .566, .143),
    ), 1):
        board(f"Drawer {i} bottom", (x, .009, z-.044), (width-.035, .53, .025), dark, staff)
        board(f"Drawer {i} face", (x, .291, z), (width, .067, height), warm, staff,
              bevel=.016, tint=tints[i-1])
        for dx in (-.056, .056):
            peg(f"Handle {i} mount", (x+dx, .331, z), .016, .021, 1, iron, hardware, sides=8)
        board(f"Handle {i} brass pull", (x, .352, z-.008), (.132, .037, .030),
              brass, hardware, bevel=.009)
    board("Knee-bay front edge", (0, .302, .276), (.614, .066, .039), medium, staff)
    area("Warm key | front left", (-3.2, -4.1, 5.6), 760, (1, .84, .65), 3.1, studio)
    area("Cool soft fill | rear right", (2.7, 3.4, 3.7), 470, (.76, .85, 1), 3.3, studio)
    area("Weak top bounce", (-2.1, 2.2, 4.9), 185, (1, .94, .83), 3.6, studio)
    return root, studio, clay


def main():
    settings = cli()
    out = settings.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Adventurers’ Guild | Oak reception counter"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    world = bpy.data.worlds.new("Neutral studio ambient")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .28
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = settings.samples
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 65
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    root, studio, clay = build(scene)
    yaws = {"front": 12, "left": -78, "back": 192, "right": 102}
    cams = {angle: camera(f"Front | {angle} degrees", 12, angle, studio) for angle in (30, 45, 60)}
    directions = {key: (cams[settings.angle] if key == "front" else
                         camera(key.title(), angle, settings.angle, studio))
                  for key, angle in yaws.items()}
    meshes = [ob for ob in root.all_objects if ob.type == "MESH"]
    bpy.context.view_layer.update()
    evaluated = bpy.context.evaluated_depsgraph_get()
    topology = {}
    for obj in meshes:
        final = obj.evaluated_get(evaluated)
        mesh = final.to_mesh()
        mesh.calc_loop_triangles()
        topology[obj.name] = len(mesh.loop_triangles)
        final.to_mesh_clear()
    bounds = [[min((o.matrix_world @ Vector(v))[i] for o in meshes for v in o.bound_box),
               max((o.matrix_world @ Vector(v))[i] for o in meshes for v in o.bound_box)]
              for i in range(3)]
    assert all(abs(hi - lo - expected) < .0002 for (lo, hi), expected in zip(bounds, (2.4, .85, 1.05)))
    triangle_count = sum(topology.values())
    assert 2000 <= triangle_count <= 8000, triangle_count
    print("MODEL", len(meshes), triangle_count, bounds, flush=True)

    meta = dict(blender=bpy.app.version_string, engine=scene.render.engine, samples=settings.samples,
                units="1 BU = 1 m", dimensionsM=[2.4, .85, 1.05], boundsM=bounds,
                topThicknessM=.09, topEdgeBevelM=.015, plinthHeightM=.12,
                originM=[0, 0, 0], meshes=len(meshes), evaluatedTriangles=triangle_count,
                trianglesPerMesh=topology, azimuthsDeg=yaws, elevationDeg=settings.angle,
                orthographicScaleM=3.06, cameraDistanceM=6, materials=[
                    "Wood_Top", "Wood_Frame", "Wood_Panel", "Wood_Dark", "Brass", "Iron"],
                passes={}, contactShadow="No floor plane in color passes. The game renders contact shadow separately.")

    def top_guides(cam):
        def screen(p):
            point = world_to_camera_view(scene, cam, Vector(p))
            return [point.x, 1-point.y]
        seams = [(f"joint-{i}", ((-1.14, y, 1.05), (1.14, y, 1.05)))
                 for i, y in enumerate((-.2565, -.0855, .0855, .2565), 1)]
        chamfers = [(f"edge-{side}", ((-1.15, y, 1.047), (1.15, y, 1.047)))
                    for side, y in (("front", -.405), ("rear", .405))]
        return {name:[screen(point) for point in points] for name, points in seams+chamfers}

    def render(name, cam, size, geometry=False):
        scene.camera = cam
        scene.render.resolution_x = scene.render.resolution_y = size
        bpy.context.view_layer.material_override = clay if geometry else None
        scene.render.filepath = str(out / name)
        stamp = time.monotonic()
        bpy.ops.render.render(write_still=True)
        origin = world_to_camera_view(scene, cam, Vector((0, 0, 0)))
        meta["passes"][name] = dict(size=[size, size], floorOriginNormalizedTopLeft=[origin.x, 1-origin.y],
                                          seconds=round(time.monotonic()-stamp, 2), geometry=geometry,
                                          guides=top_guides(cam))
        print("RENDERED", name, meta["passes"][name]["seconds"], flush=True)

    if settings.plates == "studies":
        for angle, lens in cams.items():
            render(f"angle-{angle}.png", lens, 384)
    else:
        scene.camera = directions["front"]
        scene.render.resolution_x = scene.render.resolution_y = 1024
        scene.render.filepath = "//render-front.png"
        for layout in bpy.data.screens:
            for region in layout.areas:
                if region.type == "VIEW_3D":
                    region.spaces.active.region_3d.view_perspective = "CAMERA"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "reception_counter.blend"), compress=True)
        render("structure-front.png", directions["front"], 640, geometry=True)
        render("structure-back.png", directions["back"], 640, geometry=True)
        for name, lens in directions.items():
            render(f"render-{name}.png", lens, 1024)
    (out / f"blender-{settings.plates}.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
