# 多角色功能使用指南

## 概述

Novel Tomato 现已支持多主角和配角的复杂故事创作，同时完全向后兼容旧版单主角配置。

## 功能特性

### ✅ 已实现功能

1. **多主角支持**：支持2-3个或更多主角
2. **配角管理**：支持3-5个或更多重要配角
3. **角色关系网**：显式定义角色之间的关系（挚友、敌人、师生等）
4. **关系驱动叙事**：生成内容时自动考虑角色关系
5. **向后兼容**：旧版单主角配置无需修改即可使用
6. **智能章卡**：自动包含每章参与角色和互动提示

### 🎯 核心改进

- **StyleKeeper（风格管理器）**
  - 自动转换旧配置为新格式
  - 构建包含多角色的系统提示词
  - 管理角色关系和互动规则

- **ChapterPlanner（章卡生成器）**
  - 生成包含参与角色列表的章卡
  - 格式化角色信息和关系到提示词

- **ChapterWriter（内容生成器）**
  - 根据角色关系生成互动提示
  - 确保角色性格和关系一致性

## 快速开始

### 使用多角色配置

1. **复制模板**：
```bash
cp config_multi_character.yaml my_story.yaml
```

2. **编辑配置**：
修改 `my_story.yaml` 中的角色和关系定义

3. **生成小说**：
```bash
python main.py --config my_story.yaml
```

### 配置结构

#### 定义角色

```yaml
novel:
  characters:
    protagonists:  # 主角列表
      - id: "hero_a"           # 唯一ID（必需）
        name: "张三"            # 姓名
        role: "主角"            # 角色定位
        personality: "勇敢果断"  # 性格
        background: "背景故事"   # 背景
        age: 20                 # 年龄
        importance: "primary"   # 重要性
      
      - id: "hero_b"
        name: "李四"
        personality: "谨慎智慧"
        age: 21
        importance: "primary"
    
    supporting_characters:  # 配角列表
      - id: "mentor"
        name: "王老师"
        role: "导师"
        personality: "睿智慈祥"
        importance: "major"     # major/minor
```

#### 定义关系

```yaml
  relationships:
    - character1: "hero_a"              # 第一个角色ID
      character2: "hero_b"              # 第二个角色ID
      relationship_type: "挚友"         # 关系类型
      description: "生死之交"           # 详细描述
      intimacy: 9                       # 亲密度(1-10)
    
    - character1: "hero_a"
      character2: "mentor"
      relationship_type: "师生"
      description: "导师与学生"
      intimacy: 7
```

## 配置最佳实践

### 1. 角色ID命名规范

- ✅ 使用简洁的英文或拼音：`li_ming`, `zhang_wei`, `hero_a`
- ✅ 使用下划线分隔：`teacher_chen`, `enemy_boss`
- ❌ 避免空格和特殊字符：`Li Ming`, `角色@1`
- ❌ 避免中文ID：`李明`, `主角1`

### 2. 关系定义技巧

- **全面性**：为主要互动的角色定义关系
- **明确性**：在description中详细说明关系细节
- **合理性**：intimacy（亲密度）要符合实际关系
- **对称性**：关系是双向的，无需重复定义

### 3. 剧情平衡

在 `plot_arc` 中明确说明：
- 各主角的重要性和戏份分配
- 主要冲突和角色成长线
- 角色之间的互动和关系发展

示例：
```yaml
plot_arc: |
  张三（勇敢型主角）和李四（智慧型主角）是搭档。
  张三负责行动和战斗，李四负责策略和分析。
  两人在任务中逐渐理解彼此，学会互补合作。
  王老师作为导师，在关键时刻给予指引。
```

### 4. 视角选择

- **单主角**：第一人称或第三人称均可
- **多主角（2-3个）**：建议第三人称或全知视角
- **群像（5+角色）**：建议全知视角

## 章卡结构变化

### 新增字段

