"""
========================================================================
《Auto-Sculpture / Body Shaped by Data》  v2
程序生成雕塑 —— 怪石 / 太湖石 / 风化石灰岩 / 珊瑚石 / 抽象身体残骸

v2 改进（针对"主体没连成一体 + 太光滑 + 孔太少"）：
  * metaball 改成中央脊柱+偏移团块，强制重叠 => 主体一定是一整块
  * remesh 后自动删除飘散碎块 keep_largest_part() => 不再有飘球
  * 从雕塑表面顶点采样放置密集小孔（沿法线嵌入，真正开口）
  * Voronoi + Clouds 多层 Displace => 致密多孔的风化石灰岩质感

使用方法：
1. 打开 Blender -> Scripting 工作区
2. 新建文本，把本文件内容全部粘贴进去
3. 按 Run Script (▶)，等待完成
4. 完成后自动：导出 STL / 渲染 PNG / 保存 .blend 到 OUTPUT_DIR
========================================================================
"""

import bpy
import bmesh
import math
import random
import os
from mathutils import Vector

# ------------------------------------------------------------------
# 0. 输出路径
# ------------------------------------------------------------------
OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "AutoSculpture_Output")
os.makedirs(OUTPUT_DIR, exist_ok=True)
STL_PATH    = os.path.join(OUTPUT_DIR, "auto_sculpture.stl")
RENDER_PATH = os.path.join(OUTPUT_DIR, "auto_sculpture_render.png")
BLEND_PATH  = os.path.join(OUTPUT_DIR, "auto_sculpture.blend")

# ==================================================================
# 工作流开关 —— 调数据/调形态时把下面三个慢步骤关掉，几秒看到结果；
#              定稿后再全部设 True，跑最终成品。
# ==================================================================
QUICK_PREVIEW = True    # True=快速预览(粗voxel/少孔/不渲染) / False=最终高质量

DO_RENDER      = False   # 是否渲染并保存 PNG（最慢，预览时建议 False）
DO_EXPORT_STL  = False   # 是否导出 STL
DO_SAVE_BLEND  = False   # 是否另存 .blend

# 一键定稿：想出最终成品时，把上面 4 个改成：
#   QUICK_PREVIEW=False, DO_RENDER=True, DO_EXPORT_STL=True, DO_SAVE_BLEND=True

# （可选）命令行后台跑时，用环境变量临时覆盖上面 4 个开关，无需改文件：
#   PowerShell: $env:AS_FINAL='1'; blender --background --python 本脚本
# 设 AS_FINAL=1 等价于上面"一键定稿"。也可单独用 AS_QUICK/AS_RENDER/AS_STL/AS_BLEND。
def _envflag(name, default):
    v = os.environ.get(name)
    return default if v is None else (v == '1')

if os.environ.get('AS_FINAL') == '1':
    QUICK_PREVIEW, DO_RENDER, DO_EXPORT_STL, DO_SAVE_BLEND = False, True, True, True
QUICK_PREVIEW = _envflag('AS_QUICK',  QUICK_PREVIEW)
DO_RENDER     = _envflag('AS_RENDER', DO_RENDER)
DO_EXPORT_STL = _envflag('AS_STL',    DO_EXPORT_STL)
DO_SAVE_BLEND = _envflag('AS_BLEND',  DO_SAVE_BLEND)

# ------------------------------------------------------------------
# 1. 随机种子 —— 改这个数字可以得到完全不同的怪石形态
# ------------------------------------------------------------------
SEED = 7
random.seed(SEED)

# ==================================================================
# 2. 你要修改的 4 个数据 —— 只改这里
#    （填你的真实健康数据，括号里是大致正常范围参考）
# ==================================================================
SLEEP_HOURS    = 6.5    # 睡眠时长(小时)        -> 控制【模型高低】     参考 4~9
BLOOD_PRESSURE = 120    # 血压/收缩压(mmHg)     -> 控制【模型宽和长】   参考 90~160
URIC_ACID      = 360    # 尿酸(μmol/L)          -> 控制【孔洞多少】     参考 200~500
BLOOD_SUGAR    = 6.0    # 血糖(mmol/L)          -> 控制【分散程度】     参考 4~12


