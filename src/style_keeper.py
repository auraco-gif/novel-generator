"""
风格一致性管理器
负责构建统一的风格提示词，确保生成内容的风格一致性
"""

import json
import os
import random
from typing import Dict, List, Optional, Any, Union


class StyleKeeper:
    """风格守护者 - 确保小说生成过程中的风格一致性"""
    
    def __init__(self, config: Dict):
        """
        初始化风格管理器
        
        Args:
            config: 从config.yaml加载的配置字典
        """
        self.config = config
        self.novel_config = config['novel']
        
        # 兼容性处理：支持旧版单主角和新版多角色
        if 'protagonist' in self.novel_config:
            # 旧版配置：单主角
            self.characters = self._convert_old_protagonist()
            self.relationships = []
        else:
            # 新版配置：多角色
            self.characters = self.novel_config.get('characters', {})
            self.relationships = self.novel_config.get('relationships', [])
        
        self.narrative_style = self.novel_config['narrative_style']
        self.plot_arc = self.novel_config['plot_arc']
        self.style_examples = self.novel_config.get('style_examples', '')
        
        # 去AI味相关配置
        self.author_voice = self.narrative_style.get('author_voice', '').strip()
        self.forbidden_phrases: List[str] = self.narrative_style.get('forbidden_phrases', [])
        self.writing_techniques_pool: List[str] = self.narrative_style.get('writing_techniques_pool', [])
        
        # 策略历史追踪（开头/结尾技法多样化）
        self.used_opening_strategies: List[str] = []
        self.used_ending_techniques: List[str] = []
        
        # 构建核心风格提示词
        self.core_style_prompt = self._build_core_style_prompt()
        
        # 存储已生成章节的风格特征
        # chapter_number -> summary (str or structured dict)
        self.chapter_summaries: Dict[int, Union[str, Dict[str, Any]]] = {}
    
    def _convert_old_protagonist(self) -> Dict:
        """将旧版单主角转换为新版多角色格式"""
        old_protagonist = self.novel_config['protagonist']
        return {
            'protagonists': [{
                'id': 'main',
                'name': old_protagonist['name'],
                'personality': old_protagonist['personality'],
                'background': old_protagonist.get('background', ''),
                'age': old_protagonist.get('age', ''),
                'role': '主角',
                'importance': 'primary'
            }],
            'supporting_characters': []
        }
        
    def _build_core_style_prompt(self) -> str:
        """构建核心风格系统提示词（支持多角色）"""
        
        # 使用 author_voice 替代泛泛的"你是一位专业的小说作家"
        if self.author_voice:
            prompt = f"""{self.author_voice}

你正在创作一部长篇小说。请严格遵守以下设定：

## 角色设定
"""
        else:
            prompt = """你是一位经验丰富的网文作者，擅长写出有节奏感、有辨识度的文字。
你讨厌AI腔——那种什么都写得"正确"但毫无个性的文字。你的文字要有棱角、有脾气。

你正在创作一部长篇小说。请严格遵守以下设定：

## 角色设定
"""
        
        # 添加主角信息
        protagonists = self.characters.get('protagonists', [])
        if protagonists:
            prompt += "### 主角\n"
            for char in protagonists:
                prompt += f"""
- **{char['name']}**（ID: {char.get('id', char['name'])}）
  - 角色定位：{char.get('role', '主角')}
  - 性格：{char['personality']}
  - 背景：{char.get('background', '未指定')}
  - 年龄：{char.get('age', '未指定')}
"""
        
        # 添加配角信息
        supporting = self.characters.get('supporting_characters', [])
        if supporting:
            prompt += "\n### 重要配角\n"
            for char in supporting:
                prompt += f"""
- **{char['name']}**（ID: {char.get('id', char['name'])}）
  - 角色定位：{char.get('role', '配角')}
  - 性格：{char['personality']}
  - 背景：{char.get('background', '未指定')}
  - 重要程度：{char.get('importance', 'minor')}
"""
        
        # 添加角色关系
        if self.relationships:
            prompt += "\n## 角色关系网\n"
            for rel in self.relationships:
                char1_name = self._get_character_name(rel['character1'])
                char2_name = self._get_character_name(rel['character2'])
                prompt += f"- **{char1_name}** 与 **{char2_name}**：{rel['relationship_type']}（{rel['description']}）\n"
        
        # 添加叙事风格
        prompt += f"""
## 叙事风格
- 视角：{self.narrative_style['perspective']}
- 基调：{self.narrative_style['tone']}
- 节奏：{self.narrative_style['pacing']}
- 语言风格：{self.narrative_style['language_style']}

## 整体剧情框架
{self.plot_arc}

## 创作要求
1. **角色一致性**：每个角色的性格、言行、思维方式必须符合其设定
2. **关系维护**：角色间的互动要体现其关系类型和亲密度
3. **视角统一**：使用{self.narrative_style['perspective']}进行叙述
4. **多角色平衡**：合理分配各主角的戏份和发展空间
5. **关系演变**：关系可以随剧情发展，但要自然合理
"""
        
        # 添加风格示例
        if self.style_examples.strip():
            prompt += f"""
## 风格参考示例
以下是目标写作风格的示例片段，请在创作时保持类似的语言风格和叙事节奏：

{self.style_examples}

请在创作时参考上述示例的语言风格、句式结构和情感表达方式。
"""
        
        return prompt
    
    def get_system_prompt(self, task_type: str = "general") -> str:
        """
        获取系统提示词
        
        Args:
            task_type: 任务类型 ('planning' 用于生成章卡, 'writing' 用于生成内容)
            
        Returns:
            完整的系统提示词
        """
        base_prompt = self.core_style_prompt
        
        if task_type == "planning":
            base_prompt += """

## 当前任务
你的任务是为整部小说规划章节大纲。你需要：
1. 将整体剧情合理分配到各个章节
2. 确保每章有明确的主题和发展目标
3. 设置合理的起承转合和情节推进
4. 为每章设定情感基调和关键事件
"""
        elif task_type == "writing":
            base_prompt += f"""

## 当前任务
你的任务是根据章卡信息创作具体的章节内容。要求：
1. 严格遵守章卡中的剧情设定和情节要点
2. 目标字数：约{self.novel_config['words_per_chapter']}字（可适当浮动±500字）
3. 保持与已有章节的连贯性和风格一致性
4. 注重细节描写，让场景生动、人物鲜活
5. 对话要符合人物性格，推动情节发展
"""
        
        return base_prompt
    
    def add_chapter_summary(self, chapter_number: int, summary: Union[str, Dict[str, Any]]):
        """
        添加章节摘要（用于后续章节的上下文记忆）
        
        Args:
            chapter_number: 章节编号
            summary: 章节摘要
        """
        self.chapter_summaries[chapter_number] = summary
    
    def get_context_prompt(self, current_chapter: int) -> str:
        """
        获取上下文提示词（包含前一章的摘要）
        
        Args:
            current_chapter: 当前章节编号
            
        Returns:
            上下文提示词
        """
        if current_chapter <= 1:
            return ""
        
        prev_chapter = current_chapter - 1
        if prev_chapter not in self.chapter_summaries:
            return ""
        
        prev_summary = self.chapter_summaries[prev_chapter]

        # 格式化摘要：支持旧的纯文本摘要，也支持结构化摘要
        if isinstance(prev_summary, dict):
            lines = []
            title = prev_summary.get("title", f"第{prev_chapter}章")
            lines.append(f"- 标题：{title}")
            tone = prev_summary.get("emotional_tone")
            if tone:
                lines.append(f"- 情绪基调：{tone}")
            events = prev_summary.get("key_events") or prev_summary.get("events")
            if isinstance(events, list) and events:
                lines.append("- 关键事件：")
                for e in events[:6]:
                    lines.append(f"  - {e}")
            cast = prev_summary.get("cast")
            if isinstance(cast, list) and cast:
                lines.append(f"- 主要出场：{'、'.join(cast[:8])}")
            unresolved = prev_summary.get("unresolved_threads")
            if isinstance(unresolved, list) and unresolved:
                lines.append("- 未解线索/待推进：")
                for t in unresolved[:4]:
                    lines.append(f"  - {t}")
            end_hook = prev_summary.get("ending_hook")
            if end_hook:
                lines.append(f"- 结尾钩子：{end_hook}")
            summary_text = "\n".join(lines)
        else:
            summary_text = str(prev_summary)

        context = f"""
## 前情提要（用于强连贯）
以下是第{prev_chapter}章的结构化信息，请务必承接“结尾画面/未解点”，避免章节断裂：

{summary_text}

硬性要求：
1) 开头必须用 1-3 个短段落承接上一章最后画面/未解点，再切入本章
2) 不得凭空引入重要人物/设定；若出现上一章未在场人物，必须交代“怎么来/为什么来”
3) 结尾必须留钩子，推动读者读下一章（新任务/新冲突/关键消息/倒计时）
"""
        return context
    
    # ──────────────────────────────────────────────
    # 去AI味 & 多样化策略方法
    # ──────────────────────────────────────────────

    def get_forbidden_phrases(self) -> str:
        """
        格式化禁用词/禁用句式列表，供写作提示词注入。
        """
        if not self.forbidden_phrases:
            return "（未配置禁用词列表）"
        lines = []
        for phrase in self.forbidden_phrases:
            lines.append(f"- ❌ {phrase}")
        return "\n".join(lines)

    def get_random_writing_challenges(self, n: int = 2) -> str:
        """
        从写作技法池中随机抽取 n 个挑战，格式化后返回。
        每次调用结果不同，保证章与章之间有变化。
        """
        if not self.writing_techniques_pool:
            return "（未配置写作技法池）"
        pool = list(self.writing_techniques_pool)
        pick_count = min(n, len(pool))
        selected = random.sample(pool, pick_count)
        lines = [f"{i+1}. {tech}" for i, tech in enumerate(selected)]
        return "\n".join(lines)

    def record_strategy(self, opening: str, ending: str):
        """
        记录本章使用的开头策略和结尾技法，用于后续章节避免重复。
        只保留最近 5 条记录。
        """
        if opening and opening.strip():
            self.used_opening_strategies.append(opening.strip())
            if len(self.used_opening_strategies) > 5:
                self.used_opening_strategies = self.used_opening_strategies[-5:]
        if ending and ending.strip():
            self.used_ending_techniques.append(ending.strip())
            if len(self.used_ending_techniques) > 5:
                self.used_ending_techniques = self.used_ending_techniques[-5:]

    def get_recent_strategies(self, n: int = 3) -> Dict[str, str]:
        """
        返回最近 n 章使用过的开头和结尾策略，供提示词注入以避免重复。
        """
        recent_openings = self.used_opening_strategies[-n:] if self.used_opening_strategies else []
        recent_endings = self.used_ending_techniques[-n:] if self.used_ending_techniques else []
        return {
            "recent_openings": "、".join(recent_openings) if recent_openings else "（无历史记录）",
            "recent_endings": "、".join(recent_endings) if recent_endings else "（无历史记录）",
        }

    def get_recent_opening_strategies_text(self, n: int = 3) -> str:
        """返回最近 n 章开头策略的简洁文本，供 chapter_write 模板使用"""
        recent = self.used_opening_strategies[-n:] if self.used_opening_strategies else []
        return "、".join(recent) if recent else "（暂无——本章可自由选择）"

    def _get_character_name(self, char_id: str) -> str:
        """根据角色ID获取角色名称"""
        for char in self.characters.get('protagonists', []):
            if char.get('id') == char_id:
                return char['name']
        for char in self.characters.get('supporting_characters', []):
            if char.get('id') == char_id:
                return char['name']
        return char_id
    
    def get_all_characters(self) -> List[Dict]:
        """获取所有角色列表"""
        all_chars = []
        all_chars.extend(self.characters.get('protagonists', []))
        all_chars.extend(self.characters.get('supporting_characters', []))
        return all_chars
    
    def get_character_by_id(self, char_id: str) -> Optional[Dict]:
        """根据ID获取角色信息"""
        for char in self.get_all_characters():
            if char.get('id') == char_id:
                return char
        return None
    
    def get_relationships_for_character(self, char_id: str) -> List[Dict]:
        """获取某个角色的所有关系"""
        return [
            rel for rel in self.relationships
            if rel['character1'] == char_id or rel['character2'] == char_id
        ]
    
    def check_style_consistency(self, text: str) -> Dict[str, any]:
        """
        检查文本的风格一致性
        
        Args:
            text: 要检查的文本
            
        Returns:
            检查结果字典，包含是否通过和具体问题
        """
        issues = []
        
        # 检查人称一致性
        perspective = self.narrative_style['perspective']
        if perspective == "第一人称":
            # 检查是否包含"我"，且不应该出现主角名字作为主语
            if "我" not in text[:500]:  # 检查开头500字
                issues.append("警告：第一人称叙述中未发现'我'字，请检查人称是否正确")
        elif perspective == "第三人称" or perspective == "全知视角":
            # 第三人称应该使用角色名字或"他/她"
            has_character = False
            for char in self.get_all_characters():
                if char['name'] in text[:500]:
                    has_character = True
                    break
            if not has_character and "他" not in text[:500] and "她" not in text[:500]:
                issues.append(f"警告：第三人称叙述中未发现角色名字或'他/她'，请检查人称是否正确")
        
        # 检查字数
        char_count = len(text)
        target_words = self.novel_config['words_per_chapter']
        if char_count < target_words - 1000:
            issues.append(f"字数偏少：当前{char_count}字，目标{target_words}字")
        elif char_count > target_words + 1000:
            issues.append(f"字数偏多：当前{char_count}字，目标{target_words}字")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "char_count": char_count
        }
    
    def generate_chapter_summary(self, chapter_content: str, max_length: int = 500) -> str:
        """
        生成章节摘要（简化版本，仅提取前N个字作为摘要）
        实际使用中可以调用LLM生成更好的摘要
        
        Args:
            chapter_content: 章节完整内容
            max_length: 摘要最大长度
            
        Returns:
            章节摘要
        """
        # 兼容旧逻辑：仍提供简易摘要（仅用于没有章卡信息时的兜底）
        # 建议：在 ChapterWriter 中优先使用“基于章卡的结构化摘要”
        # 简化版：提取主要内容，去除标题
        lines = chapter_content.split('\n')
        content_lines = [line for line in lines if line.strip() and not line.startswith('#')]
        
        full_content = '\n'.join(content_lines)
        
        if len(full_content) <= max_length:
            return full_content
        
        # 截取指定长度
        summary = full_content[:max_length] + "..."
        return summary
    
    def save_summaries(self, output_dir: str):
        """
        保存章节摘要到文件
        
        Args:
            output_dir: 输出目录
        """
        summary_file = os.path.join(output_dir, "chapter_summaries.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(self.chapter_summaries, f, ensure_ascii=False, indent=2)
    
    def load_summaries(self, output_dir: str):
        """
        从文件加载章节摘要
        
        Args:
            output_dir: 输出目录
        """
        summary_file = os.path.join(output_dir, "chapter_summaries.json")
        if os.path.exists(summary_file):
            with open(summary_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # 转换键为整数
                self.chapter_summaries = {int(k): v for k, v in data.items()}
