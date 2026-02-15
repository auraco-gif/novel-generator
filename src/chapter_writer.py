"""
章节内容生成器
负责根据章卡生成具体的章节内容
"""

import os
import re
from typing import Dict, List, Optional
from .utils import (OpenAIClient, load_text, load_json, save_text, 
                    ensure_dir, format_chapter_filename, calculate_max_tokens,
                    create_progress_bar)
from .style_keeper import StyleKeeper


class ChapterWriter:
    """章节内容生成器"""
    
    def __init__(self, config: Dict, style_keeper: StyleKeeper, openai_client: OpenAIClient):
        """
        初始化章节生成器
        
        Args:
            config: 配置字典
            style_keeper: 风格管理器
            openai_client: OpenAI客户端
        """
        self.config = config
        self.novel_config = config['novel']
        self.output_config = config.get('output', {})
        self.advanced_config = config.get('advanced', {})
        self.style_keeper = style_keeper
        self.client = openai_client
        
        # 加载提示词模板
        self.prompt_template = self._load_prompt_template()
        
    def _load_prompt_template(self) -> str:
        """加载章节写作提示词模板"""
        template_path = os.path.join('prompts', 'chapter_write.txt')
        if os.path.exists(template_path):
            return load_text(template_path)
        else:
            return self._get_default_template()
    
    def _get_default_template(self) -> str:
        """获取默认的写作提示词模板"""
        return """请根据以下章卡信息，创作第{chapter_number}章的完整内容。

章节标题: {title}
剧情概要: {plot_summary}
场景描述: {scene_description}
人物状态: {character_state}
情绪基调: {emotional_tone}
关键事件: {key_events_list}

要求：
1. 字数约{target_words}字
2. 包含所有关键事件
3. 保持风格一致性

以Markdown格式输出，以"# 第{chapter_number}章 {title}"开头。"""
    
    def load_chapter_card(self, chapter_number: int) -> Dict:
        """
        加载指定章节的章卡
        
        Args:
            chapter_number: 章节编号
            
        Returns:
            章卡字典
        """
        cards_dir = self.output_config.get('chapter_cards_dir', 'output/chapter_cards')
        card_file = os.path.join(cards_dir, f'chapter_{chapter_number:02d}.json')
        
        if not os.path.exists(card_file):
            raise FileNotFoundError(f"章卡文件不存在: {card_file}")
        
        return load_json(card_file)
    
    def load_all_chapter_cards(self) -> List[Dict]:
        """
        加载所有章卡
        
        Returns:
            章卡列表
        """
        cards_dir = self.output_config.get('chapter_cards_dir', 'output/chapter_cards')
        all_cards_file = os.path.join(cards_dir, 'all_chapters.json')
        
        if os.path.exists(all_cards_file):
            return load_json(all_cards_file)
        else:
            # 如果不存在all_chapters.json，逐个加载实际存在的章卡文件
            total_chapters = self.novel_config['total_chapters']
            cards = []
            for i in range(1, total_chapters + 1):
                card_file = os.path.join(cards_dir, f"chapter_{i:02d}.json")
                if os.path.exists(card_file):
                    # 只加载存在的章卡文件
                    cards.append(self.load_chapter_card(i))
                else:
                    # 如果章卡不存在，停止加载（假设章卡是连续的）
                    break
            return cards
    
    def generate_chapter_content(self, chapter_card: Dict, 
                                 prev_chapter_summary: Optional[str] = None) -> str:
        """
        生成单个章节的内容
        
        Args:
            chapter_card: 章卡信息
            prev_chapter_summary: 前一章的摘要（用于上下文记忆）
            
        Returns:
            生成的章节内容
        """
        chapter_number = chapter_card['chapter_number']
        
        # 构建用户提示词
        user_prompt = self._build_user_prompt(chapter_card, prev_chapter_summary)
        
        # 获取系统提示词
        system_prompt = self.style_keeper.get_system_prompt(task_type="writing")
        
        # 如果启用了上下文记忆：前情提要会通过用户提示词的 {context_prompt} 注入
        #（避免在 system/user 两处重复注入导致提示词膨胀）
        
        # 调用API
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # 计算需要的max_tokens
        target_words = self.novel_config.get('words_per_chapter', 6000)
        max_tokens = calculate_max_tokens(target_words)

        # 兼容：部分模型（如 gpt-5*）会消耗较多 reasoning tokens，导致可见输出不足
        model_name = getattr(self.client, "model", "") or ""
        if str(model_name).lower().startswith("gpt-5"):
            max_tokens = min(int(max_tokens * 2), 12000)
        
        print(f"  正在生成第{chapter_number}章: {chapter_card['title']}...")
        
        try:
            content = self.client.chat_completion(
                messages=messages,
                max_tokens=max_tokens
            )
            
            # 验证生成的内容
            if self.advanced_config.get('style_consistency_check', True):
                check_result = self.style_keeper.check_style_consistency(content)
                if not check_result['passed']:
                    print(f"  ⚠ 风格检查发现问题:")
                    for issue in check_result['issues']:
                        print(f"    - {issue}")
                else:
                    print(f"  ✓ 第{chapter_number}章生成完成 ({check_result['char_count']}字)")
            else:
                print(f"  ✓ 第{chapter_number}章生成完成")
            
            return content
            
        except Exception as e:
            print(f"  ✗ 生成第{chapter_number}章失败: {str(e)}")
            raise
    
    def _build_user_prompt(self, chapter_card: Dict, 
                          prev_chapter_summary: Optional[str] = None) -> str:
        """构建用户提示词（多角色版本，含去AI味注入）"""
        # 格式化关键事件列表
        key_events = chapter_card.get('key_events', [])
        key_events_list = '\n'.join([f"- {event}" for event in key_events])
        
        # 格式化参与角色
        participating_chars = chapter_card.get('participating_characters', [])
        characters_text = self._format_participating_characters(participating_chars)
        
        # 格式化角色互动提示
        interactions_text = self._format_character_interactions(participating_chars)
        
        # 构建上下文提示（来自 StyleKeeper 的章节摘要）
        context_prompt = ""
        if self.advanced_config.get('enable_context_memory', True):
            context_prompt = self.style_keeper.get_context_prompt(chapter_card['chapter_number'])

        # 新字段（章卡升级后会提供；为兼容旧章卡，缺省给空值/默认提示）
        bridge_from_prev = chapter_card.get('bridge_from_prev', '')
        opening_strategy = chapter_card.get('opening_strategy', '')
        ending_hook = chapter_card.get('ending_hook', '')

        unresolved_threads = chapter_card.get('unresolved_threads', [])
        if isinstance(unresolved_threads, list):
            unresolved_threads_text = "；".join([str(x) for x in unresolved_threads if str(x).strip()]) or "（无）"
        else:
            unresolved_threads_text = str(unresolved_threads) if unresolved_threads else "（无）"

        introduced_characters = chapter_card.get('introduced_characters', [])
        if isinstance(introduced_characters, list) and introduced_characters:
            introduced_names = [self.style_keeper._get_character_name(cid) for cid in introduced_characters]
            introduced_text = "、".join(introduced_names)
        else:
            introduced_text = "（无）"

        # ── 去AI味注入 ──
        forbidden_phrases = self.style_keeper.get_forbidden_phrases()
        writing_challenge = self.style_keeper.get_random_writing_challenges(n=3)
        recent_opening_strategies = self.style_keeper.get_recent_opening_strategies_text(n=3)
        
        # 填充模板
        prompt = self.prompt_template.format(
            chapter_number=chapter_card['chapter_number'],
            title=chapter_card['title'],
            plot_summary=chapter_card['plot_summary'],
            scene_description=chapter_card['scene_description'],
            character_state=chapter_card['character_state'],
            emotional_tone=chapter_card['emotional_tone'],
            key_events_list=key_events_list,
            participating_characters=characters_text,
            character_interactions=interactions_text,
            style_notes=chapter_card.get('style_notes', ''),
            context_prompt=context_prompt,
            target_words=self.novel_config.get('words_per_chapter', 6000),
            perspective=self.novel_config['narrative_style']['perspective'],
            bridge_from_prev=bridge_from_prev,
            opening_strategy=opening_strategy,
            unresolved_threads=unresolved_threads_text,
            introduced_characters=introduced_text,
            ending_hook=ending_hook,
            forbidden_phrases=forbidden_phrases,
            writing_challenge=writing_challenge,
            recent_opening_strategies=recent_opening_strategies,
        )
        
        return prompt

    def _build_structured_summary(self, chapter_card: Dict, content: str) -> Dict:
        """
        基于章卡 + 生成正文，构建结构化摘要，用于下一章强连贯。
        说明：不额外调用模型，尽量稳定、低成本。
        """
        chapter_num = int(chapter_card.get("chapter_number", 0) or 0)
        title = chapter_card.get("title", "")
        emotional_tone = chapter_card.get("emotional_tone", "")
        key_events = chapter_card.get("key_events", []) or []
        if not isinstance(key_events, list):
            key_events = [str(key_events)]

        unresolved = chapter_card.get("unresolved_threads", []) or []
        if not isinstance(unresolved, list):
            unresolved = [str(unresolved)]

        # 参与角色（用名字存一份，便于提示词阅读）
        participating_ids = chapter_card.get("participating_characters", []) or []
        if not isinstance(participating_ids, list):
            participating_ids = [str(participating_ids)]
        cast_names = [self.style_keeper._get_character_name(cid) for cid in participating_ids]

        ending_hook = chapter_card.get("ending_hook", "")

        # 提取结尾画面（取最后几行非空正文，帮助下一章"承接"）
        lines = [ln.strip() for ln in content.split("\n") if ln.strip() and not ln.strip().startswith("#")]
        last_scene = "\n".join(lines[-4:]) if lines else ""

        return {
            "chapter_number": chapter_num,
            "title": title,
            "emotional_tone": emotional_tone,
            "key_events": [str(x) for x in key_events][:8],
            "cast": cast_names[:10],
            "unresolved_threads": [str(x) for x in unresolved if str(x).strip()][:6],
            "ending_hook": str(ending_hook).strip(),
            "last_scene": last_scene[:400],
        }

    def _post_generation_checks(self, content: str, chapter_card: Dict):
        """
        生成后综合检查：角色连贯、排版、结尾风格、以及AI味检测。
        不阻断生成，只给用户定位线索。
        """
        chapter_num = chapter_card.get("chapter_number", "?")

        # ── 1. 角色连贯性检查 ──
        participating_ids = chapter_card.get("participating_characters", []) or []
        if not isinstance(participating_ids, list):
            participating_ids = [str(participating_ids)]

        allowed_names = set(self.style_keeper._get_character_name(cid) for cid in participating_ids)
        all_known = self.style_keeper.get_all_characters()
        known_name_to_id = {c.get("name"): c.get("id") for c in all_known if c.get("name") and c.get("id")}

        mentioned_known = []
        for name in known_name_to_id.keys():
            if name and name in content:
                mentioned_known.append(name)

        unexpected = [n for n in mentioned_known if n not in allowed_names]
        if unexpected:
            print("  \u26a0 \u89d2\u8272\u8fde\u8d2f\u6027\uff1a\u672c\u7ae0\u63d0\u5230\u4e86\u672a\u5728\u7ae0\u5361\u51fa\u573a\u5217\u8868\u4e2d\u7684\u89d2\u8272\uff1a")
            for n in unexpected[:6]:
                print(f"    - {n}")

        # ── 2. 排版提醒：过长段落 ──
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip() and not p.strip().startswith("#")]
        long_paras = [p for p in paragraphs if len(p) >= 220]
        if long_paras:
            print(f"  \u26a0 \u6392\u7248\uff1a\u68c0\u6d4b\u5230 {min(len(long_paras), 5)} \u6bb5\u8f83\u957f\u6bb5\u843d")

        # ── 3. 结尾提醒 ──
        tail = "\n".join([ln.strip() for ln in content.split("\n") if ln.strip()][-6:])
        tail_patterns = [
            r'\u65e5\u8bb0', r'\u91cc\u7a0b\u7891', r'\u65e0\u7591\u6210\u4e3a',
            r'\u5979(\u66f4)?\u52a0\u575a\u4fe1', r'\u8fd9\u4e00\u523b',
            r'\u503c\u5f97\u7684', r'\u6216\u8bb8.*\u5c31\u662f', r'\u4e5f\u8bb8.*\u6210\u957f'
        ]
        combined_tail = "|".join(tail_patterns)
        if re.search(f"({combined_tail})$", tail):
            print("  \u26a0 \u7ed3\u5c3e\u53ef\u80fd\u504f\u603b\u7ed3\u5f0f\uff0c\u5efa\u8bae\u843d\u5728\u94a9\u5b50\u4e0a")

        # ── 4. AI味检测：禁用词扫描 ──
        forbidden = self.style_keeper.forbidden_phrases
        if forbidden:
            found_forbidden = {}
            for phrase in forbidden:
                clean_phrase = str(phrase).split("#")[0].strip().strip('"').strip("'")
                if not clean_phrase or len(clean_phrase) < 2:
                    continue
                count = content.count(clean_phrase)
                if count > 0:
                    found_forbidden[clean_phrase] = count
            if found_forbidden:
                total_hits = sum(found_forbidden.values())
                top_offenders = sorted(found_forbidden.items(), key=lambda x: -x[1])[:8]
                print(f"  \u26a0 AI\u5473\u68c0\u6d4b\uff1a\u53d1\u73b0 {total_hits} \u5904\u7981\u7528\u8bcd\uff1a")
                for phrase, cnt in top_offenders:
                    print(f"    - \u300c{phrase}\u300d x{cnt}")

        # ── 5. AI味检测：排比句模式（连续4+行以同一字开头） ──
        text_lines = [ln.strip() for ln in content.split("\n") if ln.strip() and not ln.startswith("#")]
        streak = 1
        for i in range(1, len(text_lines)):
            if (text_lines[i] and text_lines[i-1]
                    and text_lines[i][0] == text_lines[i-1][0]
                    and len(text_lines[i]) > 5):
                streak += 1
                if streak >= 4:
                    print(f"  \u26a0 AI\u5473\uff1a\u8fde\u7eed{streak}\u884c\u4ee5\u300c{text_lines[i][0]}\u300d\u5f00\u5934\uff08\u6392\u6bd4/\u91cd\u590d\uff09")
                    break
            else:
                streak = 1

        # ── 6. AI味检测：段尾总结模式 ──
        summary_tail_count = 0
        for para in paragraphs[:20]:
            last_line = para.strip().split("\n")[-1].strip()
            if re.search(r'(\u5979\u77e5\u9053|\u4ed6\u77e5\u9053|\u5979\u660e\u767d|\u4ed6\u660e\u767d|\u8fd9\u8ba9\u5979|\u8fd9\u8ba9\u4ed6|\u8fd9\u4e00\u523b|\u5979\u610f\u8bc6\u5230|\u4ed6\u610f\u8bc6\u5230)', last_line):
                summary_tail_count += 1
        if summary_tail_count >= 3:
            print(f"  \u26a0 AI\u5473\uff1a{summary_tail_count}\u6bb5\u4ee5\u201c\u5979/\u4ed6\u77e5\u9053/\u660e\u767d/\u610f\u8bc6\u5230\u201d\u7ed3\u5c3e")
    
    def _format_participating_characters(self, char_ids: List[str]) -> str:
        """格式化参与角色信息"""
        if not char_ids:
            return "本章主要角色未指定"
        
        char_list = []
        for char_id in char_ids:
            char = self.style_keeper.get_character_by_id(char_id)
            if char:
                char_list.append(f"{char['name']}（{char['personality']}）")
        
        return "、".join(char_list) if char_list else "本章主要角色未指定"
    
    def _format_character_interactions(self, char_ids: List[str]) -> str:
        """格式化角色互动提示"""
        if len(char_ids) < 2:
            return "本章为单角色场景"
        
        interactions = []
        for i, char1_id in enumerate(char_ids):
            for char2_id in char_ids[i+1:]:
                # 查找两个角色之间的关系
                for rel in self.style_keeper.relationships:
                    if (rel['character1'] == char1_id and rel['character2'] == char2_id) or \
                       (rel['character1'] == char2_id and rel['character2'] == char1_id):
                        char1_name = self.style_keeper._get_character_name(char1_id)
                        char2_name = self.style_keeper._get_character_name(char2_id)
                        interactions.append(
                            f"{char1_name}与{char2_name}的互动要体现{rel['relationship_type']}关系"
                        )
        
        return "；".join(interactions) if interactions else "按照角色性格自然互动"
    
    def save_chapter_content(self, chapter_number: int, title: str, content: str):
        """
        保存章节内容到文件
        
        Args:
            chapter_number: 章节编号
            title: 章节标题
            content: 章节内容
        """
        output_dir = self.output_config.get('chapters_dir', 'output/chapters')
        ensure_dir(output_dir)
        
        # 格式化文件名
        filename_format = self.output_config.get('chapter_filename_format', '第{:02d}章-{}.md')
        filename = format_chapter_filename(chapter_number, title, filename_format)
        filepath = os.path.join(output_dir, filename)
        
        # 保存文件
        encoding = self.output_config.get('encoding', 'utf-8')
        save_text(content, filepath, encoding)
    
    def generate_all_chapters(self, start_chapter: int = 1, 
                            end_chapter: Optional[int] = None):
        """
        生成所有章节（或指定范围的章节）
        
        Args:
            start_chapter: 起始章节
            end_chapter: 结束章节（None表示到最后一章）
        """
        # 加载所有章卡
        all_cards = self.load_all_chapter_cards()
        
        if len(all_cards) == 0:
            raise ValueError("未找到任何章卡文件，请先生成章卡（使用 --cards-only）")
        
        if end_chapter is None:
            end_chapter = len(all_cards)
        
        # 确保范围有效
        start_chapter = max(1, start_chapter)
        end_chapter = min(end_chapter, len(all_cards))
        
        # 检查所需章卡是否存在
        if start_chapter > len(all_cards):
            raise ValueError(
                f"起始章节({start_chapter})超出已有章卡范围(1-{len(all_cards)})。\n"
                f"提示：请先生成第{start_chapter}-{end_chapter}章的章卡。"
            )
        
        if end_chapter > len(all_cards):
            print(f"⚠️  警告：结束章节({end_chapter})超出已有章卡({len(all_cards)})，将只生成到第{len(all_cards)}章")
            end_chapter = len(all_cards)
        
        print(f"\n开始生成章节内容 (第{start_chapter}章 到 第{end_chapter}章)...")
        
        # 加载已有的摘要（如果有）
        if self.advanced_config.get('enable_context_memory', True):
            output_dir = self.output_config.get('chapters_dir', 'output/chapters')
            self.style_keeper.load_summaries(output_dir)
        
        # 创建进度条
        total = end_chapter - start_chapter + 1
        pbar = create_progress_bar(total, "生成章节")
        
        # 逐章生成
        for i in range(start_chapter - 1, end_chapter):
            card = all_cards[i]
            chapter_num = card['chapter_number']
            
            # 生成内容
            content = self.generate_chapter_content(card, None)

            # 综合检查：角色跳跃/排版/结尾/AI味
            self._post_generation_checks(content, card)

            # 记录本章使用的开头/结尾策略（避免后续章节重复）
            self.style_keeper.record_strategy(
                card.get('opening_strategy', ''),
                card.get('ending_technique', card.get('ending_hook', ''))
            )
            
            # 保存内容
            self.save_chapter_content(chapter_num, card['title'], content)

            # 生成并保存结构化摘要（用于后续章节强连贯）
            if self.advanced_config.get('enable_context_memory', True):
                summary = self._build_structured_summary(card, content)
                self.style_keeper.add_chapter_summary(chapter_num, summary)
            
            pbar.update(1)
        
        pbar.close()
        
        # 保存摘要
        if self.advanced_config.get('enable_context_memory', True):
            output_dir = self.output_config.get('chapters_dir', 'output/chapters')
            self.style_keeper.save_summaries(output_dir)
        
        print(f"\n✓ 成功生成 {total} 章内容")
    
    def generate_specific_chapters(self, chapter_numbers: List[int]):
        """
        生成指定的章节
        
        Args:
            chapter_numbers: 章节编号列表
        """
        print(f"\n开始生成指定章节: {chapter_numbers}...")
        
        # 加载已有的摘要（如果有）
        if self.advanced_config.get('enable_context_memory', True):
            output_dir = self.output_config.get('chapters_dir', 'output/chapters')
            self.style_keeper.load_summaries(output_dir)
        
        pbar = create_progress_bar(len(chapter_numbers), "生成章节")
        
        for chapter_num in chapter_numbers:
            # 加载章卡
            card = self.load_chapter_card(chapter_num)

            # 生成内容
            content = self.generate_chapter_content(card, None)

            # 综合检查：角色跳跃/排版/结尾/AI味
            self._post_generation_checks(content, card)

            # 记录本章使用的开头/结尾策略
            self.style_keeper.record_strategy(
                card.get('opening_strategy', ''),
                card.get('ending_technique', card.get('ending_hook', ''))
            )
            
            # 保存内容
            self.save_chapter_content(chapter_num, card['title'], content)

            # 生成并保存结构化摘要（用于后续章节强连贯）
            if self.advanced_config.get('enable_context_memory', True):
                summary = self._build_structured_summary(card, content)
                self.style_keeper.add_chapter_summary(chapter_num, summary)
            
            pbar.update(1)
        
        pbar.close()
        
        print(f"\n✓ 成功生成 {len(chapter_numbers)} 章内容")


def generate_and_save_chapters(config: Dict, style_keeper: StyleKeeper,
                               openai_client: OpenAIClient,
                               start_chapter: int = 1,
                               end_chapter: Optional[int] = None):
    """
    生成并保存章节的便捷函数
    
    Args:
        config: 配置字典
        style_keeper: 风格管理器
        openai_client: OpenAI客户端
        start_chapter: 起始章节
        end_chapter: 结束章节
    """
    writer = ChapterWriter(config, style_keeper, openai_client)
    writer.generate_all_chapters(start_chapter, end_chapter)