# ------------------------------------------------------------------
# 3. 工具函数
# ------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def remap(value, in_min, in_max, out_min, out_max):
    t = clamp((value - in_min) / (in_max - in_min), 0.0, 1.0)
    return out_min + t * (out_max - out_min)


# ------------------------------------------------------------------
# 4. 数据 -> 雕塑参数（"数据塑造身体"的映射逻辑）
#    想调灵敏度，就改 remap() 里的输入范围或输出范围。
# ------------------------------------------------------------------
# 睡眠 -> 高低（睡得越多越高挑站立；越少越矮）
HEIGHT_FACTOR   = remap(SLEEP_HOURS, 4, 9, 0.80, 1.55)

# 血压 -> 宽和长（血压越高，横向越宽越膨胀；越低越瘦）
WIDTH_FACTOR    = remap(BLOOD_PRESSURE, 90, 160, 0.80, 1.40)

# 尿酸 -> 孔洞数量（尿酸越高，侵蚀/结晶越多 -> 孔越多）
FRAGMENT_FACTOR = remap(URIC_ACID, 200, 500, 0.6, 1.9)

# 血糖 -> 分散程度（血糖越高，团块越向外扩散、越破碎松散）
DISPERSION_FACTOR = remap(BLOOD_SUGAR, 4, 12, 0.5, 1.6)

# 兼容旧变量名：体积≈宽度，不再单独使用塌陷
VOLUME_FACTOR   = WIDTH_FACTOR
COLLAPSE_FACTOR = 0.0

print("=== Auto-Sculpture 参数 ===")
print("睡眠 %.1fh -> HEIGHT_FACTOR    : %.3f" % (SLEEP_HOURS, HEIGHT_FACTOR))
print("血压 %-3d  -> WIDTH_FACTOR     : %.3f" % (BLOOD_PRESSURE, WIDTH_FACTOR))
print("尿酸 %-3d  -> FRAGMENT_FACTOR  : %.3f" % (URIC_ACID, FRAGMENT_FACTOR))
print("血糖 %.1f  -> DISPERSION_FACTOR: %.3f" % (BLOOD_SUGAR, DISPERSION_FACTOR))


# ==================================================================
# 5. 造型旋钮 —— 这些是你最常调整的参数
# ==================================================================
BASE_HEIGHT   = 2.4     # 整体高度(米)，最终高度 = BASE_HEIGHT * HEIGHT_FACTOR
BASE_RADIUS   = 0.50    # 主体粗壮度（越大越厚重）
N_ELEMENTS    = 8       # 竖向脊柱节数（越多形体越复杂/越像分节残骸）
BODY_LIKENESS = 0.45    # 0=更像怪石(随机) / 1=更像身体残骸(分节贴中轴)

# --- 三种孔洞数量（受 unlock 数据 FRAGMENT_FACTOR 调制）---
LARGE_HOLES_BASE  = 2    # 大穿孔（能看穿）
MEDIUM_HOLES_BASE = 6    # 中型空洞（被掏空的窟窿）
SMALL_HOLES_BASE  = 110  # 小型腐蚀孔（密集多孔感的主力）

LARGE_HOLES  = max(1, round(LARGE_HOLES_BASE  * FRAGMENT_FACTOR))
MEDIUM_HOLES = max(2, round(MEDIUM_HOLES_BASE * FRAGMENT_FACTOR))
SMALL_HOLES  = max(40, round(SMALL_HOLES_BASE * FRAGMENT_FACTOR))

# --- voxel remesh 精度（越小越精细、越能保留小孔，但越慢/面数越多）---
VOXEL_COARSE = 0.050    # 第一次：先把主体融成实体
VOXEL_FINE   = 0.028    # 第二次：保留孔洞细节

