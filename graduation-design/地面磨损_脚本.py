"""
===================================================
  四层地面 · 程序化磨损系统
  布雷拉美术学院 · 雕塑装置地面材质
===================================================
  逻辑：
    四层地面（Leather → Copper → Corten → Wood）
    通过统一的程序化磨损遮罩控制各层显露
    磨损集中在中央通行带，沿走廊方向延伸

  遮罩生成：
    - 中央X梯度（0在边缘，1在中心）
    - Y方向磨损分布（中段+入口更明显）
    - Noise Texture 增加自然不规则性
    - Wave Texture 添加方向性擦痕
    - 特定位置的站立斑块

  层阈值：
    FL_Leather (最上层): mask < 0.35 → 可见
    FL_Copper  (第二层): mask 0.35~0.65 → 可见
    FL_Corten  (第三层): mask 0.65~0.88 → 可见
    FL_Wood    (最下层): mask > 0.88 → 可见
===================================================
"""

import bpy
import math
import random


# ===================================================
# 场景尺寸常量
# ===================================================
FLOOR_W = 3.62    # 地板X总宽
FLOOR_L = 10.32   # 地板Y总长
FLOOR_Z = -0.125  # 地板基准Z


# ===================================================
# 1. 创建程序化磨损遮罩节点组
# ===================================================
def create_wear_mask_group():
    """
    创建有机不规则的磨损遮罩节点组
    核心思路：不用笔直路径梯度，而是用多尺度噪声 + Voronoi 制造锈蚀般的不规则斑块
    路径通过噪声位移X坐标来扭曲
    """
    
    if "WearMask" in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups["WearMask"])
    
    group = bpy.data.node_groups.new(name="WearMask", type='ShaderNodeTree')
    group.interface.new_socket(name="UV", socket_type='NodeSocketVector', in_out='INPUT')
    group.interface.new_socket(name="Wear", socket_type='NodeSocketFloat', in_out='OUTPUT')
    group.interface.new_socket(name="Wear_Sharp", socket_type='NodeSocketFloat', in_out='OUTPUT')
    
    nodes = group.nodes
    links = group.links
    for n in list(nodes):
        nodes.remove(n)
    
    n_input = nodes.new("NodeGroupInput")
    n_input.location = (-2000, 0)
    
    # ========== UV 坐标系统 ==========
    n_sep = nodes.new("ShaderNodeSeparateXYZ")
    n_sep.location = (-1800, 200)
    links.new(n_input.outputs["UV"], n_sep.inputs[0])
    
    # ========== 噪声1: 大尺度路径扭曲 (Scale=1.5) ==========
    # 这个噪声用来位移X坐标，让通行带左右扭动
    n_warp_noise = nodes.new("ShaderNodeTexNoise")
    n_warp_noise.location = (-1600, 800)
    n_warp_noise.inputs["Scale"].default_value = 1.5
    n_warp_noise.inputs["Detail"].default_value = 4.0
    n_warp_noise.inputs["Roughness"].default_value = 0.6
    links.new(n_input.outputs["UV"], n_warp_noise.inputs[0])
    
    # 噪声映射到 -0.6~0.6 的位移幅度
    n_warp_map = nodes.new("ShaderNodeMapRange")
    n_warp_map.location = (-1400, 800)
    n_warp_map.inputs[1].default_value = 0.0
    n_warp_map.inputs[2].default_value = 1.0
    n_warp_map.inputs[3].default_value = -0.6
    n_warp_map.inputs[4].default_value = 0.6
    links.new(n_warp_noise.outputs["Fac"], n_warp_map.inputs[0])
    
    # ========== 噪声2: 中尺度斑块 (Scale=4) ==========
    # 这个噪声制造锈蚀斑块感
    n_patch_noise = nodes.new("ShaderNodeTexNoise")
    n_patch_noise.location = (-1600, 500)
    n_patch_noise.inputs["Scale"].default_value = 4.0
    n_patch_noise.inputs["Detail"].default_value = 5.0
    n_patch_noise.inputs["Roughness"].default_value = 0.7
    links.new(n_input.outputs["UV"], n_patch_noise.inputs[0])
    
    # ========== 噪声3: 小尺度锈蚀细节 (Scale=12) ==========
    n_detail_noise = nodes.new("ShaderNodeTexNoise")
    n_detail_noise.location = (-1600, 200)
    n_detail_noise.inputs["Scale"].default_value = 12.0
    n_detail_noise.inputs["Detail"].default_value = 3.0
    n_detail_noise.inputs["Roughness"].default_value = 0.5
    links.new(n_input.outputs["UV"], n_detail_noise.inputs[0])
    
    # ========== Voronoi: 有机细胞状斑块 ==========
    n_voronoi = nodes.new("ShaderNodeTexVoronoi")
    n_voronoi.location = (-1600, -100)
    n_voronoi.feature = 'F2'  # 用F2制造腐蚀边缘
    n_voronoi.inputs["Scale"].default_value = 6.0
    n_voronoi.inputs["Detail"].default_value = 2.0
    n_voronoi.inputs["Roughness"].default_value = 0.5
    links.new(n_input.outputs["UV"], n_voronoi.inputs[0])
    
    # ========== 构建扭曲的X路径 ==========
    # 用噪声位移后的X坐标
    n_wobble_x = nodes.new("ShaderNodeMath")
    n_wobble_x.operation = 'ADD'
    n_wobble_x.location = (-1200, 600)
    links.new(n_sep.outputs["X"], n_wobble_x.inputs[0])
    links.new(n_warp_map.outputs[0], n_wobble_x.inputs[1])
    
    # 绝对值
    n_abs_wobble = nodes.new("ShaderNodeMath")
    n_abs_wobble.operation = 'ABSOLUTE'
    n_abs_wobble.location = (-1000, 600)
    links.new(n_wobble_x.outputs[0], n_abs_wobble.inputs[0])
    
    # 映射: 中心=1, 边缘=0 (但边缘是扭曲的)
    n_path_grad = nodes.new("ShaderNodeMapRange")
    n_path_grad.location = (-800, 600)
    n_path_grad.inputs[1].default_value = 0.0
    n_path_grad.inputs[2].default_value = 1.8
    n_path_grad.inputs[3].default_value = 1.0
    n_path_grad.inputs[4].default_value = 0.0
    links.new(n_abs_wobble.outputs[0], n_path_grad.inputs[0])
    
    # ========== Y方向衰减 ==========
    # 两端轻度衰减，中间更磨损
    n_y_falloff = nodes.new("ShaderNodeMapRange")
    n_y_falloff.location = (-1400, -400)
    n_y_falloff.inputs[1].default_value = -5.5
    n_y_falloff.inputs[2].default_value = 5.5
    n_y_falloff.inputs[3].default_value = 0.3
    n_y_falloff.inputs[4].default_value = 0.3
    links.new(n_sep.outputs["Y"], n_y_falloff.inputs[0])
    
    n_y_peak = nodes.new("ShaderNodeMapRange")
    n_y_peak.location = (-1400, -600)
    n_y_peak.inputs[1].default_value = -3.0
    n_y_peak.inputs[2].default_value = 3.0
    n_y_peak.inputs[3].default_value = 0.0
    n_y_peak.inputs[4].default_value = 1.0
    links.new(n_sep.outputs["Y"], n_y_peak.inputs[0])
    
    n_y_entrance = nodes.new("ShaderNodeMapRange")
    n_y_entrance.location = (-1400, -800)
    n_y_entrance.inputs[1].default_value = -5.5
    n_y_entrance.inputs[2].default_value = -3.5
    n_y_entrance.inputs[3].default_value = 0.0
    n_y_entrance.inputs[4].default_value = 0.8  # 入口磨损
    links.new(n_sep.outputs["Y"], n_y_entrance.inputs[0])
    
    # 合成Y: max(基础, 中段峰值, 入口峰值)
    n_y_max1 = nodes.new("ShaderNodeMath")
    n_y_max1.operation = 'MAXIMUM'
    n_y_max1.location = (-1200, -500)
    links.new(n_y_peak.outputs[0], n_y_max1.inputs[0])
    links.new(n_y_entrance.outputs[0], n_y_max1.inputs[1])
    
    n_y_max2 = nodes.new("ShaderNodeMath")
    n_y_max2.operation = 'MAXIMUM'
    n_y_max2.location = (-1000, -500)
    links.new(n_y_max1.outputs[0], n_y_max2.inputs[0])
    links.new(n_y_falloff.outputs[0], n_y_max2.inputs[1])
    
    # ========== 有机斑块混合 ==========
    # Voronoi 斑块 (乘Y衰减)
    n_voronoi_mul = nodes.new("ShaderNodeMath")
    n_voronoi_mul.operation = 'MULTIPLY'
    n_voronoi_mul.location = (-1200, -100)
    links.new(n_voronoi.outputs["Distance"], n_voronoi_mul.inputs[0])
    links.new(n_y_max2.outputs[0], n_voronoi_mul.inputs[1])
    
    # Voronoi 映射强度
    n_voronoi_map = nodes.new("ShaderNodeMapRange")
    n_voronoi_map.location = (-1000, -100)
    n_voronoi_map.inputs[1].default_value = 0.0
    n_voronoi_map.inputs[2].default_value = 0.5
    n_voronoi_map.inputs[3].default_value = 0.0
    n_voronoi_map.inputs[4].default_value = 1.0
    links.new(n_voronoi_mul.outputs[0], n_voronoi_map.inputs[0])
    
    # ========== 合成主磨损 ==========
    # Component 1: 扭曲路径 (受Y衰减)
    n_path_y = nodes.new("ShaderNodeMath")
    n_path_y.operation = 'MULTIPLY'
    n_path_y.location = (-600, 500)
    links.new(n_path_grad.outputs[0], n_path_y.inputs[0])
    links.new(n_y_max2.outputs[0], n_path_y.inputs[1])
    
    # Component 2: 中尺度噪声斑块
    n_patch_map = nodes.new("ShaderNodeMapRange")
    n_patch_map.location = (-1200, 400)
    n_patch_map.inputs[1].default_value = 0.0
    n_patch_map.inputs[2].default_value = 1.0
    n_patch_map.inputs[3].default_value = 0.0
    n_patch_map.inputs[4].default_value = 0.5  # 噪声贡献度
    links.new(n_patch_noise.outputs["Fac"], n_patch_map.inputs[0])
    
    n_noise_y = nodes.new("ShaderNodeMath")
    n_noise_y.operation = 'MULTIPLY'
    n_noise_y.location = (-1000, 350)
    links.new(n_patch_map.outputs[0], n_noise_y.inputs[0])
    links.new(n_y_max2.outputs[0], n_noise_y.inputs[1])
    
    # Component 3: 小尺度细节
    n_detail_map = nodes.new("ShaderNodeMapRange")
    n_detail_map.location = (-1200, 200)
    n_detail_map.inputs[1].default_value = 0.0
    n_detail_map.inputs[2].default_value = 1.0
    n_detail_map.inputs[3].default_value = 0.0
    n_detail_map.inputs[4].default_value = 0.25
    links.new(n_detail_noise.outputs["Fac"], n_detail_map.inputs[0])
    
    # 混合: 路径 + 噪声斑块 + 细节
    n_main_mix = nodes.new("ShaderNodeMath")
    n_main_mix.operation = 'MAXIMUM'
    n_main_mix.location = (-400, 400)
    links.new(n_path_y.outputs[0], n_main_mix.inputs[0])
    links.new(n_noise_y.outputs[0], n_main_mix.inputs[1])
    
    n_add_detail = nodes.new("ShaderNodeMath")
    n_add_detail.operation = 'ADD'
    n_add_detail.location = (-200, 300)
    links.new(n_main_mix.outputs[0], n_add_detail.inputs[0])
    links.new(n_detail_map.outputs[0], n_add_detail.inputs[1])
    
    n_clamp_main = nodes.new("ShaderNodeClamp")
    n_clamp_main.location = (0, 300)
    links.new(n_add_detail.outputs[0], n_clamp_main.inputs[0])
    
    # ========== Voronoi 斑块叠加 ==========
    n_with_voronoi = nodes.new("ShaderNodeMath")
    n_with_voronoi.operation = 'MAXIMUM'
    n_with_voronoi.location = (200, 200)
    links.new(n_clamp_main.outputs[0], n_with_voronoi.inputs[0])
    links.new(n_voronoi_map.outputs[0], n_with_voronoi.inputs[1])
    
    n_clamp2 = nodes.new("ShaderNodeClamp")
    n_clamp2.location = (400, 200)
    links.new(n_with_voronoi.outputs[0], n_clamp2.inputs[0])
    
    # ========== 擦痕 (Wave) ==========
    n_wave = nodes.new("ShaderNodeTexWave")
    n_wave.wave_type = 'BANDS'
    n_wave.bands_direction = 'X'
    n_wave.location = (-1000, -1000)
    n_wave.inputs["Scale"].default_value = 10.0
    n_wave.inputs["Distortion"].default_value = 8.0
    n_wave.inputs["Detail"].default_value = 2.0
    n_wave.inputs["Detail Scale"].default_value = 3.0
    links.new(n_input.outputs["UV"], n_wave.inputs[0])
    
    # 擦痕强度
    n_scratch_map = nodes.new("ShaderNodeMapRange")
    n_scratch_map.location = (-800, -1000)
    n_scratch_map.inputs[1].default_value = 0.0
    n_scratch_map.inputs[2].default_value = 1.0
    n_scratch_map.inputs[3].default_value = 0.0
    n_scratch_map.inputs[4].default_value = 0.3
    links.new(n_wave.outputs["Fac"], n_scratch_map.inputs[0])
    
    # 擦痕与主遮罩叠加
    n_with_scratch = nodes.new("ShaderNodeMath")
    n_with_scratch.operation = 'MAXIMUM'
    n_with_scratch.location = (600, 0)
    links.new(n_clamp2.outputs[0], n_with_scratch.inputs[0])
    links.new(n_scratch_map.outputs[0], n_with_scratch.inputs[1])
    
    # ========== 边缘衰减 (不要完全干净，边缘也有自然斑驳) ==========
    n_edge = nodes.new("ShaderNodeMapRange")
    n_edge.location = (-1000, -1200)
    n_edge.inputs[1].default_value = 0.0
    n_edge.inputs[2].default_value = 1.8
    n_edge.inputs[3].default_value = 0.6
    n_edge.inputs[4].default_value = 0.0
    links.new(n_abs_wobble.outputs[0], n_edge.inputs[0])
    
    # 给边缘加一点随机斑驳，不要完全干净
    n_edge_noise = nodes.new("ShaderNodeTexNoise")
    n_edge_noise.location = (-1200, -1400)
    n_edge_noise.inputs["Scale"].default_value = 8.0
    n_edge_noise.inputs["Detail"].default_value = 2.0
    links.new(n_input.outputs["UV"], n_edge_noise.inputs[0])
    
    n_edge_noise_map = nodes.new("ShaderNodeMapRange")
    n_edge_noise_map.location = (-1000, -1400)
    n_edge_noise_map.inputs[1].default_value = 0.4
    n_edge_noise_map.inputs[2].default_value = 1.0
    n_edge_noise_map.inputs[3].default_value = 0.0
    n_edge_noise_map.inputs[4].default_value = 0.3
    links.new(n_edge_noise.outputs["Fac"], n_edge_noise_map.inputs[0])
    
    n_edge_combined = nodes.new("ShaderNodeMath")
    n_edge_combined.operation = 'MAXIMUM'
    n_edge_combined.location = (-800, -1300)
    links.new(n_edge.outputs[0], n_edge_combined.inputs[0])
    links.new(n_edge_noise_map.outputs[0], n_edge_combined.inputs[1])
    
    # 边缘乘到主遮罩上
    n_final_mul = nodes.new("ShaderNodeMath")
    n_final_mul.operation = 'MULTIPLY'
    n_final_mul.location = (800, 200)
    links.new(n_with_scratch.outputs[0], n_final_mul.inputs[0])
    links.new(n_edge_combined.outputs[0], n_final_mul.inputs[1])
    
    n_final_clamp = nodes.new("ShaderNodeClamp")
    n_final_clamp.location = (1000, 200)
    links.new(n_final_mul.outputs[0], n_final_clamp.inputs[0])
    
    # ========== 输出 ==========
    n_output = nodes.new("NodeGroupOutput")
    n_output.location = (1200, 400)
    links.new(n_final_clamp.outputs[0], n_output.inputs["Wear"])
    
    # Wear_Sharp: 擦痕增强版
    n_sharp = nodes.new("ShaderNodeMath")
    n_sharp.operation = 'MULTIPLY'
    n_sharp.location = (800, -200)
    links.new(n_final_clamp.outputs[0], n_sharp.inputs[0])
    
    n_sharp_add = nodes.new("ShaderNodeMath")
    n_sharp_add.operation = 'MULTIPLY'
    n_sharp_add.location = (600, -300)
    n_sharp_add.inputs[1].default_value = 1.5
    links.new(n_scratch_map.outputs[0], n_sharp_add.inputs[0])
    links.new(n_sharp_add.outputs[0], n_sharp.inputs[1])
    
    n_sharp_clamp = nodes.new("ShaderNodeClamp")
    n_sharp_clamp.location = (1000, -200)
    links.new(n_sharp.outputs[0], n_sharp_clamp.inputs[0])
    links.new(n_sharp_clamp.outputs[0], n_output.inputs["Wear_Sharp"])
    
    return group


