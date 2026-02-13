# 🍅 Novel Tomato - 小说自动生成系统

基于 OpenAI API 的智能小说自动生成系统，通过配置文件驱动，支持风格一致性保证。

## ✨ 特性

- 📝 **配置驱动**: 通过 YAML 配置文件定义主角、剧情、风格等要素
- 🎯 **两步生成**: 先生成章卡规划，再逐章生成内容
- 🎨 **风格一致性**: 多重机制确保全书风格统一
- 🔄 **上下文记忆**: 自动保留前文摘要，保持情节连贯
- 📊 **进度可视化**: 实时显示生成进度
- 🛠️ **灵活控制**: 支持生成全部或指定章节

## 📦 安装

### 1. 克隆或下载项目

```bash
cd novel_tomato
```

### 2. 安装依赖

```bash
pip3 install -r requirements.txt
```

或者：
```bash
python3 -m pip install -r requirements.txt
```

### 3. 配置 OpenAI API

设置环境变量：

```bash
export OPENAI_API_KEY="your-api-key-here"
```

或者在 Windows PowerShell 中：

```powershell
$env:OPENAI_API_KEY="your-api-key-here"
```

或者直接在 `config.yaml` 中填写 API Key（不推荐）。

## 📖 使用方法

### 快速开始

1. **编辑配置文件** `config.yaml`，填写你的小说设定：

```yaml
novel:
  protagonist:
    name: "李明"
    personality: "内向但坚韧，富有正义感"
    background: "普通高中生"
    age: 17
  
  plot_arc: |
    主角获得特殊能力后的成长故事...
  
  narrative_style:
    perspective: "第一人称"
    tone: "现代都市，轻度悬疑"
    pacing: "节奏适中，重视心理描写"
    language_style: "平实流畅，贴近青少年语言"
  
  total_chapters: 20
  words_per_chapter: 6000
```

2. **运行生成脚本**：

```bash
python3 main.py --config config.yaml
```

3. **查看生成结果**：
   - 章卡：`output/chapter_cards/`
   - 章节内容：`output/chapters/`

### 命令行选项

#### 完整流程（生成章卡 + 内容）

```bash
python3 main.py --config config.yaml
```

#### 仅生成章卡

```bash
python3 main.py --config config.yaml --cards-only
```

#### 仅生成内容（需要章卡已存在）

```bash
python3 main.py --config config.yaml --write-only
```

#### 生成指定章节

```bash
# 生成第 1, 2, 5 章
python3 main.py --config config.yaml --chapters 1,2,5
```

#### 生成章节范围

```bash
# 生成第 1-10 章
python3 main.py --config config.yaml --start 1 --end 10
```

## 📁 项目结构

```
novel_tomato/
├── config.yaml              # 小说配置文件
├── requirements.txt         # Python 依赖
├── main.py                  # 主入口脚本
├── README.md               # 本文档
├── src/
│   ├── __init__.py
│   ├── chapter_planner.py   # 章卡生成器
│   ├── chapter_writer.py    # 章节内容生成器
│   ├── style_keeper.py      # 风格一致性管理器
│   └── utils.py             # 工具函数
├── prompts/
│   ├── chapter_plan.txt     # 章卡生成提示词模板
│   └── chapter_write.txt    # 内容生成提示词模板
└── output/
    ├── chapter_cards/       # 存储章卡 JSON
    └── chapters/            # 存储生成的章节 MD
```

## ⚙️ 配置说明

本系统支持**单主角**和**多主角**两种配置模式，向后兼容。

### 单主角配置（传统模式）

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `protagonist.name` | 主角姓名 | "李明" |
| `protagonist.personality` | 主角性格 | "内向但坚韧" |
| `protagonist.background` | 主角背景 | "普通高中生" |
| `plot_arc` | 核心剧情线 | 整体故事大纲 |
| `narrative_style.perspective` | 叙事视角 | "第一人称" / "第三人称" |
| `narrative_style.tone` | 文学基调 | "现代都市，轻度悬疑" |
| `narrative_style.pacing` | 节奏控制 | "节奏适中，重视心理描写" |
| `narrative_style.language_style` | 语言风格 | "平实流畅" |
| `style_examples` | 风格示例文本（可选） | 1-2段示例文字 |
| `total_chapters` | 总章节数 | 20 |
| `words_per_chapter` | 每章字数 | 6000 |

