# 🍅 Novel Tomato 速查表

## 一键命令

```bash
# 1. 安装依赖
pip3 install -r requirements.txt

# 2. 设置 API Key
echo 'OPENAI_API_KEY=sk-...' > .env

# 3. 生成小说
python3 main.py --config config_multi_character.yaml
```

## 常用命令

```bash
# 完整流程
python3 main.py --config config.yaml

# 仅生成章卡
python3 main.py --config config.yaml --cards-only

# 仅生成内容
python3 main.py --config config.yaml --write-only

# 生成第1章
python3 main.py --config config.yaml --chapters 1

# 生成第1-5章
python3 main.py --config config.yaml --start 1 --end 5

# 重新生成第3,5,7章
python3 main.py --config config.yaml --chapters 3,5,7
```

## 推荐配置

### 测试配置（便宜快速）

```yaml
openai:
  model: "gpt-3.5-turbo-16k"
novel:
  total_chapters: 5
  words_per_chapter: 2000
```
**成本**: ~$0.15 | **时间**: 5分钟

### 日常创作（性价比高）

```yaml
openai:
  model: "gpt-3.5-turbo-16k"
novel:
  total_chapters: 20
  words_per_chapter: 2500
```
**成本**: ~$0.80 | **时间**: 25分钟

### 高质量（出版级别）

```yaml
openai:
  model: "gpt-4"
novel:
  total_chapters: 20
  words_per_chapter: 3000
```
**成本**: ~$5.00 | **时间**: 50分钟

## 模型 Token 限制

| 模型 | 最大字数 | 推荐字数 |
|------|---------|---------|
| gpt-3.5-turbo | 2000 | 1500 |
| gpt-3.5-turbo-16k | 8000 | 2500 |
| gpt-4-turbo-preview | 2000 | 1500 |
| gpt-4 | 4000 | 3000 |

## 配置模板切换

```bash
# 单主角
python3 main.py --config config.yaml

# 多主角
python3 main.py --config config_multi_character.yaml

# 自定义
cp config_multi_character.yaml my_story.yaml
python3 main.py --config my_story.yaml
```

## 文件位置

```
📂 配置文件
  config.yaml                  单主角
  config_multi_character.yaml  多角色
  .env                        API Key

📂 输出文件
  output/chapter_cards/       章卡 JSON
  output/chapters/            章节 Markdown

📂 文档
  QUICKSTART.md              5分钟上手
  README.md                  完整文档
  MULTI_CHARACTER_GUIDE.md   多角色指南
  MODEL_GUIDE.md             模型选择
  PROJECT_SUMMARY.md         项目总结
  CHEATSHEET.md             本速查表
```

## 常见错误快速修复

### `No module named 'yaml'`
```bash
pip3 install -r requirements.txt
```

### `max_tokens is too large`
```yaml
# 改用 16k 模型
model: "gpt-3.5-turbo-16k"
```

### `缺少OpenAI API密钥`
```bash
echo 'OPENAI_API_KEY=sk-...' > .env
```

### `KeyError: 'protagonist'`
代码已修复，确保使用最新版本

## 多角色配置要点

```yaml
novel:
  characters:
    protagonists:      # 主角列表
      - id: "hero_a"   # 必须有唯一ID
        name: "张三"
        personality: "..."
    
    supporting_characters:  # 配角列表
      - id: "support_1"
        name: "李四"
  
  relationships:       # 关系定义
    - character1: "hero_a"
      character2: "support_1"
      relationship_type: "挚友"
      intimacy: 9
```

## 成本速查

| 配置 | 5章 | 20章 | 50章 |
|------|-----|------|------|
| GPT-3.5 × 2000字 | $0.12 | $0.50 | $1.25 |
| GPT-3.5 × 2500字 | $0.15 | $0.80 | $2.00 |
| GPT-4 × 2500字 | $1.00 | $5.00 | $12.50 |
| GPT-4 × 3000字 | $1.20 | $6.00 | $15.00 |

## 技巧

- 🔥 **首次使用**：5章 + gpt-3.5-16k = $0.15
- 💰 **成本控制**：用 gpt-3.5-16k，20章仅 $0.80
- 📚 **高质量**：重要章节单独用 gpt-4 重生成
- 🎯 **调试风格**：先生成 3 章测试，满意后再全部生成

---

**快速帮助**: `python3 main.py --help`