# --- 表面风化强度（这套强值=你喜欢的嶙峋多孔craggy效果）---
PIT_STRENGTH    = 0.80   # Voronoi 致密麻点（多孔感）—— 强值会撕裂，靠 14b 愈合修复
ROUGH_STRENGTH  = 0.60   # 大尺度起伏
GRIT_STRENGTH   = 0.06   # 细颗粒粗糙

# --- 表面粗糙度（越大越像石膏/石灰岩）---
SURFACE_ROUGHNESS = 0.92

# --- 快速预览模式：自动降精度、减孔，几秒看形体（不影响数据映射逻辑）---
if QUICK_PREVIEW:
    VOXEL_COARSE = 0.075
    VOXEL_FINE   = 0.050
    SMALL_HOLES  = max(20, SMALL_HOLES // 2)

print("孔洞数量  大:%d 中:%d 小:%d" % (LARGE_HOLES, MEDIUM_HOLES, SMALL_HOLES))
print("模式:", "快速预览" if QUICK_PREVIEW else "最终高质量")


# ------------------------------------------------------------------
# 6. 清空场景
# ------------------------------------------------------------------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.metaballs, bpy.data.materials,
                 bpy.data.textures, bpy.data.lights, bpy.data.cameras):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


clear_scene()


# ------------------------------------------------------------------
# 7. 工具：删除一切飘散碎块，只保留最大的连通体（保证一整块）
# ------------------------------------------------------------------
def keep_largest_part(obj, new_name="AutoSculpture"):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    if not parts:
        return obj
    largest = max(parts, key=lambda o: len(o.data.polygons))
    for o in parts:
        if o is not largest:
            bpy.data.objects.remove(o, do_unlink=True)
    largest.name = new_name
    bpy.context.view_layer.objects.active = largest
    return largest


# ------------------------------------------------------------------
# 8. Metaball 主体：中央脊柱(强制重叠) + 偏移团块 => 一定连成一体
# ------------------------------------------------------------------
mb_data = bpy.data.metaballs.new("SculptureMeta")
mb_data.resolution = 0.10
mb_data.render_resolution = 0.10
mb_data.threshold = 0.8          # 阈值偏低 => 元素更容易融合
mb_obj = bpy.data.objects.new("SculptureMeta", mb_data)
bpy.context.collection.objects.link(mb_obj)

total_height = BASE_HEIGHT * HEIGHT_FACTOR
spacing = total_height / (N_ELEMENTS - 1)
golden_angle = math.pi * (3 - math.sqrt(5))


def add_meta(co, radius, stiffness=2.0):
    e = mb_data.elements.new()
    e.co = co
    e.radius = radius
    e.stiffness = stiffness
    return e


for i in range(N_ELEMENTS):
    t = i / (N_ELEMENTS - 1)          # 0(底)~1(顶)
    z = i * spacing

    # 上下收窄的锥形轮廓（注意：宽度由 WIDTH_FACTOR 在最后统一横向缩放，
    # 这里不乘宽度，避免把高度也撑大）
    taper = 1.0 - 0.30 * abs(t - 0.5) * 2
    core_r = BASE_RADIUS * taper

    # --- (a) 中央脊柱元素：半径 > 间距，保证上下一定重叠相连 ---
    # 轻微随机摆动中轴，避免呆板
    sway = BASE_RADIUS * 0.18
    cx = math.sin(i * 0.9) * sway + random.uniform(-0.04, 0.04)
    cy = math.cos(i * 0.7) * sway + random.uniform(-0.04, 0.04)
    spine_r = max(core_r * 0.85, spacing * 0.85)   # 关键：>=间距 => 必连
    zc = z
    add_meta((cx, cy, zc), spine_r)

    # --- (b) 偏移团块：制造不对称怪石轮廓 ---
    #     血糖(DISPERSION_FACTOR) 越高 -> 团块越多、越向外扩散、越松散破碎
    n_lobes = random.randint(1, 1 + round(DISPERSION_FACTOR))
    for _ in range(n_lobes):
        ang = i * golden_angle * (0.6 + 0.4 * (1 - BODY_LIKENESS)) + random.uniform(-0.6, 0.6)
        spread = BASE_RADIUS * (0.9 - 0.5 * BODY_LIKENESS) * DISPERSION_FACTOR
        dist = spread * (0.4 + 0.6 * t) * random.uniform(0.4, 0.9)
        # 限制偏移，确保团块仍与脊柱重叠（保持一整块）
        lobe_r = core_r * random.uniform(0.55, 0.95)
        dist = min(dist, spine_r + lobe_r * 0.6)
        lx = cx + math.cos(ang) * dist
        ly = cy + math.sin(ang) * dist
        add_meta((lx, ly, zc + random.uniform(-0.1, 0.1) * spacing), lobe_r)