# ===================================================
# 2. 创建带磨损的四层材质
# ===================================================
def create_wear_material(name, base_color, roughness, metallic, 
                          threshold_low, threshold_high,
                          wear_boost=0.0, extra_roughness=0.0):
    """
    创建带磨损遮罩的材质
    
    参数:
      name: 材质名称
      base_color: 基础色 (R,G,B)
      roughness: 粗糙度
      metallic: 金属度
      threshold_low: 磨损阈值下限 (mask<此值=完全可见)
      threshold_high: 磨损阈值上限 (mask>此值=完全透明)
      wear_boost: 磨损区域额外属性调整
      extra_roughness: 磨损区域粗糙度变化
    """
    # 如果已存在，先删除重建
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # 清空默认节点
    for n in list(nodes):
        nodes.remove(n)
    
    # === 节点布局 (从左到右) ===
    
    # 1. 纹理坐标
    n_tex = nodes.new("ShaderNodeTexCoord")
    n_tex.location = (-1600, 0)
    
    # 2. 磨损遮罩组
    group = bpy.data.node_groups.get("WearMask")
    n_mask = nodes.new("ShaderNodeGroup")
    n_mask.node_tree = group
    n_mask.location = (-1200, 0)
    
    # 3. 阈值控制 (ColorRamp) — 控制正常↔磨损混合
    # mask低=正常, mask高=磨损
    n_ramp = nodes.new("ShaderNodeValToRGB")
    n_ramp.location = (-900, 200)
    n_ramp.color_ramp.elements[0].position = threshold_low
    n_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)   # 黑色 → Fac=0 → 正常材质
    n_ramp.color_ramp.elements[1].position = threshold_high
    n_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)   # 白色 → Fac=1 → 磨损材质
    
    # 4. 主材质 (Principled BSDF)
    n_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.location = (-600, 400)
    n_bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    n_bsdf.inputs["Roughness"].default_value = roughness
    n_bsdf.inputs["Metallic"].default_value = metallic
    
    # 5. 磨损区域颜色微调
    n_worn_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    n_worn_bsdf.location = (-600, -100)
    # 磨损区域颜色略亮/略暗，粗糙度变化
    worn_color = tuple(min(1.0, c * (1.0 + wear_boost)) for c in base_color)
    n_worn_bsdf.inputs["Base Color"].default_value = (*worn_color, 1.0)
    n_worn_bsdf.inputs["Roughness"].default_value = max(0, min(1, roughness + extra_roughness))
    n_worn_bsdf.inputs["Metallic"].default_value = metallic
    
    # 6. Mix Shader: 正常 ↔ 磨损
    n_mix = nodes.new("ShaderNodeMixShader")
    n_mix.location = (-300, 200)
    
    # 7. Transparent BSDF (让磨损到极限时变透明)
    n_trans = nodes.new("ShaderNodeBsdfTransparent")
    n_trans.location = (-600, 600)
    
    # 8. Mix: 磨损材质 ↔ 透明
    n_final_mix = nodes.new("ShaderNodeMixShader")
    n_final_mix.location = (0, 200)
    
    # 9. 输出
    n_out = nodes.new("ShaderNodeOutputMaterial")
    n_out.location = (300, 200)
    
    # ---- 连线 ----
    # 纹理坐标 → 遮罩组
    links.new(n_tex.outputs["Object"], n_mask.inputs["UV"])
    
    # 遮罩 → ColorRamp
    links.new(n_mask.outputs["Wear"], n_ramp.inputs[0])
    
    # 主材质
    links.new(n_bsdf.outputs["BSDF"], n_mix.inputs[1])
    links.new(n_worn_bsdf.outputs["BSDF"], n_mix.inputs[2])
    links.new(n_ramp.outputs[0], n_mix.inputs[0])
    
    # 混合透明
    links.new(n_mix.outputs[0], n_final_mix.inputs[1])
    links.new(n_trans.outputs["BSDF"], n_final_mix.inputs[2])
    
    # 用同样的遮罩控制透明度，但threshold更高一点
    # 用 Invert 节点
    n_invert = nodes.new("ShaderNodeInvert")
    n_invert.location = (-900, 0)
    n_invert.inputs[0].default_value = 0.0  # factor
    
    # 第二层遮罩透明度控制: mask超过threshold_high后开始变透明
    # mask低=不透明(可见), mask高=透明(露出下层)
    n_alpha_ramp = nodes.new("ShaderNodeValToRGB")
    n_alpha_ramp.location = (-900, -200)
    n_alpha_ramp.color_ramp.elements[0].position = threshold_high
    n_alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # 黑色 → Fac=0 → 层可见
    n_alpha_ramp.color_ramp.elements[1].position = min(1.0, threshold_high + 0.2)
    n_alpha_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # 白色 → Fac=1 → 透明
    
    links.new(n_mask.outputs["Wear"], n_alpha_ramp.inputs[0])
    links.new(n_alpha_ramp.outputs[0], n_final_mix.inputs[0])
    
    # 输出
    links.new(n_final_mix.outputs[0], n_out.inputs["Surface"])
    
    # 开启透明
    mat.blend_method = 'BLEND'
    mat.shadow_method = 'HASHED'
    
    return mat


