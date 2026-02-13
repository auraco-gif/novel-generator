"""
章节内容生成器
负责根据章卡生成具体的章节内容
"""

import os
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
        
        # 如果启用了上下文记忆，添加前情提要
        if self.advanced_config.get('enable_context_memory', True) and prev_chapter_summary:
            context_prompt = self.style_keeper.get_context_prompt(chapter_number)
            if context_prompt:
                system_prompt += "\n" + context_prompt
        
        # 调用API
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # 计算需要的max_tokens
        target_words = self.novel_config.get('words_per_chapter', 6000)
        max_tokens = calculate_max_tokens(target_words)
        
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
        """构建用户提示词（多角色版本）"""
        # 格式化关键事件列表
        key_events = chapter_card.get('key_events', [])
        key_events_list = '\n'.join([f"- {event}" for event in key_events])
        
        # 格式化参与角色
        participating_chars = chapter_card.get('participating_characters', [])
        characters_text = self._format_participating_characters(participating_chars)
        
        # 格式化角色互动提示
        interactions_text = self._format_character_interactions(participating_chars)
        
        # 构建上下文提示
        context_prompt = ""
        if prev_chapter_summary:
            context_prompt = f"""
## 前情回顾
{prev_chapter_summary}

请确保新章节与上一章保持连贯。
"""
        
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
            perspective=self.novel_config['narrative_style']['perspective']
        )
        
        return prompt
    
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
        
        # 生成并保存摘要（用于后续章节的上下文）
        if self.advanced_config.get('enable_context_memory', True):
            summary_length = self.advanced_config.get('context_summary_length', 500)
            summary = self.style_keeper.generate_chapter_summary(content, summary_length)
            self.style_keeper.add_chapter_summary(chapter_number, summary)
    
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
            
            # 获取前一章摘要
            prev_summary = None
            if chapter_num > 1 and self.advanced_config.get('enable_context_memory', True):
                prev_summary = self.style_keeper.chapter_summaries.get(chapter_num - 1)
            
            # 生成内容
            content = self.generate_chapter_content(card, prev_summary)
            
            # 保存内容
            self.save_chapter_content(chapter_num, card['title'], content)
            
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
            
            # 获取前一章摘要
            prev_summary = None
            if chapter_num > 1 and self.advanced_config.get('enable_context_memory', True):
                prev_summary = self.style_keeper.chapter_summaries.get(chapter_num - 1)
            
            # 生成内容
            content = self.generate_chapter_content(card, prev_summary)
            
            # 保存内容
            self.save_chapter_content(chapter_num, card['title'], content)
            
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