print("Metaball 元素数量:", len(mb_data.elements))


# ------------------------------------------------------------------
# 9. Metaball -> Mesh -> voxel remesh -> 只保留最大连通体
# ------------------------------------------------------------------
bpy.context.view_layer.objects.active = mb_obj
mb_obj.select_set(True)
bpy.ops.object.convert(target='MESH')
sculpture = bpy.context.view_layer.objects.active
sculpture.name = "AutoSculpture"

rm = sculpture.modifiers.new("Remesh_Base", 'REMESH')
rm.mode = 'VOXEL'
rm.voxel_size = VOXEL_COARSE
rm.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier=rm.name)

sculpture = keep_largest_part(sculpture)   # <- 删除飘球/碎块
print("主体连通体面数:", len(sculpture.data.polygons))


# ------------------------------------------------------------------
# 10. 计算包围信息
# ------------------------------------------------------------------
bpy.context.view_layer.update()
mw = sculpture.matrix_world
wverts = [mw @ v.co for v in sculpture.data.vertices]
dims = sculpture.dimensions
body_radius = max(dims.x, dims.y) * 0.5
body_height = dims.z
center_x = sum(v.x for v in wverts) / len(wverts)
center_y = sum(v.y for v in wverts) / len(wverts)
z_min = min(v.z for v in wverts)
print("主体尺寸:", tuple(round(d, 2) for d in dims), " body_radius:", round(body_radius, 3))


# ------------------------------------------------------------------
# 11. 用 bmesh 一次性构建所有切割球（高效，几百个也很快）
# ------------------------------------------------------------------
cutter_bm = bmesh.new()


def add_sphere_to_bm(loc, radius, subdivisions=1, scale=(1, 1, 1), rot_z=0.0):
    try:
        ret = bmesh.ops.create_icosphere(cutter_bm, subdivisions=subdivisions, radius=radius)
    except TypeError:
        # 旧版 Blender 用 diameter
        ret = bmesh.ops.create_icosphere(cutter_bm, subdivisions=subdivisions, diameter=radius)
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    for v in ret['verts']:
        x, y, zz = v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]
        v.co.x = x * cz - y * sz + loc[0]
        v.co.y = x * sz + y * cz + loc[1]
        v.co.z = zz + loc[2]


# --- 11.1 大穿孔（贯穿主体，能看穿）---
for _ in range(LARGE_HOLES):
    t = random.uniform(0.3, 0.8)
    z = z_min + t * body_height
    r = body_radius * random.uniform(0.45, 0.65)
    if random.random() < 0.5:
        scale = (3.0, 0.85, 0.85)
    else:
        scale = (0.85, 3.0, 0.85)
    loc = (center_x + random.uniform(-0.1, 0.1) * body_radius,
           center_y + random.uniform(-0.1, 0.1) * body_radius, z)
    add_sphere_to_bm(loc, r, subdivisions=2, scale=scale, rot_z=random.uniform(0, math.pi))

# --- 11.2 中型空洞（嵌入主体的大窟窿）---
for _ in range(MEDIUM_HOLES):
    t = random.uniform(0.1, 0.95)
    z = z_min + t * body_height
    r = body_radius * random.uniform(0.28, 0.48)
    ang = random.uniform(0, math.tau)
    dist = body_radius * random.uniform(0.45, 0.9)
    loc = (center_x + math.cos(ang) * dist, center_y + math.sin(ang) * dist, z)
    add_sphere_to_bm(loc, r, subdivisions=2,
                     scale=(random.uniform(0.8, 1.3),) * 1 + (random.uniform(0.8, 1.3), random.uniform(0.8, 1.3)))