# ===================================================
# 3. 应用磨损材质到四个地板分区
# ===================================================
def apply_wear_to_floors():
    """替换四层地板的材质为带磨损的版本"""
    
    # 确保 WearMask 节点组存在
    wear_group = bpy.data.node_groups.get("WearMask")
    if not wear_group:
        wear_group = create_wear_mask_group()
    
    # === 四层材质定义 ===
    # (对象名, 材质名, 颜色, 粗糙度, 金属度, 阈值低, 阈值高, 磨损增益, 磨损粗糙度变化)
    # 阈值越低=越容易被磨掉(露出下层)
    layer_configs = [
        # FL_Leather (最上层): 深黑棕皮革 🟫 — 最高对比度
        ("FL_Leather", "M_Leather_Worn", 
         (0.10, 0.05, 0.02), 0.90, 0.0,  # 极深黑棕
         0.0, 0.40,
         0.0, 0.15),       # 磨损区域略发亮
         
        # FL_Copper (第二层): 亮铜橙色 🟧 — 一眼就看到露铜
        ("FL_Copper", "M_Copper_Worn",
         (0.95, 0.55, 0.15), 0.40, 0.90,  # 亮铜、高金属
         0.30, 0.70,
         0.10, -0.20),      # 踩亮区域更亮更滑
         
        # FL_Corten (第三层): 锈红色 🔴 — 和铜明显区分
        ("FL_Corten", "M_Corten_Worn",
         (0.60, 0.18, 0.08), 0.70, 0.30,  # 红锈色
         0.60, 0.88,
         0.0, 0.0),
         
        # FL_Wood (最下层): 暖黄木色 🟨 — 和锈红明显区分
        ("FL_Wood", "M_Wood_Worn",
         (0.75, 0.55, 0.25), 0.75, 0.0,  # 暖黄木
         0.80, 0.95,
         0.0, 0.0),
    ]
    
    for obj_name, mat_name, color, rough, metal, t_low, t_high, w_boost, w_rough in layer_configs:
        mat = create_wear_material(mat_name, color, rough, metal, t_low, t_high, w_boost, w_rough)
        obj = bpy.data.objects.get(obj_name)
        if obj and obj.data.materials:
            obj.data.materials[0] = mat
            print(f"  ✓ {obj_name} → {mat_name}")
        else:
            print(f"  ✗ {obj_name} 未找到或无材质槽")
    
    print("\n材质应用完成！")


