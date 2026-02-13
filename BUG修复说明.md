# Bug 修复说明 - 分批生成功能

**修复日期**: 2026-02-13  
**修复人员**: AI Assistant

---

## 🐛 问题描述

### 原问题
在分批生成小说时（如只生成1-10章），系统会报错：
```
FileNotFoundError: 章卡文件不存在: output/chapter_cards/chapter_11.json
```

### 根本原因
在 `src/chapter_writer.py` 的 `load_all_chapter_cards()` 方法中，程序会尝试加载配置文件中定义的**所有章节**的章卡（如30章），即使用户只生成了部分章卡（如1-10章）。

```python
# 旧代码（有bug）
total_chapters = self.novel_config['total_chapters']  # 30
for i in range(1, total_chapters + 1):  # 尝试加载1-30章
    cards.append(self.load_chapter_card(i))  # 找不到11章就报错
```

---

## ✅ 修复方案

### 1. 修改 `load_all_chapter_cards()` 方法

**位置**: `src/chapter_writer.py` 第80-102行

**修改内容**:
- 添加文件存在性检查
- 只加载实际存在的章卡文件
- 如果章卡不连续，停止加载

```python
# 新代码（已修复）
for i in range(1, total_chapters + 1):
    card_file = os.path.join(cards_dir, f"chapter_{i:02d}.json")
    if os.path.exists(card_file):
        cards.append(self.load_chapter_card(i))
    else:
        # 章卡不存在，停止加载
        break
```

### 2. 增强 `generate_all_chapters()` 方法

**位置**: `src/chapter_writer.py` 第271-320行

**修改内容**:
- 添加章卡数量验证
- 添加范围检查
- 提供清晰的错误提示

```python
# 检查章卡是否存在
if len(all_cards) == 0:
    raise ValueError("未找到任何章卡文件，请先生成章卡")

if start_chapter > len(all_cards):
    raise ValueError(
        f"起始章节({start_chapter})超出已有章卡范围(1-{len(all_cards)})。"
        f"提示：请先生成第{start_chapter}-{end_chapter}章的章卡。"
    )

if end_chapter > len(all_cards):
    print(f"⚠️  警告：结束章节({end_chapter})超出已有章卡({len(all_cards)})...")
```

---

## 📋 修复效果

### 修复前
```bash
# 只生成1-10章的章卡和内容
python3 main.py --config config.yaml --start 1 --end 10

# ❌ 报错：找不到 chapter_11.json
```

### 修复后
```bash
# 只生成1-10章的章卡和内容
python3 main.py --config config.yaml --start 1 --end 10

# ✅ 成功！自动检测只有1-10章的章卡
# ✅ 正常生成1-10章的内容
```

---

## 🎯 使用建议

### 推荐的分批生成流程

```bash
# 第一批：生成1-10章
python3 main.py --config config_shesi_mama.yaml --start 1 --end 10

# 第二批：生成11-20章
python3 main.py --config config_shesi_mama.yaml --start 11 --end 20

# 第三批：生成21-30章
python3 main.py --config config_shesi_mama.yaml --start 21 --end 30
```

### 清理旧文件

如果之前生成过旧内容，建议先清理：

```bash
# 使用清理脚本
./清理旧文件.sh

# 或手动清理
rm output/chapter_cards/all_chapters.json
rm output/chapters/第*.md
rm output/chapters/chapter_summaries.json
```

---

## 📝 相关文件

### 修改的文件
- ✅ `src/chapter_writer.py` - 核心修复
- ✅ `分批生成指南.md` - 更新使用说明

### 新增的文件
- ✅ `清理旧文件.sh` - 清理脚本
- ✅ `BUG修复说明.md` - 本文档

---

## 🔍 技术细节

### 修改前的问题
1. `load_all_chapter_cards()` 强制加载所有章卡
2. 不检查文件是否存在
3. 导致 `FileNotFoundError`

### 修改后的改进
1. ✅ 动态检测实际存在的章卡
2. ✅ 智能处理部分章卡的情况
3. ✅ 提供清晰的错误提示和建议
4. ✅ 支持真正的分批生成

---

## ✨ 现在可以开始生成了！

```bash
# 清理旧文件
./清理旧文件.sh

# 开始生成第一批（1-10章）
python3 main.py --config config_shesi_mama.yaml --start 1 --end 10
```

预计耗时：约20-30分钟（包含章卡生成和内容生成）  
预计费用：约$1.5-$2.0（使用 gpt-4-turbo-preview）

祝生成顺利！🎉