# --- 11.3 小型腐蚀孔：从表面顶点采样 + 沿法线嵌入 => 真正开口、密集多孔 ---
# 不均匀分布：随机选若干"侵蚀热区"，部分小孔聚集其周围
verts = sculpture.data.vertices
n_v = len(verts)
nrm3 = mw.to_3x3()

# 侵蚀热区中心（制造不均匀的孔簇）
n_hot = random.randint(4, 7)
hot_centers = []
for _ in range(n_hot):
    vi = random.randrange(n_v)
    hot_centers.append(mw @ verts[vi].co)
hot_radius = body_height * 0.28

min_pore = VOXEL_FINE * 1.6   # 太小的孔会被 remesh 抹掉，设下限
placed = 0
attempts = 0
while placed < SMALL_HOLES and attempts < SMALL_HOLES * 12:
    attempts += 1
    vi = random.randrange(n_v)
    p = mw @ verts[vi].co
    # 60% 的孔要求靠近某个热区，制造不均匀聚集
    if random.random() < 0.6:
        hc = random.choice(hot_centers)
        if (p - hc).length > hot_radius * random.uniform(0.4, 1.0):
            continue
    nrm = (nrm3 @ verts[vi].normal).normalized()
    r = max(min_pore, body_radius * random.uniform(0.05, 0.14))
    # 沿法线略微嵌入，使孔在表面开口
    loc = p - nrm * (r * 0.55)
    sc = (random.uniform(0.7, 1.4), random.uniform(0.7, 1.4), random.uniform(0.7, 1.4))
    add_sphere_to_bm((loc.x, loc.y, loc.z), r, subdivisions=1, scale=sc)
    placed += 1

print("实际放置小孔:", placed)

# 生成切割体物体
cutter_mesh = bpy.data.meshes.new("AllCutters")
cutter_bm.to_mesh(cutter_mesh)
cutter_bm.free()
cutters_obj = bpy.data.objects.new("AllCutters", cutter_mesh)
bpy.context.collection.objects.link(cutters_obj)


# ------------------------------------------------------------------
# 12. 布尔差集挖孔（FAST solver：多碎片更稳更快）
# ------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
sculpture.select_set(True)
bpy.context.view_layer.objects.active = sculpture
bmod = sculpture.modifiers.new("Bool_Holes", 'BOOLEAN')
bmod.operation = 'DIFFERENCE'
bmod.object = cutters_obj
bmod.solver = 'FAST'
bpy.ops.object.modifier_apply(modifier=bmod.name)

# 删除切割体 —— 最终画面里不会留下任何球体
bpy.data.objects.remove(cutters_obj, do_unlink=True)


# ------------------------------------------------------------------
# 13. 第二次 voxel remesh：清理成干净封闭实体 + 保留孔洞 + 保证厚度
# ------------------------------------------------------------------
rm2 = sculpture.modifiers.new("Remesh_Final", 'REMESH')
rm2.mode = 'VOXEL'
rm2.voxel_size = VOXEL_FINE
rm2.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier=rm2.name)

sculpture = keep_largest_part(sculpture)   # 再次清理任何被打穿掉落的碎片
print("挖孔后面数:", len(sculpture.data.polygons))


# ------------------------------------------------------------------
# 13b. 血压 -> 宽和长：只横向(X/Y)缩放，不改变高度
# ------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
sculpture.select_set(True)
bpy.context.view_layer.objects.active = sculpture
sculpture.scale.x *= WIDTH_FACTOR
sculpture.scale.y *= WIDTH_FACTOR
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


