"""
===================================================
  布雷拉美术学院 - 初稿.blend 场景重建脚本
  由 bobo 的 Blender-MCP + Claude Code 生成
  可通过 execute_blender_code 一键运行
===================================================

场景概述：
  - 画廊展览空间（约 5.1m x 11.3m x 3.3m）
  - 4 种地板材质分区（木/耐候钢/铜/皮革）
  - 30 个镜面不锈钢 Chip 雕塑散落地面
  - 100 组 LED 吊灯（15 暖白 + 85 红色）
  - 钢丝悬挂系统 + 交叉线缆网格
  - 6 组面光源
  - 1 台 24mm 相机
"""

import bpy
import math
from mathutils import Vector


# ===================================================
# 1. 清空场景
# ===================================================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # 清理材质
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


# ===================================================
# 2. 创建基础材质
# ===================================================
def create_materials():
    mats = {}

    # --- 镜面不锈钢 (Chip) ---
    mat = bpy.data.materials.new("M_Mirror")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1.0)
    mats["mirror"] = mat

    # --- 钢缆 ---
    mat = bpy.data.materials.new("M_Wire")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.8
    bsdf.inputs["Roughness"].default_value = 0.4
    bsdf.inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1.0)
    mats["wire"] = mat

    # --- 墙面 ---
    mat = bpy.data.materials.new("M_Wall")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Base Color"].default_value = (0.82, 0.78, 0.72, 1.0)
    mats["wall"] = mat

    # --- 天花板 ---
    mat = bpy.data.materials.new("M_Ceiling")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Base Color"].default_value = (0.88, 0.86, 0.82, 1.0)
    mats["ceiling"] = mat

    # --- 地板基础 ---
    mat = bpy.data.materials.new("M_Floor")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
    mats["floor"] = mat

    # --- 木地板 (最下层) 🟨 暖黄木色 ---
    mat = bpy.data.materials.new("M_Wood")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.75, 0.55, 0.25, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    bsdf.inputs["Metallic"].default_value = 0.0
    mats["wood"] = mat

    # --- 耐候钢 (第三层) 🔴 锈红色 ---
    mat = bpy.data.materials.new("M_Corten")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.60, 0.18, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.70
    bsdf.inputs["Metallic"].default_value = 0.30
    mats["corten"] = mat

    # --- 铜 (第二层) 🟧 亮铜橙色 ---
    mat = bpy.data.materials.new("M_Copper")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.95, 0.55, 0.15, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.40
    bsdf.inputs["Metallic"].default_value = 0.90
    mats["copper"] = mat

    # --- 皮革 (最上层) 🟫 极深黑棕 ---
    mat = bpy.data.materials.new("M_Leather")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.10, 0.05, 0.02, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Metallic"].default_value = 0.0
    mats["leather"] = mat

    # --- 玻璃 ---
    mat = bpy.data.materials.new("M_Glass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Transmission Weight"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.01
    bsdf.inputs["IOR"].default_value = 1.45
    mats["glass"] = mat

    # --- LED 暖白 (Emission) ---
    mat = bpy.data.materials.new("LED_Warm")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    emission = mat.node_tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 0.88, 0.52, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    mat.node_tree.links.new(
        emission.outputs["Emission"],
        mat.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]
    )
    mats["led_warm"] = mat

    # --- LED 红色 (Emission) ---
    mat = bpy.data.materials.new("LED_Red")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    emission = mat.node_tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 0.07, 0.03, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    mat.node_tree.links.new(
        emission.outputs["Emission"],
        mat.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]
    )
    mats["led_red"] = mat

    return mats