### 多主角配置（新增功能）

适用于需要多个主角和配角的复杂故事。参考 `config_multi_character.yaml` 示例。

#### 角色定义 (characters)

**主角列表** (`characters.protagonists`)：
- `id`: 唯一标识符（如 "li_ming"）
- `name`: 角色姓名
- `role`: 角色定位（如 "主角"）
- `personality`: 性格描述
- `background`: 背景故事
- `age`: 年龄
- `importance`: 重要程度（"primary" 表示核心主角）

**配角列表** (`characters.supporting_characters`)：
- 同主角字段
- `importance`: "major" 或 "minor"

#### 关系定义 (relationships)

定义角色之间的关系：
- `character1`: 第一个角色的ID
- `character2`: 第二个角色的ID
- `relationship_type`: 关系类型（如 "挚友"、"敌人"、"师生"）
- `description`: 关系描述
- `intimacy`: 亲密度（1-10）

#### 使用示例

```yaml
novel:
  characters:
    protagonists:
      - id: "hero_a"
        name: "张三"
        personality: "勇敢果断"
        age: 20
        importance: "primary"
      - id: "hero_b"
        name: "李四"
        personality: "谨慎智慧"
        age: 21
        importance: "primary"
    
    supporting_characters:
      - id: "mentor"
        name: "王老师"
        role: "导师"
        personality: "睿智"
        importance: "major"
  
  relationships:
    - character1: "hero_a"
      character2: "hero_b"
      relationship_type: "挚友"
      description: "生死之交"
      intimacy: 9
```

**优势**：
- 明确定义角色关系，AI 能更好地保持角色互动的一致性
- 支持复杂的角色关系网络
- 自动在章卡中包含角色互动信息
- 生成内容时考虑角色关系

### OpenAI 配置 (openai)

| 配置项 | 说明 | 推荐值 |
|--------|------|--------|
| `api_key` | API 密钥 | 使用环境变量 `${OPENAI_API_KEY}` 或创建 .env 文件 |
| `model` | 模型名称 | `gpt-3.5-turbo-16k`（推荐）或 `gpt-4` |
| `temperature` | 创造性参数 | 0.7 |
| `max_retries` | 重试次数 | 3 |

#### 模型选择与 Token 限制

**重要**：不同模型有不同的输出 token 限制，这直接影响每章能生成多少字：

| 模型 | 最大输出 Tokens | 推荐每章字数 | 成本（输入/输出） | 适用场景 |
|------|---------------|------------|--------------|---------|
| `gpt-3.5-turbo` | 4096 | 1500-2000字 | $0.0005/$0.0015 | 测试/低成本 |
| `gpt-3.5-turbo-16k` | 16384 | 1500-3000字 | $0.001/$0.002 | **推荐**：性价比最高 |
| `gpt-4-turbo-preview` | 4096 | 1500-2000字 | $0.01/$0.03 | 高质量但限制多 |
| `gpt-4` | 8192 | 1500-4000字 | $0.03/$0.06 | 最高质量 |

**配置示例**：

```yaml
# 推荐配置（性价比最高）
openai:
  model: "gpt-3.5-turbo-16k"
novel:
  words_per_chapter: 2500

# 高质量配置
openai:
  model: "gpt-4"
novel:
  words_per_chapter: 3000
```

**注意**：系统已自动限制 max_tokens 不超过 4000，避免 API 错误。

### 高级配置 (advanced)

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `enable_context_memory` | 启用上下文记忆 | true |
| `context_summary_length` | 摘要长度 | 500 |
| `style_consistency_check` | 风格一致性检查 | true |
| `auto_save_progress` | 自动保存进度 | true |

## 🎯 风格一致性保证

本系统采用多重机制确保生成内容的风格一致：

