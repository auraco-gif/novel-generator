#!/usr/bin/env python3
"""
多角色功能测试脚本
测试向后兼容性和新的多角色功能
"""

import sys
import os

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_old_config_compatibility():
    """测试旧版单主角配置的兼容性"""
    print("\n" + "="*60)
    print("测试1: 旧版单主角配置兼容性")
    print("="*60)
    
    # 模拟旧版配置
    old_config = {
        'novel': {
            'protagonist': {
                'name': '李明',
                'personality': '内向但坚韧',
                'background': '普通高中生',
                'age': 17
            },
            'narrative_style': {
                'perspective': '第一人称',
                'tone': '现代都市',
                'pacing': '节奏适中',
                'language_style': '平实流畅'
            },
            'plot_arc': '测试剧情',
            'style_examples': '',
            'total_chapters': 20,
            'words_per_chapter': 6000
        }
    }
    
    try:
        from src.style_keeper import StyleKeeper
        
        keeper = StyleKeeper(old_config)
        
        # 检查是否正确转换
        assert 'protagonists' in keeper.characters
        assert len(keeper.characters['protagonists']) == 1
        assert keeper.characters['protagonists'][0]['name'] == '李明'
        assert keeper.characters['protagonists'][0]['id'] == 'main'
        assert len(keeper.relationships) == 0
        
        print("✓ 旧版配置成功转换为新格式")
        print(f"  - 主角: {keeper.characters['protagonists'][0]['name']}")
        print(f"  - ID: {keeper.characters['protagonists'][0]['id']}")
        print(f"  - 关系数量: {len(keeper.relationships)}")
        
        # 测试生成提示词
        prompt = keeper._build_core_style_prompt()
        assert '李明' in prompt
        assert '主角' in prompt
        print("✓ 提示词生成正常")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_new_multi_character_config():
    """测试新版多角色配置"""
    print("\n" + "="*60)
    print("测试2: 新版多角色配置")
    print("="*60)
    
    # 模拟新版多角色配置
    new_config = {
        'novel': {
            'characters': {
                'protagonists': [
                    {
                        'id': 'li_ming',
                        'name': '李明',
                        'role': '主角',
                        'personality': '内向但坚韧',
                        'background': '普通高中生',
                        'age': 17,
                        'importance': 'primary'
                    },
                    {
                        'id': 'zhang_wei',
                        'name': '张伟',
                        'role': '主角',
                        'personality': '外向开朗',
                        'background': '体育生',
                        'age': 18,
                        'importance': 'primary'
                    }
                ],
                'supporting_characters': [
                    {
                        'id': 'wang_xue',
                        'name': '王雪',
                        'role': '青梅竹马',
                        'personality': '温柔体贴',
                        'importance': 'major'
                    }
                ]
            },
            'relationships': [
                {
                    'character1': 'li_ming',
                    'character2': 'zhang_wei',
                    'relationship_type': '挚友',
                    'description': '从小一起长大',
                    'intimacy': 9
                },
                {
                    'character1': 'li_ming',
                    'character2': 'wang_xue',
                    'relationship_type': '青梅竹马',
                    'description': '邻居兼同学',
                    'intimacy': 7
                }
            ],
            'narrative_style': {
                'perspective': '第三人称',
                'tone': '现代都市',
                'pacing': '节奏适中',
                'language_style': '平实流畅'
            },
            'plot_arc': '多主角测试剧情',
            'style_examples': '',
            'total_chapters': 20,
            'words_per_chapter': 6000
        }
    }
    
    try:
        from src.style_keeper import StyleKeeper
        
        keeper = StyleKeeper(new_config)
        
        # 检查角色加载
        all_chars = keeper.get_all_characters()
        assert len(all_chars) == 3
        print(f"✓ 成功加载 {len(all_chars)} 个角色")
        
        # 检查主角
        protagonists = keeper.characters['protagonists']
        assert len(protagonists) == 2
        print(f"  - 主角数量: {len(protagonists)}")
        for p in protagonists:
            print(f"    - {p['name']} (ID: {p['id']})")
        
        # 检查配角
        supporting = keeper.characters['supporting_characters']
        assert len(supporting) == 1
        print(f"  - 配角数量: {len(supporting)}")
        for s in supporting:
            print(f"    - {s['name']} (ID: {s['id']})")
        
        # 检查关系
        assert len(keeper.relationships) == 2
        print(f"  - 关系数量: {len(keeper.relationships)}")
        for rel in keeper.relationships:
            char1 = keeper._get_character_name(rel['character1'])
            char2 = keeper._get_character_name(rel['character2'])
            print(f"    - {char1} 与 {char2}: {rel['relationship_type']}")
        
        # 测试辅助方法
        li_ming = keeper.get_character_by_id('li_ming')
        assert li_ming is not None
        assert li_ming['name'] == '李明'
        print("✓ get_character_by_id() 工作正常")
        
        li_ming_rels = keeper.get_relationships_for_character('li_ming')
        assert len(li_ming_rels) == 2
        print(f"✓ get_relationships_for_character() 工作正常 (李明有{len(li_ming_rels)}个关系)")
        
        # 测试提示词生成
        prompt = keeper._build_core_style_prompt()
        assert '李明' in prompt
        assert '张伟' in prompt
        assert '王雪' in prompt
        assert '挚友' in prompt
        assert '青梅竹马' in prompt
        print("✓ 多角色提示词生成正常")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_config_validation():
    """测试配置验证功能"""
    print("\n" + "="*60)
    print("测试3: 配置验证功能")
    print("="*60)
    
    try:
        from src.utils import validate_config
        
        # 测试旧版配置验证
        old_config = {
            'novel': {
                'protagonist': {
                    'name': '李明',
                    'personality': '内向'
                },
                'plot_arc': '剧情',
                'narrative_style': {},
                'total_chapters': 20
            },
            'openai': {
                'api_key': 'test',
                'model': 'gpt-4'
            }
        }
        
        errors = validate_config(old_config)
        if not errors:
            print("✓ 旧版配置验证通过")
        else:
            print(f"⚠ 旧版配置有{len(errors)}个警告:")
            for err in errors:
                print(f"  - {err}")
        
        # 测试新版配置验证
        new_config = {
            'novel': {
                'characters': {
                    'protagonists': [
                        {'id': 'hero', 'name': '英雄', 'personality': '勇敢'}
                    ]
                },
                'plot_arc': '剧情',
                'narrative_style': {},
                'total_chapters': 20
            },
            'openai': {
                'api_key': 'test',
                'model': 'gpt-4'
            }
        }
        
        errors = validate_config(new_config)
        if not errors:
            print("✓ 新版配置验证通过")
        else:
            print(f"⚠ 新版配置有{len(errors)}个警告:")
            for err in errors:
                print(f"  - {err}")
        
        # 测试错误配置
        bad_config = {
            'novel': {
                'characters': {
                    'protagonists': [
                        {'name': '无ID角色', 'personality': '测试'}
                    ]
                },
                'relationships': [
                    {'character1': 'nonexistent', 'character2': 'also_nonexistent'}
                ],
                'plot_arc': '剧情',
                'narrative_style': {},
                'total_chapters': 20
            },
            'openai': {
                'api_key': 'test',
                'model': 'gpt-4'
            }
        }
        
        errors = validate_config(bad_config)
        if errors:
            print(f"✓ 错误配置正确检测到 {len(errors)} 个问题:")
            for err in errors[:3]:  # 只显示前3个
                print(f"  - {err}")
        else:
            print("✗ 错误配置未被检测到")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("Novel Tomato 多角色功能测试")
    print("="*60)
    
    results = []
    
    # 测试1: 向后兼容性
    results.append(("旧版配置兼容性", test_old_config_compatibility()))
    
    # 测试2: 多角色功能
    results.append(("新版多角色配置", test_new_multi_character_config()))
    
    # 测试3: 配置验证
    results.append(("配置验证功能", test_config_validation()))
    
    # 总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{status}: {name}")
    
    print("\n" + "="*60)
    if passed == total:
        print(f"✓ 所有测试通过 ({passed}/{total})")
        print("\n多角色功能已成功实现！")
        print("- 旧版单主角配置向后兼容")
        print("- 新版多角色配置正常工作")
        print("- 配置验证功能完善")
        print("\n可以开始使用多角色配置生成小说了！")
        return 0
    else:
        print(f"✗ {total - passed} 个测试失败 ({passed}/{total})")
        return 1


if __name__ == '__main__':
    sys.exit(main())