# ===================================================
# 3. 创建房间
# ===================================================
def create_room(mats):
    # 地板 - 原版: X[-2.555,2.555], Y[-5.645,5.645]
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, -0.125))
    floor = bpy.context.active_object
    floor.name = "C_Floor"
    floor.scale = (5.110, 11.290, 1)
    floor.data.materials.append(mats["floor"])
    bpy.ops.object.transform_apply(scale=True)

    # 天花板 - 原版: X[-1.743,1.743], Y[-5.461,5.461]
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 3.125))
    ceil = bpy.context.active_object
    ceil.name = "C_Ceiling"
    ceil.scale = (3.486, 10.922, 1)
    ceil.data.materials.append(mats["ceiling"])
    bpy.ops.object.transform_apply(scale=True)

    # 左墙 - 原版: X[-1.487,-1.362], Y[-5.410,5.410], Z[-0.253,4.861]
    # 尺寸: X=0.125, Y=10.820, Z=5.114, 中心: X=-1.4245, Y=0, Z=2.304
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    wall_l = bpy.context.active_object
    wall_l.name = "C_WallL"
    wall_l.scale = (0.125, 10.820, 5.114)
    bpy.ops.object.transform_apply(scale=True)
    wall_l.location = (-1.4245, 0, 2.304)
    wall_l.data.materials.append(mats["wall"])

    # 右墙 - 原版: X[1.362,1.487], Y[-5.972,5.972], Z[-1.196,4.304]
    # 尺寸: X=0.125, Y=11.944, Z=5.500, 中心: X=1.4245, Y=0, Z=1.554
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    wall_r = bpy.context.active_object
    wall_r.name = "C_WallR"
    wall_r.scale = (0.125, 11.944, 5.500)
    bpy.ops.object.transform_apply(scale=True)
    wall_r.location = (1.4245, 0, 1.554)
    wall_r.data.materials.append(mats["wall"])


# ===================================================
# 4. 创建地板材质分区
# ===================================================
def create_floor_zones(mats):
    """用直接生成顶点的方式创建四层地面，确保法线朝上"""
    zones = [
        ("FL_Leather", "leather", 0.03),
        ("FL_Copper",  "copper",  0.02),
        ("FL_Corten",  "corten",  0.01),
        ("FL_Wood",    "wood",    0.00),
    ]
    for name, mat_key, z_off in zones:
        z = -0.125 + z_off
        mesh = bpy.data.meshes.new(name + "_mesh")
        verts = [(-1.81, -5.16, z), (1.81, -5.16, z), (-1.81, 5.16, z), (1.81, 5.16, z)]
        mesh.from_pydata(verts, [], [(0, 1, 3, 2)])
        mesh.update()
        mesh.polygons[0].use_smooth = False
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        if mat_key in mats:
            obj.data.materials.append(mats[mat_key])


# ===================================================
# 5. 创建玻璃面板（展签位）
# ===================================================
def create_glass_panels(mats):
    panels = [
        ("G_Front", (0, -4.5, 2.55),  (0.9, 0.006, 0.006)),
        ("G_Back",  (0,  4.5, 2.55),  (0.9, 0.006, 0.006)),
        ("G_Left",  (-0.9, 0, 2.55), (0.006, 4.5, 0.006)),
        ("G_Right", (0.9, 0, 2.55),  (0.006, 4.5, 0.006)),
    ]
    for name, loc, sc in panels:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        panel = bpy.context.active_object
        panel.name = name
        panel.scale = sc
        bpy.ops.object.transform_apply(scale=True)
        panel.data.materials.append(mats["glass"])