### 1. 全局风格锁定
- 将叙事风格、人称、语言特点固化为系统提示词
- 所有 API 调用共享相同的风格描述

### 2. 风格示例库
- 可在配置中提供 1-2 段风格示例文本
- 作为 few-shot 示例引导生成

### 3. 章间记忆机制
- 自动保存每章的摘要
- 生成新章节时传入前一章摘要，保持连贯

### 4. 后处理验证
- 检查人称是否统一
- 验证主角称呼一致性
- 检查字数是否符合要求

## 📊 章卡结构

每个章卡（Chapter Card）包含以下信息：

```json
{
  "chapter_number": 1,
  "title": "章节标题",
  "plot_summary": "本章剧情概要",
  "scene_description": "场景描述",
  "character_state": "主角状态变化",
  "emotional_tone": "情绪基调",
  "key_events": ["事件1", "事件2", "事件3"],
  "style_notes": "风格注意事项",
  "participating_characters": ["角色id1", "角色id2"]  // 多角色配置时包含
}
```

**多角色模式下的章卡**：
- `character_state` 会描述多个角色的状态变化
- `participating_characters` 列出本章出场的角色ID
- 内容生成时会自动根据角色关系生成互动提示

## 💡 使用技巧

### 1. 使用多主角配置

如果你的故事涉及多个主角或重要配角，使用 `config_multi_character.yaml` 作为模板：

```bash
# 复制多角色配置模板
cp config_multi_character.yaml my_novel.yaml

# 编辑配置
# 修改角色信息、关系和剧情

# 使用新配置生成
python3 main.py --config my_novel.yaml
```

**多角色配置最佳实践**：
- **角色ID命名**：使用简洁的英文或拼音（如 "li_ming", "hero_a"）
- **关系定义**：为主要互动的角色定义关系，帮助AI理解角色动态
- **剧情平衡**：在 `plot_arc` 中明确说明各主角的重要性和戏份分配
- **视角选择**：多主角建议使用"第三人称"或"全知视角"
- **参与角色**：章卡生成时会自动包含 `participating_characters` 字段，标明每章出场角色

### 2. 提供详细的风格示例

在 `config.yaml` 中添加 `style_examples`，提供 1-2 段你期望的写作风格示例：

```yaml
style_examples: |
  "我站在教室门口，犹豫着要不要进去。周围同学的情绪像潮水一样涌来..."
```

### 2. 调整创造性参数

- `temperature` 较低（0.5-0.7）：风格更稳定，适合保持一致性
- `temperature` 较高（0.8-0.9）：更有创意，但可能风格波动

### 3. 分批生成

对于较长的小说，建议分批生成：

```bash
# 先生成前 10 章
python3 main.py --config config.yaml --start 1 --end 10

# 再生成后 10 章
python3 main.py --config config.yaml --write-only --start 11 --end 20
```

### 4. 重新生成特定章节

如果对某些章节不满意，可以单独重新生成：

```bash
python3 main.py --config config.yaml --chapters 3,7,15
```

## 💰 成本估算

### 实际成本计算（更新）

基于不同配置的真实成本：

#### 测试配置（5章 × 2000字）

| 模型 | 章卡成本 | 内容成本 | 总成本 | 生成时间 |
|------|---------|---------|--------|---------|
| gpt-3.5-turbo-16k | ~$0.02 | ~$0.10-0.15 | **$0.12-0.17** | 5-8 分钟 |
| gpt-4-turbo-preview | ~$0.10 | ~$0.70-0.90 | **$0.80-1.00** | 8-12 分钟 |
| gpt-4 | ~$0.15 | ~$1.00-1.30 | **$1.15-1.45** | 10-15 分钟 |

#### 中篇小说（20章 × 2500字）

| 模型 | 章卡成本 | 内容成本 | 总成本 | 生成时间 |
|------|---------|---------|--------|---------|
| gpt-3.5-turbo-16k | ~$0.05 | ~$0.50-0.80 | **$0.55-0.85** | 20-30 分钟 |
| gpt-4 | ~$0.30 | ~$4.00-5.50 | **$4.30-5.80** | 40-60 分钟 |

