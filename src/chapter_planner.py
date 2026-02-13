"""
章卡生成器
负责根据整体剧情规划生成所有章节的章卡
"""

import os
from typing import Dict, List
from .utils import OpenAIClient, load_text, save_json, ensure_dir, print_summary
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
        
        # 计算max_tokens，不超过模型限制（4096）
        # 对于大量章节，使用固定的合理值
        requested_tokens = self.novel_config['total_chapters'] * 500
        # 限制在4000以内（留出一些缓冲）
        max_tokens = min(requested_tokens, 4000)
        
        # 如果章节数量过多，给出警告
        if self.novel_config['total_chapters'] > 8 and requested_tokens > 4000:
            print(f"⚠️  警告：章节数({self.novel_config['total_chapters']})较多，模型输出可能被截断。")
            print(f"   建议：1) 改用 gpt-3.5-turbo-16k 模型")
            print(f"        2) 或分批生成，如：--start 1 --end 10")
        
        try:
            
            chapter_cards = self.client.chat_completion_with_json(
                messages=messages,
                max_tokens=max_tokens
            )
            
            # 验证返回的数据
            if isinstance(chapter_cards, list):
                print(f"✓ 成功生成 {len(chapter_cards)} 个章卡")
                return chapter_cards
            else:
                raise ValueError("API返回的不是章卡数组")
                
        except Exception as e:
            print(f"✗ 生成章卡失败: {str(e)}")
            raise
    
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
        required_fields = [
            'chapter_number', 'title', 'plot_summary', 
            'scene_description', 'character_state', 
            'emotional_tone', 'key_events', 'style_notes'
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
            
            # 检查章节编号连续性
            if card['chapter_number'] != i:
                print(f"✗ 第{i}章章卡的编号错误: {card['chapter_number']}")
                return False
        
        print("✓ 章卡验证通过")
        return True


def generate_and_save_cards(config: Dict, style_keeper: StyleKeeper, 
                            openai_client: OpenAIClient, 
                            start_chapter: int = 1, 
                            end_chapter: int = None) -> List[Dict]:
    """
    生成并保存章卡的便捷函数
    
    Args:
        config: 配置字典
        style_keeper: 风格管理器
        openai_client: OpenAI客户端
        start_chapter: 起始章节（默认为1）
        end_chapter: 结束章节（默认为总章数）
        
    Returns:
        章卡列表
    """
    # 创建临时配置，调整章节数以支持分批生成
    temp_config = config.copy()
    original_total = config['novel']['total_chapters']
    
    if end_chapter is None:
        end_chapter = original_total
    
    # 验证章节范围
    if start_chapter < 1 or end_chapter > original_total or start_chapter > end_chapter:
        raise ValueError(f"章节范围无效: {start_chapter}-{end_chapter}，总章节数: {original_total}")
    
    # 如果是分批生成，调整配置中的总章节数
    if start_chapter != 1 or end_chapter != original_total:
        print(f"📖 分批生成模式：生成第 {start_chapter}-{end_chapter} 章的章卡")
        print(f"   （总章节数: {original_total}章）")
        
        # 修改提示词，说明这是分批生成
        temp_config['novel'] = temp_config['novel'].copy()
        plot_arc = temp_config['novel'].get('plot_arc', '')
        temp_config['novel']['plot_arc'] = f"""
【分批生成说明】
本次生成第 {start_chapter}-{end_chapter} 章（共 {original_total} 章）

{plot_arc}
"""
        # 临时调整章节数为当前批次
        temp_config['novel']['total_chapters'] = end_chapter - start_chapter + 1
    
    planner = ChapterPlanner(temp_config, style_keeper, openai_client)
    
    # 生成章卡
    chapter_cards = planner.generate_chapter_cards()
    
    # 调整章节编号（如果不是从第1章开始）
    if start_chapter != 1:
        for i, card in enumerate(chapter_cards):
            card['chapter_number'] = start_chapter + i
    
    # 保存章卡（单独保存）
    cards_dir = config['output']['chapter_cards_dir']
    encoding = config['output']['encoding']
    
    for card in chapter_cards:
        chapter_num = card['chapter_number']
        card_path = os.path.join(cards_dir, f"chapter_{chapter_num:02d}.json")
        save_json(card, card_path, encoding=encoding)
        print(f"✓ 章卡已保存: {card_path}")
    
    print(f"✓ 已生成并保存 {len(chapter_cards)} 个章卡")
    return chapter_cards
