# Auto-Sculpture / Body Shaped by Data

程序生成雕塑 —— 用 Blender Python 生成一个厚重、竖向、多孔风化的怪石 / 石灰岩 / 抽象身体残骸雕塑，适合白色石膏 / 骨质 / 陶瓷感，并可直接导出 STL 进行 3D 打印。

![preview](preview.png)

## 概念

当代身体不再只由手工或经验塑造，而是被数据、设备、行为习惯和不可见系统持续雕塑。
本作品由 4 项健康数据驱动形态：

| 数据 | 影响 |
|------|------|
| 睡眠时长 | 模型高低 |
| 血压 | 模型宽和长 |
| 尿酸 | 孔洞多少 |
| 血糖 | 分散程度 |

## 用法

1. 打开 `auto_sculpture_blender.py`，修改顶部第 2 节的 4 个数据。
2. **在 Blender 里运行**：Scripting 工作区 → 粘贴脚本 → Run Script。
3. **命令行后台运行**（无需打开界面，自动出图 + STL + .blend）：

   ```powershell
   $env:AS_FINAL='1'; blender --background --python auto_sculpture_blender.py
   ```

## 工作流开关

脚本顶部可切换快速预览 / 最终高质量，也支持环境变量覆盖：

- `QUICK_PREVIEW` — 粗 voxel、少孔、不渲染，几秒看形体
- `DO_RENDER` / `DO_EXPORT_STL` / `DO_SAVE_BLEND` — 是否渲染 / 导出 STL / 存盘
- 环境变量 `AS_FINAL=1` 一键定稿；`AS_QUICK / AS_RENDER / AS_STL / AS_BLEND` 单独覆盖

## 技术管线

metaball 主体（中央脊柱强制连通）→ voxel remesh → 表面采样布尔挖孔（大/中/小，不均匀聚集）→ 多层 Voronoi/Clouds displace 风化 → 愈合 remesh（修复强位移造成的破损、保证 watertight）→ 加权法线 → 石膏材质 + 三点布光 + Cycles 渲染 → 导出 STL。

需要 Blender 4.x。