#### 长篇小说（50章 × 3000字）

| 模型 | 章卡成本 | 内容成本 | 总成本 | 生成时间 |
|------|---------|---------|--------|---------|
| gpt-3.5-turbo-16k | ~$0.10 | ~$1.50-2.50 | **$1.60-2.60** | 50-80 分钟 |
| gpt-4 | ~$0.60 | ~$12.00-15.00 | **$12.60-15.60** | 2-3 小时 |

### 推荐策略

1. **测试阶段**：使用 `gpt-3.5-turbo-16k` + 2000字/章
   - 成本低，可以多次尝试调整风格
   
2. **正式创作**：
   - 章卡生成：`gpt-4`（确保剧情规划质量）
   - 内容生成：`gpt-3.5-turbo-16k`（性价比高）
   - 重要章节：可以单独用 `gpt-4` 重新生成

3. **高质量需求**：全程使用 `gpt-4`
   - 但注意 token 限制，每章建议 2500-3000 字

## 🔧 故障排除

### 问题 1：`max_tokens is too large` 错误

**现象**：
```
Error code: 400 - max_tokens is too large: 7800. 
This model supports at most 4096 completion tokens
```

**原因**：字数设置超过模型的 token 限制

**解决方案**：

```yaml
# 方案A：改用 gpt-3.5-turbo-16k（推荐）
openai:
  model: "gpt-3.5-turbo-16k"  # 支持最多 16384 tokens
novel:
  words_per_chapter: 3000      # 可以保持 3000 字

# 方案B：降低字数
openai:
  model: "gpt-4-turbo-preview"  # 只支持 4096 tokens
novel:
  words_per_chapter: 2000       # 必须降到 2000 字
```

### 问题 2：`ModuleNotFoundError: No module named 'yaml'`

**原因**：未安装依赖包

**解决方案**：
```bash
pip3 install -r requirements.txt
```

### 问题 3：`KeyError: 'protagonist'`

**原因**：使用多角色配置但代码未更新（已修复）

**解决方案**：
使用最新版本的代码，或确保 `main.py` 已更新为支持多角色配置。

### 问题 4：API Key 未找到

**现象**：`缺少OpenAI API密钥`

**解决方案**：

```bash
# 方式1：创建 .env 文件（推荐）
echo 'OPENAI_API_KEY=sk-your-key' > .env

# 方式2：设置环境变量
export OPENAI_API_KEY="sk-your-key"

# 方式3：直接在配置文件中修改
# 将 api_key: "${OPENAI_API_KEY}" 改为实际 key
```

**注意**：系统会自动从 `.env` 文件加载环境变量。

### 问题 5：生成的章节字数不足

**解决方案**：
1. 增加 `words_per_chapter` 值（注意 token 限制）
2. 降低 `temperature` 参数（0.5-0.6）
3. 使用更强大的模型（如 gpt-4）
4. 在提示词模板中强调字数要求

### 问题 6：风格不一致

**解决方案**：
1. 提供更详细的 `style_examples`（至少 2 段示例）
2. 在 `narrative_style` 中更明确地描述风格细节
3. 确保 `enable_context_memory` 为 true
4. 使用 GPT-4 而非 GPT-3.5（更好的风格一致性）

### 问题 7：生成中断

**解决方案**：
使用 `--write-only` 和 `--start` 选项从中断处继续：

```bash
# 如果在第 8 章中断
python3 main.py --config config.yaml --write-only --start 8
```

### 问题 8：章卡生成失败（JSON 解析错误）

**解决方案**：
1. 检查网络是否稳定
2. 重试生成章卡：`python3 main.py --config config.yaml --cards-only`
3. 如果多次失败，尝试降低 `total_chapters`（如从 20 降到 10）

## 📝 更新日志

### v1.0.0 (2024-02)
- 初始版本发布
- 支持章卡生成和内容生成
- 实现风格一致性管理
- 支持上下文记忆机制

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题或建议，欢迎通过 Issue 联系。

---

**祝您创作愉快！🍅**