多角色模式下，章卡会自动包含：

```json
{
  "chapter_number": 1,
  "title": "相遇",
  "plot_summary": "...",
  "character_state": "张三：勇敢→犹豫；李四：谨慎→果断",
  "participating_characters": ["hero_a", "hero_b", "mentor"],
  ...
}
```

- `participating_characters`: 本章出场的角色ID列表
- `character_state`: 描述多个角色的状态变化

### 生成时的智能提示

系统会自动生成角色互动提示，例如：
```
参与角色：张三（勇敢果断）、李四（谨慎智慧）、王老师（睿智慈祥）
角色互动：张三与李四的互动要体现挚友关系；张三与王老师的互动要体现师生关系
```

## 测试结果

✅ **向后兼容性测试**：通过
- 旧版单主角配置自动转换为新格式
- 无需修改旧配置文件即可使用

✅ **多角色功能测试**：通过
- 成功加载多个主角和配角
- 关系定义正确解析
- 提示词正确生成

✅ **核心功能测试**：通过
- `get_character_by_id()` 正常工作
- `get_relationships_for_character()` 正常工作
- 风格提示词包含所有角色信息

## 示例对比

### 旧版配置（单主角）

```yaml
novel:
  protagonist:
    name: "李明"
    personality: "内向但坚韧"
```

**仍然完全支持，无需修改！**

### 新版配置（多角色）

```yaml
novel:
  characters:
    protagonists:
      - id: "li_ming"
        name: "李明"
        personality: "内向但坚韧"
      - id: "zhang_wei"
        name: "张伟"
        personality: "外向开朗"
  
  relationships:
    - character1: "li_ming"
      character2: "zhang_wei"
      relationship_type: "挚友"
      description: "从小一起长大"
      intimacy: 9
```

## 文件清单

- ✅ `config.yaml` - 原始单主角配置（仍可用）
- ✅ `config_single_character.yaml` - 备份的单主角配置
- ✅ `config_multi_character.yaml` - 多角色配置示例
- ✅ `src/style_keeper.py` - 支持多角色和向后兼容
- ✅ `src/chapter_planner.py` - 支持多角色章卡生成
- ✅ `src/chapter_writer.py` - 支持角色互动处理
- ✅ `src/utils.py` - 支持新旧配置验证
- ✅ `prompts/chapter_plan.txt` - 更新支持多角色
- ✅ `prompts/chapter_write.txt` - 更新支持多角色
- ✅ `README.md` - 添加多角色使用说明
- ✅ `test_multi_character.py` - 多角色功能测试脚本

## 常见问题

### Q: 旧配置还能用吗？
**A**: 完全可以！系统会自动转换旧配置，无需任何修改。

### Q: 可以有多少个角色？
**A**: 理论上无限制，但建议：
- 主角：2-5个
- 重要配角：3-10个
- 次要配角：根据需要

### Q: 关系太多怎么办？
**A**: 只需定义主要互动关系，不必穷尽所有可能的关系对。

### Q: 如何切换回单主角？
**A**: 使用 `config_single_character.yaml` 或任何旧版配置文件。

### Q: 可以中途添加角色吗？
**A**: 可以，但建议在开始生成前定义好所有主要角色。

## 技术细节

### 兼容性实现

```python
# 自动检测配置类型
if 'protagonist' in config['novel']:
    # 旧版配置 - 自动转换
    characters = _convert_old_protagonist()
else:
    # 新版配置 - 直接使用
    characters = config['novel']['characters']
```

### 角色查询

```python
# 通过ID获取角色
char = style_keeper.get_character_by_id('li_ming')

# 获取角色的所有关系
relationships = style_keeper.get_relationships_for_character('li_ming')

# 获取所有角色
all_characters = style_keeper.get_all_characters()
```

## 贡献与反馈

如发现问题或有改进建议，欢迎反馈！

---

**多角色功能已完全实现并测试通过！** 🎉