# ------------------------------------------------------------------
# 14. 多层风化 Displace：Voronoi 致密麻点 + 大起伏 + 细颗粒
# ------------------------------------------------------------------
def add_displace(name, tex_type, noise_scale, strength, mid=0.5, depth=2,
                 basis=None, metric=None):
    tex = bpy.data.textures.new(name, type=tex_type)
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = noise_scale
    if hasattr(tex, "noise_depth"):
        tex.noise_depth = depth
    if basis and hasattr(tex, "noise_basis"):
        tex.noise_basis = basis
    if metric and hasattr(tex, "distance_metric"):
        tex.distance_metric = metric
    m = sculpture.modifiers.new(name, 'DISPLACE')
    m.texture = tex
    m.strength = strength
    m.mid_level = mid
    m.texture_coords = 'LOCAL'
    bpy.ops.object.modifier_apply(modifier=m.name)


# Voronoi 细胞 -> 致密多孔/麻点（多孔石灰岩感的关键）
add_displace("Pits", 'VORONOI', noise_scale=0.30, strength=PIT_STRENGTH,
             mid=0.35, metric='DISTANCE')
# 大尺度风化起伏
add_displace("Rough", 'CLOUDS', noise_scale=0.85, strength=ROUGH_STRENGTH,
             mid=0.5, depth=3, basis='BLENDER_ORIGINAL')
# 细颗粒粗糙
add_displace("Grit", 'CLOUDS', noise_scale=0.18, strength=GRIT_STRENGTH,
             mid=0.5, depth=2, basis='VORONOI_CRACKLE')


# ------------------------------------------------------------------
# 14b. 愈合：强 Displace 会把表面推到自相交 -> 产生破洞/尖锐裂片。
#      再做一次 voxel remesh 把自相交重新融成干净封闭实体，
#      破损碎片自动消失，同时保留嶙峋多孔的外形（也更适合3D打印）。
#      —— 喜欢更"破碎"的话把 HEAL_BROKEN 设 False 即可。
# ------------------------------------------------------------------
HEAL_BROKEN = True
if HEAL_BROKEN:
    heal_voxel = VOXEL_FINE if not QUICK_PREVIEW else VOXEL_FINE * 0.9
    rmh = sculpture.modifiers.new("Remesh_Heal", 'REMESH')
    rmh.mode = 'VOXEL'
    rmh.voxel_size = heal_voxel
    rmh.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rmh.name)
    sculpture = keep_largest_part(sculpture)   # 去掉任何被撕掉的独立碎片
    print("愈合后面数:", len(sculpture.data.polygons))


# ------------------------------------------------------------------
# 15. 平滑着色 + 加权法线
# ------------------------------------------------------------------
bpy.ops.object.shade_smooth()
wn = sculpture.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
wn.keep_sharp = True
bpy.ops.object.modifier_apply(modifier=wn.name)


# ------------------------------------------------------------------
# 16. 底部贴地（Z 最小值移到 0）
# ------------------------------------------------------------------
bpy.context.view_layer.update()
wv = [sculpture.matrix_world @ v.co for v in sculpture.data.vertices]
sculpture.location.z -= min(v.z for v in wv)
bpy.context.view_layer.update()
sculpt_height = sculpture.dimensions.z


# ------------------------------------------------------------------
# 17. 材质：白色石膏 / 石灰岩 / 骨质
# ------------------------------------------------------------------
mat = bpy.data.materials.new("PlasterStone")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (400, 0)
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (100, 0)
bsdf.inputs["Base Color"].default_value = (0.90, 0.88, 0.83, 1.0)
bsdf.inputs["Roughness"].default_value = SURFACE_ROUGHNESS
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
elif "Specular" in bsdf.inputs:
    bsdf.inputs["Specular"].default_value = 0.2

tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-600, 0)
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.location = (-380, 0)
noise.inputs["Scale"].default_value = 22.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.75
bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-150, -150)
bump.inputs["Strength"].default_value = 0.22
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
sculpture.data.materials.clear()
sculpture.data.materials.append(mat)


