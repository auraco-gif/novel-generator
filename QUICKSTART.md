# 🚀 快速开始指南

## 5 分钟上手

### 步骤 1: 安装依赖

```bash
pip3 install -r requirements.txt
```

或者：
```bash
python3 -m pip install -r requirements.txt
```

### 步骤 2: 配置 API Key

**方式一：创建 .env 文件（推荐，最简单）**

```bash
# 创建 .env 文件并填入您的 API Key
echo 'OPENAI_API_KEY=sk-your-api-key-here' > .env
```

系统会自动从 `.env` 文件读取 API Key。

**方式二：使用环境变量**

```bash
export OPENAI_API_KEY="sk-..."
```

**方式三：直接修改配置文件**

在配置文件中找到 `openai.api_key`，将 `${OPENAI_API_KEY}` 替换为实际 API Key。

### 步骤 3: 选择配置模板

**单主角故事**（简单）：
```bash
# 使用 config.yaml（已包含示例配置）
```

**多主角故事**（复杂，推荐）：
```bash
# 复制多角色模板
cp config_multi_character.yaml my_story.yaml
```

### 步骤 4: 编辑配置文件

**重要配置项**：

```yaml
novel:
  total_chapters: 5          # 建议先设为 3-5 章测试
  words_per_chapter: 2000    # 建议 1500-2000 字（见下方说明）

openai:
  model: "gpt-3.5-turbo-16k"  # 推荐使用（便宜且支持长文本）
  # 或 "gpt-4" 如果需要更高质量
```

**⚠️ 重要：模型与字数限制**

| 模型 | 推荐每章字数 | 成本（5章） | 质量 |
|------|------------|-----------|------|
| `gpt-3.5-turbo-16k` | 1500-3000字 | $0.15-0.25 | 良好 ⭐⭐⭐⭐ |
| `gpt-4-turbo-preview` | 1500-2000字 | $0.80-1.20 | 优秀 ⭐⭐⭐⭐⭐ |
| `gpt-4` | 1500-4000字 | $1.50-2.50 | 最佳 ⭐⭐⭐⭐⭐ |

**推荐**：测试时使用 `gpt-3.5-turbo-16k` + 2000字

### 步骤 5: 运行生成

**完整流程（一键生成）**：
```bash
python3 main.py --config config_multi_character.yaml
```

**推荐：分步生成**：
```bash
# 1. 先生成章卡预览
python3 main.py --config config_multi_character.yaml --cards-only

# 2. 查看章卡是否满意
cat output/chapter_cards/all_chapters.json

# 3. 生成第1章测试效果
python3 main.py --config config_multi_character.yaml --chapters 1

# 4. 满意后生成全部
python3 main.py --config config_multi_character.yaml --write-only
```

### 步骤 6: 查看结果

- 章卡：`output/chapter_cards/`
- 章节：`output/chapters/`

```bash
# 查看所有章节
ls output/chapters/

# 阅读第一章
cat "output/chapters/第01章"*.md
```

## 🎯 常用命令

### 先生成章卡看看效果

```bash
python main.py --config config.yaml --cards-only
```

生成后查看 `output/chapter_cards/all_chapters.json`，确认剧情规划是否满意。

### 对章卡满意后，生成全部内容

```bash
python main.py --config config.yaml --write-only
```

### 只生成第一章试试效果

```bash
python main.py --config config.yaml --chapters 1
```

### 重新生成某几章

```bash
python main.py --config config.yaml --chapters 3,5,7
```

## ⚠️ 注意事项与常见问题

### 1. 确保 API Key 有效
运行前请确认 OpenAI API Key 已正确配置且有余额。

### 2. 模型 Token 限制问题

**问题**：遇到 `max_tokens is too large` 错误

**原因**：不同模型有不同的 token 限制
- `gpt-4-turbo-preview`: 最多 4096 输出 tokens（约 2000 字）
- `gpt-3.5-turbo-16k`: 最多 16384 输出 tokens（约 8000 字）
- `gpt-4`: 最多 8192 输出 tokens（约 4000 字）

**解决方案**：

