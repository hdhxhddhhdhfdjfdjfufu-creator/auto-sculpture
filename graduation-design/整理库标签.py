import os, re

root = r'D:\MyBrain\我的知识库'

# 文件夹 → area 标签映射
FOLDER_AREA = {
    '00 MOC': 'area/moc',
    '01 Letteratura': 'area/letteratura',
    '02 Artisti': 'area/artista',
    '03 Opere': 'area/opera',
    '04 Concetti': 'area/concetto',
    '05 Citazioni': 'area/citazione',
}

# 艺术家 → 分类标签映射（从艺术家笔记的 side 字段推断）
ARTIST_CAT = {}

# 先读所有艺术家笔记获取 side → cat 映射
artists_dir = os.path.join(root, '02 Artisti')
if os.path.isdir(artists_dir):
    for f in os.listdir(artists_dir):
        if not f.endswith('.md'):
            continue
        path = os.path.join(artists_dir, f)
        with open(path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # 获取艺术家 name
        name_m = re.search(r'^name:\s*(.+)$', content, re.MULTILINE)
        if not name_m:
            continue
        name = name_m.group(1).strip()
        
        # 获取 side
        side_m = re.search(r'^side:\s*(.+)$', content, re.MULTILINE)
        if not side_m:
            continue
        side = side_m.group(1).strip()
        
        # side → cat
        if side == 'streaks':
            ARTIST_CAT[name] = 'cat-streaks'
        elif side == 'patina':
            ARTIST_CAT[name] = 'cat-patina'
        elif side == 'streaks/patina':
            ARTIST_CAT[name] = 'cat-duale'

print(f'找到 {len(ARTIST_CAT)} 位艺术家分类')
for a, c in sorted(ARTIST_CAT.items()):
    print(f'  {a:30s} → {c}')

# 遍历所有笔记
total = 0
updated_area = 0
updated_cat = 0

for dirpath, dirs, files in os.walk(root):
    if '.obsidian' in dirpath:
        continue
    
    # 判断当前文件夹
    folder_name = os.path.basename(dirpath)
    area_tag = FOLDER_AREA.get(folder_name)
    if not area_tag:
        continue
    
    for f in files:
        if not f.endswith('.md'):
            continue
        
        path = os.path.join(dirpath, f)
        total += 1
        
        with open(path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # 检查是否有 YAML frontmatter
        if not content.startswith('---'):
            continue
        
        # 提取 tags 行
        tags_m = re.search(r'^tags:\s*\[(.+)\]$', content, re.MULTILINE)
        if not tags_m:
            continue
        
        existing_tags = tags_m.group(1)
        new_tags = existing_tags
        
        # 1. 添加 area 标签
        if area_tag not in new_tags:
            new_tags += f', "{area_tag}"'
            updated_area += 1
        
        # 2. 如果是作品笔记，根据 artist 字段添加 cat 标签
        if folder_name == '03 Opere':
            artist_m = re.search(r'^artist:\s*(.+)$', content, re.MULTILINE)
            if artist_m:
                artist_name = artist_m.group(1).strip()
                cat = ARTIST_CAT.get(artist_name)
                if cat and cat not in new_tags:
                    new_tags += f', "{cat}"'
                    updated_cat += 1
        
        if new_tags != existing_tags:
            new_content = content.replace(f'tags: [{existing_tags}]', f'tags: [{new_tags}]')
            with open(path, 'w', encoding='utf-8') as file:
                file.write(new_content)
            print(f'  ✏️ {os.path.relpath(path, root)}')

print(f'\n====== 整理完成 ======')
print(f'总计: {total} 个笔记')
print(f'新增 area 标签: {updated_area} 处')
print(f'新增分类标签: {updated_cat} 处')