# ===================================================
# 6. 创建 Chip 镜面雕塑（30个）
# ===================================================
def create_chips(mats):
    # (中心X, 中心Y, 中心Z, 宽, 深, 高)
    chip_data = [
        (0.407, -3.315, 2.537, 0.054, 0.081, 0.066),
        (0.751, -0.889, 2.500, 0.052, 0.034, 0.117),
        (0.574, 0.864, 2.292, 0.045, 0.074, 0.123),
        (0.010, -1.365, 2.547, 0.066, 0.054, 0.063),
        (0.340, -0.555, 2.507, 0.020, 0.079, 0.075),
        (-0.106, 1.987, 2.344, 0.054, 0.091, 0.135),
        (-0.058, 0.949, 2.383, 0.029, 0.052, 0.128),
        (-0.262, 3.271, 2.495, 0.047, 0.035, 0.059),
        (-0.019, 2.220, 2.492, 0.054, 0.067, 0.105),
        (0.315, -1.667, 2.454, 0.032, 0.061, 0.105),
        (0.333, -1.970, 2.338, 0.039, 0.036, 0.067),
        (-0.516, -2.439, 2.419, 0.079, 0.030, 0.145),
        (-0.502, -2.344, 2.313, 0.024, 0.054, 0.102),
        (0.324, -3.214, 2.554, 0.017, 0.057, 0.129),
        (-0.518, -3.858, 2.579, 0.028, 0.080, 0.133),
        (-0.732, -3.017, 2.447, 0.053, 0.053, 0.142),
        (0.477, -2.359, 2.433, 0.061, 0.052, 0.100),
        (0.198, 0.943, 2.509, 0.069, 0.052, 0.075),
        (-0.535, -3.654, 2.251, 0.033, 0.063, 0.110),
        (0.333, -0.395, 2.491, 0.084, 0.029, 0.128),
        (-0.123, 0.383, 2.477, 0.083, 0.064, 0.133),
        (0.408, 0.595, 2.351, 0.015, 0.064, 0.117),
        (-0.010, -3.608, 2.264, 0.067, 0.022, 0.089),
        (0.551, 0.647, 2.583, 0.068, 0.086, 0.127),
        (-0.048, 1.303, 2.571, 0.040, 0.021, 0.103),
        (-0.249, -1.434, 2.485, 0.083, 0.022, 0.088),
        (0.514, 0.431, 2.409, 0.026, 0.049, 0.079),
        (0.801, 1.356, 2.440, 0.030, 0.054, 0.074),
        (0.426, -2.549, 2.442, 0.095, 0.017, 0.104),
        (0.179, -2.242, 2.305, 0.087, 0.032, 0.110),
    ]
    for i, (cx, cy, cz, w, d, h) in enumerate(chip_data):
        bpy.ops.mesh.primitive_cube_add(
            size=1.0, location=(cx, cy, cz))
        chip = bpy.context.active_object
        chip.name = f"Chip_{i:02d}"
        chip.scale = (w/2, d/2, h/2)
        bpy.ops.object.transform_apply(scale=True)
        chip.data.materials.append(mats["mirror"])