# ===================================================
# 4. 额外的擦痕细节 (几何层面)
# ===================================================
def add_scratch_details():
    """在皮革层表面添加一些几何擦痕线"""
    
    scratch_obj = bpy.data.objects.get("FL_Leather")
    if not scratch_obj:
        return
    
    # 创建一条细长的划痕作为辅助装饰
    # 使用曲线路径沿走廊方向
    scratch_count = 12
    scratches = []
    
    random.seed(42)
    
    for i in range(scratch_count):
        # 随机位置，但集中在中央通道
        y = random.uniform(-4.5, 4.0)
        x = random.uniform(-0.4, 0.4)
        length = random.uniform(0.3, 1.2)
        angle = random.uniform(-0.2, 0.2)  # 略微偏角
        
        # 创建曲线
        curve_data = bpy.data.curves.new(name=f"Scratch_{i:02d}", type='CURVE')
        curve_data.dimensions = '3D'
        curve_data.resolution_u = 1
        
        spline = curve_data.splines.new('BEZIER')
        spline.bezier_points.add(1)
        
        p0 = spline.bezier_points[0]
        p1 = spline.bezier_points[1]
        
        p0.co = (x, y, -0.094)  # 略高于皮革表面
        p1.co = (x + math.sin(angle) * length, y + math.cos(angle) * length, -0.094)
        
        p0.handle_right_type = 'AUTO'
        p0.handle_left_type = 'AUTO'
        p1.handle_right_type = 'AUTO'
        p1.handle_left_type = 'AUTO'
        
        curve_obj = bpy.data.objects.new(f"Scratch_{i:02d}", curve_data)
        bpy.context.collection.objects.link(curve_obj)
        
        # 设置材质 (深色细线)
        scratch_mat = bpy.data.materials.get("M_Scratch")
        if not scratch_mat:
            scratch_mat = bpy.data.materials.new("M_Scratch")
            scratch_mat.use_nodes = True
            bsdf = scratch_mat.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = (0.08, 0.06, 0.04, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.3
        
        curve_obj.data.materials.append(scratch_mat)
        curve_obj.data.bevel_depth = 0.002
        curve_obj.data.fill_mode = 'FULL'
        
        scratches.append(curve_obj)
    
    print(f"  ✓ 添加了 {scratch_count} 条几何擦痕")
    return scratches


# ===================================================
# 5. 主流程
# ===================================================
def apply_floor_wear():
    print("=" * 50)
    print("  四层地面 · 程序化磨损系统")
    print("=" * 50)
    
    # 1. 创建磨损遮罩节点组
    print("\n[1/3] 创建磨损遮罩节点组...")
    create_wear_mask_group()
    print("  ✓ WearMask 节点组已创建")
    
    # 2. 应用磨损材质到四层地板
    print("\n[2/3] 应用磨损材质...")
    apply_wear_to_floors()
    
    # 3. 添加几何擦痕
    print("\n[3/3] 添加几何擦痕...")
    add_scratch_details()
    
    print("\n" + "=" * 50)
    print("  ✅ 磨损系统应用完成！")
    print("=" * 50)
    print("")
    print("  四层磨损逻辑:")
    print("  ┌─────────────────────────────────────────┐")
    print("  │ FL_Leather (最长通行带磨损)              │")
    print("  │   ↓ mask > 0.4                          │")
    print("  │ FL_Copper (斑块状露铜)                   │")
    print("  │   ↓ mask > 0.7                          │")
    print("  │ FL_Corten (局部红锈)                     │")
    print("  │   ↓ mask > 0.88                         │")
    print("  │ FL_Wood (极少数深点可见)                  │")
    print("  └─────────────────────────────────────────┘")


# 执行
apply_floor_wear()