```yaml
# 方案1：使用 gpt-3.5-turbo-16k（推荐，便宜且支持长文本）
openai:
  model: "gpt-3.5-turbo-16k"

novel:
  words_per_chapter: 3000  # 可以设置到 3000 字

# 方案2：降低字数配合当前模型
openai:
  model: "gpt-4-turbo-preview"

novel:
  words_per_chapter: 2000  # 必须降到 2000 字以内
```

### 3. 依赖安装问题

**问题**：`ModuleNotFoundError: No module named 'yaml'`

**解决**：
```bash
pip3 install -r requirements.txt
```

如果遇到权限问题：
```bash
pip3 install --user -r requirements.txt
```

### 4. 成本控制

| 配置 | 成本（5章） | 成本（20章） | 生成时间 |
|------|-----------|------------|---------|
| GPT-3.5-turbo-16k × 2000字 | $0.10-0.15 | $0.40-0.60 | 5-10分钟 |
| GPT-3.5-turbo-16k × 3000字 | $0.15-0.25 | $0.60-1.00 | 8-15分钟 |
| GPT-4 × 2000字 | $0.80-1.20 | $3.20-4.80 | 10-20分钟 |
| GPT-4 × 3000字 | $1.20-1.80 | $4.80-7.20 | 15-30分钟 |

## 💡 提示

- **先小规模测试**：建议先设置 `total_chapters: 3`，测试效果后再生成完整小说
- **调整风格**：如果不满意生成效果，修改 `narrative_style` 和 `style_examples`
- **分批生成**：长篇小说建议分批生成，每次 5-10 章

## 🆘 遇到问题？

查看完整文档：[README.md](README.md)

常见问题：
- API 调用失败 → 检查 API Key 和网络
- 风格不一致 → 提供更详细的 style_examples
- 字数不足 → 增加 words_per_chapter 或调整 temperature

## 📝 示例配置

### 青春校园小说

```yaml
narrative_style:
  perspective: "第一人称"
  tone: "轻松活泼，青春阳光"
  pacing: "节奏明快，重视对话和日常"
  language_style: "口语化，贴近当代年轻人"
```

### 悬疑推理小说

```yaml
narrative_style:
  perspective: "第三人称"
  tone: "紧张悬疑，逻辑严密"
  pacing: "节奏紧凑，注重细节和线索"
  language_style: "简洁明快，环境描写细腻"
```

### 奇幻冒险小说

```yaml
narrative_style:
  perspective: "第三人称"
  tone: "宏大史诗，充满想象"
  pacing: "有张有弛，战斗与情感交织"
  language_style: "华丽生动，场景描写细致"
```

---

## ✅ 成功案例

您刚才的生成过程：

1. ✅ 安装依赖：`pip3 install -r requirements.txt`
2. ✅ 配置 API Key：创建 `.env` 文件
3. ✅ 使用多角色配置：`config_multi_character.yaml`
4. ✅ 生成章卡：`--cards-only`
5. ✅ 生成内容：`--write-only`（改用 gpt-3.5-turbo-16k 后成功）
6. ✅ 输出结果：5章小说已生成到 `output/chapters/`

**生成的小说**：
- 第01章-觉醒的晨光.md
- 第02章-能力的试炼.md
- 第03章-错综复杂的线索.md
- 第04章-内心的挣扎.md
- 第05章-力量的觉醒.md

## 🎯 最佳实践总结

基于实际使用经验：

1. **首次测试推荐配置**：
   ```yaml
   openai:
     model: "gpt-3.5-turbo-16k"
   novel:
     total_chapters: 5
     words_per_chapter: 2000
   ```

2. **分步生成**：
   - 先生成章卡 `--cards-only`
   - 检查章卡质量
   - 再生成内容 `--write-only`

3. **遇到 token 限制**：
   - 优先改用 `gpt-3.5-turbo-16k`
   - 或降低 `words_per_chapter`

4. **成本控制**：
   - 5章测试：$0.15-0.25（gpt-3.5）
   - 20章完整：$0.60-1.00（gpt-3.5）

---

开始你的创作之旅吧！🍅