# ===================================================
# 7. 创建 LED 吊灯（100组）
# ===================================================
def create_leds(mats):
    # 每个 LED 的 (X, Y, Z, is_warm)
    # 暖白 15 个，红色 85 个
    # is_warm = True 表示暖白
    led_positions = [
        (0.564, 0.665, 2.517, False), (-0.329, -3.614, 2.351, False),
        (0.212, -1.162, 2.400, False), (0.681, 1.273, 2.483, False),
        (-0.525, -1.037, 2.616, False), (0.288, 2.949, 2.542, False),
        (-0.288, -1.997, 2.344, False), (-0.289, 1.337, 2.408, False),
        (-0.367, -2.179, 2.466, False), (0.621, -0.865, 2.347, False),
        (-0.638, -3.895, 2.308, False), (-0.121, -3.754, 2.404, False),
        (0.735, 3.103, 2.274, False), (0.058, -2.005, 2.494, False),
        (-0.072, 3.903, 2.577, False), (-0.501, 3.549, 2.575, False),
        (0.170, -2.986, 2.537, False), (0.047, -4.295, 2.383, False),
        (0.591, 2.852, 2.378, False), (0.697, -3.563, 2.440, False),
        (0.415, -3.196, 2.436, False), (0.581, -0.661, 2.344, False),
        (-0.466, -1.619, 2.618, False), (0.027, -3.259, 2.349, False),
        (-0.421, -2.406, 2.295, False), (0.632, 3.093, 2.295, False),
        (-0.446, -3.162, 2.597, False), (0.444, 2.644, 2.337, False),
        (-0.119, -0.284, 2.525, False), (-0.626, -0.837, 2.389, False),
        (-0.483, -0.442, 2.418, False), (0.660, -0.489, 2.571, False),
        (0.779, 2.890, 2.609, False), (-0.521, -0.123, 2.345, False),
        (-0.189, 4.174, 2.363, False), (-0.120, 3.933, 2.618, False),
        (-0.539, -1.748, 2.609, False), (0.387, -3.808, 2.474, False),
        (-0.534, 3.963, 2.298, False), (0.273, -2.277, 2.312, False),
        (0.147, 1.027, 2.417, False), (0.678, -2.543, 2.521, False),
        (0.268, -1.720, 2.381, False), (-0.065, 4.287, 2.619, False),
        (-0.366, 3.726, 2.578, False), (-0.534, 2.870, 2.516, False),
        (0.240, -4.233, 2.556, False), (0.685, -3.145, 2.310, False),
        (-0.355, 0.902, 2.521, False), (-0.368, -0.099, 2.587, False),
        (-0.119, -1.921, 2.271, False), (-0.371, 2.075, 2.463, False),
        (-0.663, 3.295, 2.586, False), (0.129, -3.026, 2.315, False),
        (0.462, 3.102, 2.585, False), (-0.620, 2.409, 2.579, False),
        (-0.539, 3.697, 2.573, False), (0.595, -4.087, 2.528, False),
        (0.471, 3.131, 2.554, False), (-0.611, 3.201, 2.571, False),
        (-0.062, -1.675, 2.548, False), (-0.479, -1.477, 2.573, False),
        (0.221, -0.863, 2.613, False), (-0.600, 4.045, 2.332, False),
        (-0.611, -0.563, 2.525, False), (0.018, -0.987, 2.472, False),
        (-0.777, 3.660, 2.458, False), (0.266, -1.168, 2.294, False),
        (-0.290, 2.993, 2.522, False), (-0.143, -0.839, 2.373, False),
        (0.687, 1.525, 2.586, False), (0.075, -4.297, 2.370, False),
        (0.241, -0.301, 2.425, False), (0.626, 2.546, 2.329, False),
        (0.207, -1.417, 2.556, False), (-0.430, -2.587, 2.279, False),
        (0.546, -3.674, 2.415, False), (0.306, -0.048, 2.355, False),
        (0.392, 2.322, 2.307, False), (0.714, 0.154, 2.288, False),
        (-0.068, 2.592, 2.504, False), (0.702, 3.366, 2.484, False),
        (0.516, 0.412, 2.584, False), (-0.376, -2.174, 2.493, False),
        (0.198, -1.938, 2.297, False), (-0.281, 0.345, 2.318, False),
        (0.322, -3.748, 2.413, False), (-0.457, -0.687, 2.587, False),
        (0.557, 2.284, 2.403, False), (0.395, 3.040, 2.604, False),
        (0.072, 0.888, 2.347, False), (-0.735, -1.409, 2.508, False),
        (-0.051, -3.202, 2.488, False), (0.100, -4.067, 2.495, False),
        (-0.702, -1.040, 2.344, False), (-0.189, 2.167, 2.561, False),
        (-0.750, 0.339, 2.620, False), (0.439, 1.305, 2.534, False),
        (-0.748, -2.990, 2.314, False), (-0.440, 1.715, 2.538, False),
    ]

    # 暖白位置索引（来自分析结果，共15个暖白）
    warm_indices = {4, 6, 7, 9, 10, 11, 17, 19, 23, 30, 32, 40, 42, 62, 74}

    for i, (x, y, z, _) in enumerate(led_positions):
        is_warm = i in warm_indices
        # LED 灯泡
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.015, location=(x, y, z))
        led = bpy.context.active_object
        led.name = f"LED_{i:03d}"
        led.data.materials.append(
            mats["led_warm"] if is_warm else mats["led_red"])

        # LW 灯线（略低于 LED）
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.003, depth=0.05,
            location=(x, y, z - 0.05))
        lw = bpy.context.active_object
        lw.name = f"LW_{i:03d}"
        lw.data.materials.append(mats["wire"])