# ------------------------------------------------------------------
# 18. 展览地面（灰色）
# ------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=16, location=(center_x, center_y, 0))
ground = bpy.context.active_object
ground.name = "GalleryFloor"
gm = bpy.data.materials.new("GalleryFloorMat")
gm.use_nodes = True
gm.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.20, 0.20, 0.21, 1.0)
gm.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.85
ground.data.materials.append(gm)


# ------------------------------------------------------------------
# 19. 三点布光（美术馆展示）
# ------------------------------------------------------------------
tz = sculpt_height * 0.5
bpy.ops.object.light_add(type='AREA', location=(center_x + 3.5, center_y - 3.5, tz + 2.5))
k = bpy.context.active_object; k.name = "KeyLight_Softbox"
k.data.energy = 900; k.data.size = 3.0
k.rotation_euler = (math.radians(55), 0, math.radians(45))

bpy.ops.object.light_add(type='AREA', location=(center_x - 3.5, center_y - 2.0, tz + 1.0))
f = bpy.context.active_object; f.name = "FillLight"
f.data.energy = 250; f.data.size = 4.0
f.rotation_euler = (math.radians(70), 0, math.radians(-50))

bpy.ops.object.light_add(type='AREA', location=(center_x + 0.5, center_y + 4.0, tz + 3.0))
ri = bpy.context.active_object; ri.name = "RimLight"
ri.data.energy = 700; ri.data.size = 1.5
ri.rotation_euler = (math.radians(110), 0, math.radians(180))


# ------------------------------------------------------------------
# 20. 相机
# ------------------------------------------------------------------
cam_dist = max(body_radius * 4.5, sculpt_height * 1.5)
bpy.ops.object.camera_add(location=(center_x + cam_dist * 0.7, center_y - cam_dist, sculpt_height * 0.6))
cam = bpy.context.active_object; cam.name = "MainCamera"
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(center_x, center_y, sculpt_height * 0.45))
tgt = bpy.context.active_object; tgt.name = "CameraTarget"
trk = cam.constraints.new(type='TRACK_TO')
trk.target = tgt; trk.track_axis = 'TRACK_NEGATIVE_Z'; trk.up_axis = 'UP_Y'
bpy.context.scene.camera = cam


# ------------------------------------------------------------------
# 21. 世界背景
# ------------------------------------------------------------------
world = bpy.context.scene.world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.62, 0.62, 0.64, 1.0)
    bg.inputs[1].default_value = 0.55


# ------------------------------------------------------------------
# 22. Cycles 渲染设置
# ------------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 128
scene.render.resolution_x = 1400
scene.render.resolution_y = 1800
# GPU 加速（有独显可取消注释）
# prefs = bpy.context.preferences.addons['cycles'].preferences
# prefs.compute_device_type = 'OPTIX'   # 'CUDA'/'OPTIX'/'METAL'/'HIP'
# scene.cycles.device = 'GPU'


# ------------------------------------------------------------------
# 23. 渲染 / 导出 STL / 保存 .blend  —— 全部受顶部开关控制
# ------------------------------------------------------------------
if DO_RENDER:
    scene.render.filepath = RENDER_PATH
    bpy.ops.render.render(write_still=True)
    print("渲染图:", RENDER_PATH)
else:
    print("[跳过渲染] DO_RENDER=False（预览中）")

if DO_EXPORT_STL:
    bpy.ops.object.select_all(action='DESELECT')
    sculpture.select_set(True)
    bpy.context.view_layer.objects.active = sculpture
    try:
        bpy.ops.wm.stl_export(filepath=STL_PATH, export_selected_objects=True)
    except AttributeError:
        bpy.ops.export_mesh.stl(filepath=STL_PATH, use_selection=True)
    print("STL:", STL_PATH)
else:
    print("[跳过STL] DO_EXPORT_STL=False")

if DO_SAVE_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Blend:", BLEND_PATH)
else:
    print("[跳过保存] DO_SAVE_BLEND=False")

print("=== 完成 ===")
print("雕塑面数:", len(sculpture.data.polygons))
print("雕塑尺寸:", tuple(round(d, 2) for d in sculpture.dimensions))
