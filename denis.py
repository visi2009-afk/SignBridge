import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler, Matrix


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def make_material(name, base_color, metallic=0.0, roughness=0.5):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color[:3], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def create_materials():
    return {
        "fabric": make_material("Mat_Glove_Fabric", (0.04, 0.043, 0.05), metallic=0.0, roughness=0.88),
        "fabric_accent": make_material("Mat_Glove_Accent", (0.075, 0.08, 0.09), metallic=0.0, roughness=0.75),
        "pcb_green": make_material("Mat_PCB_SolderMask", (0.04, 0.34, 0.11), metallic=0.1, roughness=0.35),
        "ic_dark": make_material("Mat_IC_Package", (0.11, 0.11, 0.12), metallic=0.1, roughness=0.45),
        "shield_metal": make_material("Mat_RF_Shield", (0.68, 0.70, 0.73), metallic=0.92, roughness=0.25),
        "usbc_metal": make_material("Mat_USBC_Shell", (0.78, 0.80, 0.82), metallic=0.95, roughness=0.20),
        "flex_kapton": make_material("Mat_Flex_Kapton", (0.62, 0.25, 0.04), metallic=0.15, roughness=0.35),
        "battery_foil": make_material("Mat_LiPo_Foil", (0.72, 0.74, 0.78), metallic=0.85, roughness=0.30),
        "battery_wrap": make_material("Mat_LiPo_Tape", (0.09, 0.09, 0.10), metallic=0.0, roughness=0.60),
        "epaper_bezel": make_material("Mat_EPaper_Bezel", (0.92, 0.92, 0.90), metallic=0.0, roughness=0.45),
        "epaper_screen": make_material("Mat_EPaper_Screen", (0.80, 0.83, 0.81), metallic=0.0, roughness=0.35),
        "wire_red": make_material("Mat_Wire_Red", (0.78, 0.08, 0.08), metallic=0.0, roughness=0.45),
        "wire_black": make_material("Mat_Wire_Black", (0.06, 0.06, 0.07), metallic=0.0, roughness=0.45),
        "wire_yellow": make_material("Mat_Wire_Yellow", (0.85, 0.68, 0.05), metallic=0.0, roughness=0.45),
        "wire_blue": make_material("Mat_Wire_Blue", (0.08, 0.35, 0.80), metallic=0.0, roughness=0.45),
        "wire_green": make_material("Mat_Wire_Green", (0.10, 0.62, 0.22), metallic=0.0, roughness=0.45),
    }