# ===================================================
# 8. 创建悬挂线缆系统
# ===================================================
def create_suspension(mats):
    # 悬挂线：X=-0.9 和 X=0.9 两排，每排Y间隔1.5m
    y_positions = [-4.5, -3.0, -1.5, 0.0, 1.5, 3.0, 4.5]
    for x in [-0.9, 0.9]:
        for y in y_positions:
            name = f"Susp_{x:+.1f}_{y:+.1f}".replace("+", "").replace(".0", "")
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.005, depth=2.775,
                location=(x, y, 1.387))
            susp = bpy.context.active_object
            susp.name = name
            susp.data.materials.append(mats["wire"])

    # 交叉线 X 方向（Y轴方向跨越，16根）
    cw_x_positions = [
        (-4.072, 2.493), (-3.595, 2.517), (-2.953, 2.571),
        (-2.372, 2.500), (-1.916, 2.494), (-1.406, 2.551),
        (-0.895, 2.514), (-0.220, 2.555), (0.244, 2.561),
        (0.912, 2.491), (1.461, 2.574), (1.918, 2.509),
        (2.591, 2.530), (2.969, 2.502), (3.669, 2.562),
        (4.211, 2.578),
    ]
    for i, (y, z) in enumerate(cw_x_positions):
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.004, depth=1.8,
            location=(0, y, z))
        cw = bpy.context.active_object
        cw.name = f"CW_X_{i:02d}"
        cw.rotation_euler = (0, math.radians(90), 0)
        bpy.ops.object.transform_apply(rotation=True)
        cw.data.materials.append(mats["wire"])

    # 交叉线 Y 方向（X轴方向跨越，3根）
    cw_y_positions = [(-0.517, 2.588), (-0.010, 2.554), (0.546, 2.559)]
    for i, (x, z) in enumerate(cw_y_positions):
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.004, depth=1.0,
            location=(x, 0, z))
        cw = bpy.context.active_object
        cw.name = f"CW_Y_{i}"
        cw.data.materials.append(mats["wire"])


# ===================================================
# 9. 创建灯光系统
# ===================================================
def create_lights():
    # Rim Light（冷色背光）
    bpy.ops.object.light_add(
        type='AREA',
        location=(0, 4.5, 1.8),
        rotation=(math.radians(-90), 0, 0))
    rim = bpy.context.active_object
    rim.name = "Light_Rim"
    rim.data.energy = 12.0
    rim.data.color = (0.78, 0.86, 1.0)
    rim.data.size = 2.0

    # Warm Rake Light（暖色侧光）
    bpy.ops.object.light_add(
        type='AREA',
        location=(-2.302, 0.395, 0.106))
    warm = bpy.context.active_object
    warm.name = "Light_WarmRake"
    warm.data.energy = 22.0
    warm.data.color = (1.0, 0.85, 0.65)

    # Strip Lights（4条平行灯带）
    for y_pos in [-3, -1, 1, 3]:
        bpy.ops.object.light_add(
            type='AREA',
            location=(0, y_pos, 2.88),
            rotation=(0, 0, 0))
        strip = bpy.context.active_object
        strip.name = f"StripLight_{y_pos}"
        strip.data.energy = 28.0
        strip.data.color = (0.82, 0.88, 1.0)
        strip.data.size = 0.3


# ===================================================
# 10. 创建相机
# ===================================================
def create_camera():
    bpy.ops.object.camera_add(
        location=(-0.006, -8.947, 2.175),
        rotation=(1.438, 0, 0))
    cam = bpy.context.active_object
    cam.name = "Cam_Main"
    cam.data.lens = 24.0
    cam.data.clip_start = 0.1
    cam.data.clip_end = 1000.0
    bpy.context.scene.camera = cam


# ===================================================
# 主流程
# ===================================================
def build_scene():
    print("=== 开始重建场景 ===")
    clear_scene()
    print("✓ 清空场景")

    mats = create_materials()
    print("✓ 创建材质")

    create_room(mats)
    print("✓ 创建房间")

    create_floor_zones(mats)
    print("✓ 创建地板分区")

    create_glass_panels(mats)
    print("✓ 创建玻璃面板")

    create_chips(mats)
    print("✓ 创建30个Chip雕塑")

    create_leds(mats)
    print("✓ 创建100组LED吊灯")

    create_suspension(mats)
    print("✓ 创建悬挂线缆系统")

    create_lights()
    print("✓ 创建灯光系统")

    create_camera()
    print("✓ 创建相机")

    print("\n=== ✅ 场景重建完成 ===")
    print(f"   物体数: {len(bpy.data.objects)}")
    print(f"   材质数: {len(bpy.data.materials)}")


# 运！行！
build_scene()
