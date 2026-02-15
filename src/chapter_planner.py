"""
章卡生成器
负责根据整体剧情规划生成所有章节的章卡
"""

import os
from typing import Dict, List, Optional, Any
from .utils import OpenAIClient, load_text, save_json, ensure_dir, print_summary, load_json
from .style_keeper import StyleKeeper


class ChapterPlanner:
    """章节规划器 - 生成结构化的章卡"""
    
    def __init__(self, config: Dict, style_keeper: StyleKeeper, openai_client: OpenAIClient):
        """
        初始化章节规划器
        
        Args:
            config: 配置字典
            style_keeper: 风格管理器
            openai_client: OpenAI客户端
        """
        self.config = config
        self.novel_config = config['novel']
        self.output_config = config.get('output', {})
        self.style_keeper = style_keeper
        self.client = openai_client
        
        # 加载提示词模板
        self.prompt_template = self._load_prompt_template()
        
    def _load_prompt_template(self) -> str:
        """加载章卡生成提示词模板"""
        template_path = os.path.join('prompts', 'chapter_plan.txt')
        if os.path.exists(template_path):
            return load_text(template_path)
        else:
            # 如果模板文件不存在，使用默认模板
            return self._get_default_template()
    
    def _get_default_template(self) -> str:
        """获取默认的提示词模板"""
        return """你需要为一部小说规划详细的章节大纲。请为所有{total_chapters}章生成章卡。

每个章卡需要包含：
- chapter_number: 章节编号
- title: 章节标题
- plot_summary: 剧情概要
- scene_description: 场景描述
- character_state: 人物状态变化
- emotional_tone: 情绪基调
- key_events: 关键事件列表
- style_notes: 风格注意事项

请以JSON数组格式返回所有章卡。"""
    
    def generate_chapter_cards(self) -> List[Dict]:
        """
        生成所有章节的章卡
        
        Returns:
            章卡列表
        """
        print("\n开始生成章卡...")
        print(f"总章节数: {self.novel_config['total_chapters']}")
        
        # 构建用户提示词
        user_prompt = self._build_user_prompt()
        
        # 获取系统提示词
        system_prompt = self.style_keeper.get_system_prompt(task_type="planning")
        
        # 调用API
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        print("正在调用OpenAI API生成章卡...")
        
        # 计算 max_tokens（不同模型的 completion 上限不同）
        per_chapter_tokens = 900
        requested_tokens = self.novel_config['total_chapters'] * per_chapter_tokens

        model_name = getattr(self.client, "model", "") or ""
        model_lower = model_name.lower()
        if model_lower.startswith("gpt-4"):
            completion_limit = 4000
        else:
            completion_limit = 12000

        max_tokens = min(max(requested_tokens, 1600), completion_limit)
        
        if self.novel_config['total_chapters'] > 5 and requested_tokens > 4000:
            print(f"⚠️  警告：本批章节数({self.novel_config['total_chapters']})较多，建议分批 3-5 章")
        
        try:
            chapter_cards = self.client.chat_completion_with_json(
                messages=messages,
                max_tokens=max_tokens
            )
            
            if isinstance(chapter_cards, list):
                print(f"✓ 成功生成 {len(chapter_cards)} 个章卡")
                return chapter_cards
            else:
                raise ValueError("API返回的不是章卡数组")
                
        except Exception as e:
            print(f"✗ 生成章卡失败: {str(e)}")
            raise

    def generate_single_chapter_card(
        self,
        chapter_number: int,
        total_chapters: int,
        prev_card: Optional[Dict[str, Any]] = None,
        recent_opening_strategies: Optional[List[str]] = None,
        recent_ending_techniques: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        逐章生成单个章卡（含策略多样化约束）。
        """
        characters_info = self._format_characters_info()
        relationships_info = self._format_relationships_info()
        narrative_style = self.novel_config['narrative_style']
        style_desc = f"{narrative_style['perspective']}，{narrative_style['tone']}"
        chapter_title_style = self.novel_config.get('chapter_title_style', '简洁有力')

        prev_hint = ""
        if prev_card:
            prev_hint = (
                "### 上一章章卡摘要（用于承接）\n"
                f"- 上一章标题：{prev_card.get('title', '')}\n"
                f"- 上一章结尾钩子：{prev_card.get('ending_hook', '')}\n"
                f"- 上一章未解线索：{prev_card.get('unresolved_threads', [])}\n"
                f"- 上一章开头策略：{prev_card.get('opening_strategy', '')}\n"
                f"- 上一章结尾技法：{prev_card.get('ending_technique', '')}\n"
            )

        # 构建策略多样化提示
        diversity_hint = ""
        if recent_opening_strategies:
            recent_open_text = "、".join(recent_opening_strategies[-3:])
            diversity_hint += f"\n**最近3章已使用的开头策略**：{recent_open_text}——本章必须选择不同的类型。"
        if recent_ending_techniques:
            recent_end_text = "、".join(recent_ending_techniques[-3:])
            diversity_hint += f"\n**最近3章已使用的结尾技法**：{recent_end_text}——本章必须选择不同的类型。"
        if not diversity_hint:
            diversity_hint = "（自由选择）"

        user_prompt = (
            f"你正在为一部小说生成单章章卡。这是第 {chapter_number} 章（全书共 {total_chapters} 章）。\n\n"
            f"## 小说基本信息\n"
            f"### 主要角色\n{characters_info}\n\n"
            f"### 角色关系\n{relationships_info}\n\n"
            f"### 整体剧情（总纲）\n{self.novel_config.get('plot_arc','')}\n\n"
            f"### 叙事风格\n{style_desc}\n\n"
            f"### 章节标题风格\n{chapter_title_style}\n\n"
            f"{prev_hint}\n\n"
            f"## 任务要求（只生成本章）\n"
            f"只输出一个 JSON 对象（不是数组），字段必须包含并且每个字段只出现一次：\n"
            f"- chapter_number (必须等于 {chapter_number})\n"
            f"- title\n"
            f"- plot_summary (不超过 250 字)\n"
            f"- scene_description\n"
            f"- character_state\n"
            f"- emotional_tone\n"
            f"- key_events (数组，3-5条；至少1条是意料之外的生活碎片而非主线必需)\n"
            f"- style_notes (包含至少1条具体的反AI提示，如'本章禁止用仿佛/不禁'或'用动作代替心理描写')\n"
            f"- participating_characters (角色ID数组)\n"
            f"- bridge_from_prev (1-3句，承接上一章结尾画面/未解点)\n"
            f"- opening_strategy：从以下12种中选一种并写清楚怎么开场{diversity_hint}：\n"
            f"    对话开场 / 动作开场 / 系统提示开场 / 群聊消息开场 / 内心OS开场 / 反常识开场 /\n"
            f"    环境声音感官开场 / 物品特写开场 / 时间跳跃开场 / 他人视角开场 / 蒙太奇快闪开场 / 静默开场\n"
            f"- ending_hook (1-2句，强钩子，推动读者看下一章；避免总结式)\n"
            f"- ending_technique：从以下9种中选一种{diversity_hint}：\n"
            f"    悬念断句 / 反转揭示 / 情绪高点定格 / 话说一半 / 系统突袭 / 别人的一句话 / 画面定格 / 反差静默 / 倒计时数字\n"
            f"- unresolved_threads (数组，1-3条)\n"
            f"- introduced_characters (数组，可为空)\n"
            f"- introduced_character_notes (对象，可为空)\n"
            f"- continuity_guardrails (数组，1-3条硬约束)\n"
            f"- introduced_npcs (数组，可为空；NPC需包含 name/role/purpose)\n\n"
            f"硬性规则：\n"
            f"1) 只输出 JSON，不要输出任何解释，不要输出 ```json 代码块标记\n"
            f"2) 不要重复字段名\n"
            f"3) 不要截断字符串，确保引号/括号闭合\n"
            f"4) opening_strategy 和 ending_technique 连续3章不得重复同一类型\n"
        )

        system_prompt = self.style_keeper.get_system_prompt(task_type="planning")
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # 单章章卡输出预算：给足，避免截断
        model_name = getattr(self.client, "model", "") or ""
        if str(model_name).lower().startswith("gpt-4"):
            max_tokens = 1800
        else:
            max_tokens = 4500

        card = self.client.chat_completion_with_json(messages=messages, max_tokens=max_tokens)
        if not isinstance(card, dict):
            raise ValueError("单章章卡返回的不是JSON对象")
        return card
    
    def _build_user_prompt(self) -> str:
        """构建用户提示词（多角色版本）"""
        
        # 构建角色信息文本
        characters_info = self._format_characters_info()
        
        # 构建关系信息文本
        relationships_info = self._format_relationships_info()
        
        # 格式化叙事风格
        narrative_style = self.novel_config['narrative_style']
        style_desc = f"{narrative_style['perspective']}，{narrative_style['tone']}"
        
        # 填充模板
        prompt = self.prompt_template.format(
            total_chapters=self.novel_config['total_chapters'],
            characters_info=characters_info,
            relationships_info=relationships_info,
            plot_arc=self.novel_config['plot_arc'],
            narrative_style=style_desc,
            chapter_title_style=self.novel_config.get('chapter_title_style', '简洁有力')
        )
        
        return prompt
    
    def _format_characters_info(self) -> str:
        """格式化角色信息为文本"""
        characters = self.style_keeper.characters
        text = ""
        
        # 主角
        protagonists = characters.get('protagonists', [])
        if protagonists:
            text += "**主角：**\n"
            for char in protagonists:
                text += f"- {char['name']}：{char['personality']}\n"
        
        # 配角
        supporting = characters.get('supporting_characters', [])
        if supporting:
            text += "\n**重要配角：**\n"
            for char in supporting:
                text += f"- {char['name']}（{char.get('role', '配角')}）：{char['personality']}\n"
        
        return text
    
    def _format_relationships_info(self) -> str:
        """格式化角色关系为文本"""
        if not self.style_keeper.relationships:
            return "暂无特定关系设定"
        
        text = ""
        for rel in self.style_keeper.relationships:
            char1 = self.style_keeper._get_character_name(rel['character1'])
            char2 = self.style_keeper._get_character_name(rel['character2'])
            text += f"- {char1} 与 {char2}：{rel['relationship_type']}（{rel['description']}）\n"
        
        return text
    
    def save_chapter_cards(self, chapter_cards: List[Dict]):
        """
        保存章卡到文件
        
        Args:
            chapter_cards: 章卡列表
        """
        output_dir = self.output_config.get('chapter_cards_dir', 'output/chapter_cards')
        ensure_dir(output_dir)
        
        print(f"\n保存章卡到 {output_dir}/...")
        
        # 保存每个章卡为单独的JSON文件
        for card in chapter_cards:
            chapter_num = card['chapter_number']
            filename = f"chapter_{chapter_num:02d}.json"
            filepath = os.path.join(output_dir, filename)
            save_json(card, filepath)
        
        # 同时保存一个包含所有章卡的文件
        all_cards_path = os.path.join(output_dir, 'all_chapters.json')
        save_json(chapter_cards, all_cards_path)
        
        print(f"✓ 已保存 {len(chapter_cards)} 个章卡")
        
        # 打印摘要
        self._print_cards_summary(chapter_cards)
    
    def _print_cards_summary(self, chapter_cards: List[Dict]):
        """打印章卡摘要"""
        print("\n" + "=" * 80)
        print("章卡生成摘要".center(78))
        print("=" * 80)
        
        for card in chapter_cards[:5]:  # 只显示前5章
            print(f"\n第{card['chapter_number']:02d}章: {card['title']}")
            print(f"  剧情: {card['plot_summary'][:60]}...")
            print(f"  基调: {card['emotional_tone']}")
            opening = card.get('opening_strategy', '')
            ending_tech = card.get('ending_technique', '')
            if opening:
                print(f"  开头: {str(opening)[:50]}...")
            if ending_tech:
                print(f"  结尾技法: {str(ending_tech)[:50]}")
        
        if len(chapter_cards) > 5:
            print(f"\n... 共 {len(chapter_cards)} 章 ...")
        
        print("\n" + "=" * 80)
    
    def validate_chapter_cards(self, chapter_cards: List[Dict]) -> bool:
        """
        验证章卡的完整性
        
        Args:
            chapter_cards: 章卡列表
            
        Returns:
            是否验证通过
        """
        # 基础必需字段
        required_fields = [
            'chapter_number',
            'title',
            'plot_summary',
            'scene_description',
            'character_state',
            'emotional_tone',
            'key_events',
            'style_notes',
            'participating_characters',
        ]
        
        if not isinstance(chapter_cards, list):
            print("✗ 章卡格式错误：应该是一个列表")
            return False
        
        if len(chapter_cards) != self.novel_config['total_chapters']:
            print(f"✗ 章卡数量不匹配：期望{self.novel_config['total_chapters']}章，实际{len(chapter_cards)}章")
            return False
        
        for i, card in enumerate(chapter_cards, 1):
            # 检查必需字段
            missing_fields = [field for field in required_fields if field not in card]
            if missing_fields:
                print(f"✗ 第{i}章章卡缺少字段: {', '.join(missing_fields)}")
                return False

            # 兼容新字段：缺失时补默认值
            card.setdefault('bridge_from_prev', '')
            card.setdefault('opening_strategy', '')
            card.setdefault('ending_hook', '')
            card.setdefault('ending_technique', '')
            card.setdefault('unresolved_threads', [])
            card.setdefault('introduced_characters', [])
            card.setdefault('introduced_character_notes', {})
            card.setdefault('continuity_guardrails', [])
            card.setdefault('introduced_npcs', [])

            # 规范化类型
            if not isinstance(card.get('key_events', []), list):
                card['key_events'] = [str(card['key_events'])]
            if not isinstance(card.get('participating_characters', []), list):
                card['participating_characters'] = [str(card['participating_characters'])]
            if not isinstance(card.get('unresolved_threads', []), list):
                card['unresolved_threads'] = [str(card['unresolved_threads'])]
            if not isinstance(card.get('introduced_characters', []), list):
                card['introduced_characters'] = [str(card['introduced_characters'])]
            if not isinstance(card.get('continuity_guardrails', []), list):
                card['continuity_guardrails'] = [str(card['continuity_guardrails'])]
            if not isinstance(card.get('introduced_character_notes', {}), dict):
                card['introduced_character_notes'] = {}
            if not isinstance(card.get('introduced_npcs', []), list):
                card['introduced_npcs'] = []
            
            # 检查章节编号连续性
            if card['chapter_number'] != i:
                print(f"✗ 第{i}章章卡的编号错误: {card['chapter_number']}")
                return False

            # 一致性检查
            introduced = set(card.get('introduced_characters', []) or [])
            participating = set(card.get('participating_characters', []) or [])
            if introduced and not introduced.issubset(participating):
                diff = ", ".join(sorted(introduced - participating))
                print(f"⚠️  第{i}章提示：introduced_characters 不在 participating_characters 中：{diff}")
        
        print("✓ 章卡验证通过")
        return True


def generate_and_save_cards(config: Dict, style_keeper: StyleKeeper, 
                            openai_client: OpenAIClient, 
                            start_chapter: int = 1, 
                            end_chapter: int = None) -> List[Dict]:
    """
    生成并保存章卡的便捷函数（含策略多样化追踪）
    """
    original_total = config['novel']['total_chapters']

    if end_chapter is None:
        end_chapter = original_total

    # 验证章节范围
    if start_chapter < 1 or end_chapter > original_total or start_chapter > end_chapter:
        raise ValueError(f"章节范围无效: {start_chapter}-{end_chapter}，总章节数: {original_total}")

    print(f"📖 分批生成模式：生成第 {start_chapter}-{end_chapter} 章的章卡")
    print(f"   （总章节数: {original_total}章）")

    planner = ChapterPlanner(config, style_keeper, openai_client)

    # 逐章生成
    chapter_cards: List[Dict] = []
    cards_dir = config['output']['chapter_cards_dir']
    encoding = config['output']['encoding']
    ensure_dir(cards_dir)

    # 收集最近的开头/结尾策略（从已有章卡中读取）
    recent_openings: List[str] = []
    recent_endings: List[str] = []

    # 先从之前已存在的章卡中提取策略历史
    for prev_ch in range(max(1, start_chapter - 3), start_chapter):
        prev_path = os.path.join(cards_dir, f"chapter_{prev_ch:02d}.json")
        if os.path.exists(prev_path):
            try:
                old_card = load_json(prev_path, encoding=encoding)
                opening = old_card.get('opening_strategy', '')
                if opening:
                    recent_openings.append(str(opening).split("：")[0].split(":")[0].strip())
                ending_tech = old_card.get('ending_technique', '')
                if ending_tech:
                    recent_endings.append(str(ending_tech).strip())
            except Exception:
                pass

    for ch in range(start_chapter, end_chapter + 1):
        prev_card = None
        prev_path = os.path.join(cards_dir, f"chapter_{ch-1:02d}.json")
        if ch > 1 and os.path.exists(prev_path):
            try:
                prev_card = load_json(prev_path, encoding=encoding)
            except Exception:
                prev_card = None

        print(f"正在生成第{ch}章章卡...")
        card = planner.generate_single_chapter_card(
            chapter_number=ch,
            total_chapters=original_total,
            prev_card=prev_card,
            recent_opening_strategies=recent_openings[-3:] if recent_openings else None,
            recent_ending_techniques=recent_endings[-3:] if recent_endings else None,
        )
        chapter_cards.append(card)

        # 更新策略历史
        opening = card.get('opening_strategy', '')
        if opening:
            recent_openings.append(str(opening).split("：")[0].split(":")[0].strip())
        ending_tech = card.get('ending_technique', '')
        if ending_tech:
            recent_endings.append(str(ending_tech).strip())

        # 同步记录到 style_keeper（供后续写章时使用）
        style_keeper.record_strategy(opening, ending_tech)
    
    # 保存章卡（单独保存）
    for card in chapter_cards:
        chapter_num = card['chapter_number']
        card_path = os.path.join(cards_dir, f"chapter_{chapter_num:02d}.json")
        save_json(card, card_path, encoding=encoding)
        print(f"✓ 章卡已保存: {card_path}")
    
    print(f"✓ 已生成并保存 {len(chapter_cards)} 个章卡")
    return chapter_cards