def add_box(name, size_xyz, location, rotation_euler, mat, col):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    sx, sy, sz = size_xyz
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation_euler if isinstance(rotation_euler, Euler) else Euler(rotation_euler, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def create_cable_along_surface(name, points, radius, mat, col):
    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 16
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6

    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = Vector(pt)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    obj = bpy.data.objects.new(name, curve_data)
    if mat is not None:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def build_rounded_palm_and_cuff(side, mats, col):
    mesh = bpy.data.meshes.new(f"Glove_{side}_HandShell_Mesh")
    bm = bmesh.new()

    z_sections = [
        (-0.065, 0.036, 0.014, 0.000),
        (-0.035, 0.038, 0.015, 0.000),
        (-0.005, 0.041, 0.015, 0.000),
        (0.035, 0.044, 0.014, -0.001),
        (0.072, 0.045, 0.013, -0.002),
        (0.092, 0.043, 0.012, -0.002),
    ]
    segs_theta = 32
    rings = []
    for z, rx, ry, cy in z_sections:
        ring = []
        for it in range(segs_theta):
            ang = (2.0 * math.pi * it) / segs_theta
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            sq_x = math.copysign(abs(cos_a) ** 0.85, cos_a)
            sq_y = math.copysign(abs(sin_a) ** 0.85, sin_a)
            x = rx * sq_x
            y = cy + ry * sq_y
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for iz in range(len(rings) - 1):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for it in range(segs_theta):
            it_next = (it + 1) % segs_theta
            bm.faces.new((r0[it], r0[it_next], r1[it_next], r1[it]))

    bot_c = bm.verts.new((0.0, 0.0, -0.065))
    top_c = bm.verts.new((0.0, -0.002, 0.092))
    for it in range(segs_theta):
        it_next = (it + 1) % segs_theta
        bm.faces.new((rings[0][it_next], rings[0][it], bot_c))
        bm.faces.new((rings[-1][it], rings[-1][it_next], top_c))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    shell = bpy.data.objects.new(f"Glove_{side}_HandShell", mesh)
    shell.data.materials.append(mats["fabric"])
    for p in shell.data.polygons:
        p.use_smooth = True
    link_obj(shell, col)

    add_box(
        f"Glove_{side}_WristStrap",
        (0.080, 0.033, 0.022),
        (0.0, 0.0, -0.036),
        (0.0, 0.0, 0.0),
        mats["fabric_accent"],
        col,
    )


def build_finger_or_thumb(name_prefix, base_pos, direction_vec, length, r_start, r_end, mats, flex_len, col):
    axis_z = Vector(direction_vec).normalized()
    ref_up = Vector((0.0, 1.0, 0.0)) if abs(axis_z.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    axis_x = ref_up.cross(axis_z).normalized()
    axis_y = axis_z.cross(axis_x).normalized()

    segs_z = 12
    segs_theta = 20
    mesh = bpy.data.meshes.new(name_prefix + "_Mesh")
    bm = bmesh.new()

    base_v_co = Vector(base_pos)
    rings = []
    for iz in range(segs_z + 1):
        t = iz / segs_z
        dist = t * length
        rx = (r_start * (1.0 - t) + r_end * t) * (1.0 - 0.10 * math.sin(t * math.pi))
        ry = r_start * 0.92 * (1.0 - t) + r_end * 0.92 * t
        bend_y = -0.003 * (t ** 1.4)
        center = base_v_co + axis_z * dist + axis_y * bend_y
        ring = []
        for it in range(segs_theta):
            ang = (2.0 * math.pi * it) / segs_theta
            pt = center + axis_x * (rx * math.cos(ang)) + axis_y * (ry * math.sin(ang))
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    tip_pt = base_v_co + axis_z * (length + r_end * 0.55) - axis_y * 0.003
    tip_v = bm.verts.new(tip_pt)
    base_v = bm.verts.new(base_v_co)

    for iz in range(segs_z):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for it in range(segs_theta):
            it_next = (it + 1) % segs_theta
            bm.faces.new((r0[it], r0[it_next], r1[it_next], r1[it]))

    for it in range(segs_theta):
        it_next = (it + 1) % segs_theta
        bm.faces.new((rings[-1][it], rings[-1][it_next], tip_v))
        bm.faces.new((rings[0][it_next], rings[0][it], base_v))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name_prefix, mesh)
    obj.data.materials.append(mats["fabric"])
    for p in obj.data.polygons:
        p.use_smooth = True
    link_obj(obj, col)

    rot_mat = Matrix((
        (axis_x.x, axis_y.x, axis_z.x, 0.0),
        (axis_x.y, axis_y.y, axis_z.y, 0.0),
        (axis_x.z, axis_y.z, axis_z.z, 0.0),
        (0.0,      0.0,      0.0,      1.0),
    ))
    rot_euler = rot_mat.to_euler("XYZ")

    actual_flex_len = min(flex_len, length * 0.78)
    flex_w = r_start * 0.68
    flex_h = 0.0012
    flex_y_off = r_start * 0.88 + flex_h * 0.4
    flex_center = base_v_co + axis_z * (actual_flex_len * 0.52) + axis_y * flex_y_off

    add_box(
        f"{name_prefix}_FlexSensor",
        (flex_w, flex_h, actual_flex_len),
        flex_center,
        rot_euler,
        mats["flex_kapton"],
        col,
    )

    anchor_pt = base_v_co + axis_z * 0.005 + axis_y * flex_y_off
    return tuple(anchor_pt)


def build_esp32_s3_on_pcb(name_prefix, pcb_center, local_x, local_z, mats, col):
    ux = pcb_center[0] + local_x
    uy = pcb_center[1] + 0.0018
    uz = pcb_center[2] + local_z

    add_box(f"{name_prefix}_U3_Shield", (0.018, 0.0022, 0.025), (ux, uy, uz), (0.0, 0.0, 0.0), mats["shield_metal"], col)
    add_box(
        f"{name_prefix}_U3_PCB_Ant",
        (0.018, 0.0012, 0.005),
        (ux, pcb_center[1] + 0.0012, uz + 0.015),
        (0.0, 0.0, 0.0),
        mats["pcb_green"],
        col,
    )


def build_glove_assembly(side, x_offset, mats, root_col):
    col = get_or_create_collection(f"SignBridge_{side}_Glove", root_col)
    s = -1.0 if side == "Left" else 1.0

    parent = bpy.data.objects.new(f"SignBridge_{side}_Root", None)
    parent.location = (x_offset, 0.0, 0.0)
    link_obj(parent, col)

    def w(pt):
        return (pt[0] + x_offset, pt[1], pt[2])

    build_rounded_palm_and_cuff(side, mats, col)

    finger_specs = [
        ("Index",  -0.030 * s, 0.090, 0.072, 0.0102, 0.0080, 0.058),
        ("Middle", -0.010 * s, 0.091, 0.080, 0.0108, 0.0084, 0.064),
        ("Ring",    0.010 * s, 0.090, 0.074, 0.0102, 0.0078, 0.060),
        ("Pinky",   0.029 * s, 0.088, 0.056, 0.0088, 0.0068, 0.045),
    ]

    flex_anchors = {}
    for fname, fx, fz, flen, r0, r1, flex_l in finger_specs:
        anchor_local = build_finger_or_thumb(
            f"Glove_{side}_{fname}",
            (fx, 0.0, fz),
            (0.0, 0.0, 1.0),
            flen,
            r0,
            r1,
            mats,
            flex_l,
            col,
        )
        flex_anchors[fname] = w(anchor_local)

    thumb_dir = Vector((-0.65 * s, 0.12, 0.75)).normalized()
    thumb_anchor_local = build_finger_or_thumb(
        f"Glove_{side}_Thumb",
        (-0.041 * s, 0.0, 0.026),
        thumb_dir,
        0.052,
        0.0112,
        0.0086,
        mats,
        0.040,
        col,
    )
    flex_anchors["Thumb"] = w(thumb_anchor_local)

    pcb_c = (0.0, 0.014, 0.046)
    add_box(f"Glove_{side}_PCB", (0.054, 0.0016, 0.060), pcb_c, (0.0, 0.0, 0.0), mats["pcb_green"], col)
    build_esp32_s3_on_pcb(f"Glove_{side}", pcb_c, 0.0, 0.010, mats, col)

    j2_usbc = (pcb_c[0] - 0.016 * s, pcb_c[1] + 0.0020, pcb_c[2] - 0.026)
    add_box(f"Glove_{side}_J2_USBC", (0.009, 0.0030, 0.007), j2_usbc, (0.0, 0.0, 0.0), mats["usbc_metal"], col)

    j1_lipo = (pcb_c[0] + 0.017 * s, pcb_c[1] + 0.0018, pcb_c[2] - 0.024)
    add_box(f"Glove_{side}_J1_LiPo", (0.0075, 0.0026, 0.0065), j1_lipo, (0.0, 0.0, 0.0), mats["ic_dark"], col)

    j3_flex = (pcb_c[0] - 0.023 * s, pcb_c[1] + 0.0020, pcb_c[2] + 0.012)
    add_box(f"Glove_{side}_J3_FlexHdr", (0.004, 0.0030, 0.016), j3_flex, (0.0, 0.0, 0.0), mats["ic_dark"], col)

    j4_imu = (pcb_c[0] + 0.023 * s, pcb_c[1] + 0.0020, pcb_c[2] + 0.012)
    add_box(f"Glove_{side}_J4_IMU_Hdr", (0.004, 0.0030, 0.014), j4_imu, (0.0, 0.0, 0.0), mats["ic_dark"], col)

    add_box(
        f"Glove_{side}_U1_TP4056",
        (0.005, 0.0018, 0.005),
        (pcb_c[0] - 0.004 * s, pcb_c[1] + 0.0016, pcb_c[2] - 0.015),
        (0.0, 0.0, 0.0),
        mats["ic_dark"],
        col,
    )
    add_box(
        f"Glove_{side}_U2_AP2112K",
        (0.004, 0.0016, 0.004),
        (pcb_c[0] + 0.006 * s, pcb_c[1] + 0.0016, pcb_c[2] - 0.007),
        (0.0, 0.0, 0.0),
        mats["ic_dark"],
        col,
    )

    imu_c = (-0.032 * s, 0.015, 0.076)
    add_box(f"IMU_{side}_PCB", (0.020, 0.0015, 0.024), imu_c, (0.0, 0.0, 0.0), mats["pcb_green"], col)
    add_box(
        f"IMU_{side}_U1_LSM6DS3",
        (0.0045, 0.0015, 0.0045),
        (imu_c[0] + 0.0025 * s, imu_c[1] + 0.0015, imu_c[2] + 0.002),
        (0.0, 0.0, 0.0),
        mats["ic_dark"],
        col,
    )
    imu_hdr = (imu_c[0] - 0.006 * s, imu_c[1] + 0.0018, imu_c[2])
    add_box(f"IMU_{side}_J1_Hdr", (0.0038, 0.0026, 0.014), imu_hdr, (0.0, 0.0, 0.0), mats["ic_dark"], col)

    hub_c = (-0.016 * s, 0.016, -0.034)
    add_box(f"Hub_{side}_PCB", (0.042, 0.0016, 0.036), hub_c, (0.0, 0.0, 0.0), mats["pcb_green"], col)
    build_esp32_s3_on_pcb(f"Hub_{side}", hub_c, 0.0, 0.004, mats, col)
    hub_usbc = (hub_c[0] - 0.012 * s, hub_c[1] + 0.0020, hub_c[2] - 0.015)
    add_box(f"Hub_{side}_J2_USBC", (0.0085, 0.0028, 0.0065), hub_usbc, (0.0, 0.0, 0.0), mats["usbc_metal"], col)
    hub_epd_hdr = (hub_c[0] + 0.016 * s, hub_c[1] + 0.0018, hub_c[2] + 0.004)
    add_box(f"Hub_{side}_J3_EPD_Hdr", (0.0038, 0.0028, 0.014), hub_epd_hdr, (0.0, 0.0, 0.0), mats["ic_dark"], col)

    epd_c = (0.020 * s, 0.016, -0.034)
    add_box(f"EPaper_{side}_Bezel", (0.028, 0.0030, 0.036), epd_c, (0.0, 0.0, 0.0), mats["epaper_bezel"], col)
    add_box(
        f"EPaper_{side}_Screen",
        (0.022, 0.0010, 0.026),
        (epd_c[0], epd_c[1] + 0.0018, epd_c[2] + 0.002),
        (0.0, 0.0, 0.0),
        mats["epaper_screen"],
        col,
    )

    bat_c = (0.0, 0.017, -0.056)
    add_box(f"Battery_{side}_LiPo", (0.042, 0.006, 0.020), bat_c, (0.0, 0.0, 0.0), mats["battery_foil"], col)
    add_box(f"Battery_{side}_Label", (0.034, 0.0064, 0.014), bat_c, (0.0, 0.0, 0.0), mats["battery_wrap"], col)

    wire_mats = [mats["wire_red"], mats["wire_yellow"], mats["wire_blue"], mats["wire_green"], mats["wire_black"]]
    w_j3 = w(j3_flex)

    for idx, (fname, f_pt) in enumerate(flex_anchors.items()):
        p_start = Vector(f_pt)
        p_end = Vector(w_j3) + Vector((0.0, 0.0005, (idx - 2) * 0.0022))
        p_mid1 = Vector((p_start.x * 0.7 + p_end.x * 0.3, 0.0165 + idx * 0.0003, 0.084))
        p_mid2 = Vector((p_start.x * 0.25 + p_end.x * 0.75, 0.0168 + idx * 0.0003, p_end.z + 0.006))
        create_cable_along_surface(
            f"Cable_{side}_Flex_{fname}",
            [p_start, p_mid1, p_mid2, p_end],
            0.00065,
            wire_mats[idx % len(wire_mats)],
            col,
        )

    w_j4 = w(j4_imu)
    w_imu_h = w(imu_hdr)
    for pin_i in range(3):
        z_off = (pin_i - 1) * 0.0022
        p0 = Vector((w_j4[0], w_j4[1] + 0.0005, w_j4[2] + z_off))
        p1 = Vector((w_j4[0] - 0.015 * s, 0.0172, p0.z + 0.006))
        p2 = Vector((w_imu_h[0] + 0.008 * s, 0.0172, w_imu_h[2] + z_off))
        p3 = Vector((w_imu_h[0], w_imu_h[1] + 0.0005, w_imu_h[2] + z_off))
        create_cable_along_surface(
            f"Cable_{side}_IMU_{pin_i}",
            [p0, p1, p2, p3],
            0.0006,
            wire_mats[pin_i],
            col,
        )

    w_j1 = w(j1_lipo)
    w_bat_pos = w((bat_c[0] + 0.010 * s, bat_c[1] + 0.0032, bat_c[2] + 0.010))
    w_bat_neg = w((bat_c[0] + 0.014 * s, bat_c[1] + 0.0032, bat_c[2] + 0.010))

    create_cable_along_surface(
        f"Cable_{side}_Bat_Pos",
        [
            Vector(w_bat_pos),
            Vector((w_bat_pos[0] + 0.002 * s, 0.0205, (w_bat_pos[2] + w_j1[2]) * 0.5)),
            Vector(w_j1),
        ],
        0.00075,
        mats["wire_red"],
        col,
    )
    create_cable_along_surface(
        f"Cable_{side}_Bat_Neg",
        [
            Vector(w_bat_neg),
            Vector((w_bat_neg[0] + 0.002 * s, 0.0205, (w_bat_neg[2] + w_j1[2]) * 0.5)),
            Vector((w_j1[0], w_j1[1], w_j1[2] - 0.002)),
        ],
        0.00075,
        mats["wire_black"],
        col,
    )

    for obj in list(col.objects):
        if obj != parent and obj.parent is None:
            obj.parent = parent


def setup_lighting_and_camera():
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    cam_obj.location = (0.0, -0.38, 0.04)
    direction = Vector((0.0, 0.0, 0.03)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_obj(cam_obj, scene.collection)
    scene.camera = cam_obj

    key_data = bpy.data.lights.new("KeyLight", type="AREA")
    key_data.energy = 35.0
    key_data.size = 0.35
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    key_obj.location = (0.16, -0.30, 0.22)
    key_dir = Vector((0.0, 0.0, 0.03)) - key_obj.location
    key_obj.rotation_euler = key_dir.to_track_quat("-Z", "Y").to_euler()
    link_obj(key_obj, scene.collection)


def main():
    clear_scene()
    mats = create_materials()
    root_col = get_or_create_collection("SignBridge_System")

    build_glove_assembly("Left", -0.088, mats, root_col)
    build_glove_assembly("Right", 0.088, mats, root_col)

    setup_lighting_and_camera()

    out_path = os.path.expanduser("~/Desktop/signbridge_gloves_left_right.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()