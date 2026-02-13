#!/usr/bin/env python3
"""
小说自动生成系统 - 主入口脚本

用法:
    python main.py --config config.yaml                    # 完整流程
    python main.py --config config.yaml --cards-only       # 仅生成章卡
    python main.py --config config.yaml --write-only       # 仅生成内容
    python main.py --config config.yaml --chapters 1,2,5   # 生成指定章节
"""

import argparse
import sys
import os
import time
from datetime import datetime

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils import (load_config, validate_config, OpenAIClient, 
                       print_summary, ensure_dir)
from src.style_keeper import StyleKeeper
from src.chapter_planner import generate_and_save_cards
from src.chapter_writer import ChapterWriter


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='小说自动生成系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 完整流程（生成章卡和内容）
  python main.py --config config.yaml
  
  # 仅生成章卡
  python main.py --config config.yaml --cards-only
  
  # 从章卡生成内容
  python main.py --config config.yaml --write-only
  
  # 生成指定章节
  python main.py --config config.yaml --chapters 1,2,5
  
  # 生成章节范围
  python main.py --config config.yaml --start 1 --end 10
        """
    )
    
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='config.yaml',
        help='配置文件路径 (默认: config.yaml)'
    )
    
    parser.add_argument(
        '--cards-only',
        action='store_true',
        help='仅生成章卡，不生成内容'
    )
    
    parser.add_argument(
        '--write-only',
        action='store_true',
        help='仅生成内容，不生成章卡（需要章卡文件已存在）'
    )
    
    parser.add_argument(
        '--chapters',
        type=str,
        help='指定要生成的章节编号，用逗号分隔（如: 1,2,5）'
    )
    
    parser.add_argument(
        '--start',
        type=int,
        help='起始章节编号'
    )
    
    parser.add_argument(
        '--end',
        type=int,
        help='结束章节编号'
    )
    
    parser.add_argument(
        '--version', '-v',
        action='version',
        version='Novel Tomato v1.0.0'
    )
    
    return parser.parse_args()


def print_banner():
    """打印欢迎横幅"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║              🍅 Novel Tomato 小说自动生成系统 🍅              ║
║                                                               ║
║                      Version 1.0.0                            ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def validate_arguments(args):
    """验证命令行参数的有效性"""
    errors = []
    
    # 检查互斥选项
    if args.cards_only and args.write_only:
        errors.append("--cards-only 和 --write-only 不能同时使用")
    
    # 检查章节选项
    if args.chapters and (args.start or args.end):
        errors.append("--chapters 不能与 --start/--end 同时使用")
    
    if args.chapters and args.cards_only:
        errors.append("--chapters 只能在生成内容时使用，不能与 --cards-only 同时使用")
    
    return errors


def main():
    """主函数"""
    # 解析参数
    args = parse_arguments()
    
    # 打印横幅
    print_banner()
    
    # 验证参数
    arg_errors = validate_arguments(args)
    if arg_errors:
        print("✗ 参数错误:")
        for error in arg_errors:
            print(f"  - {error}")
        sys.exit(1)
    
    # 检查配置文件
    if not os.path.exists(args.config):
        print(f"✗ 配置文件不存在: {args.config}")
        sys.exit(1)
    
    # 加载配置
    print(f"加载配置文件: {args.config}")
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"✗ 加载配置文件失败: {str(e)}")
        sys.exit(1)
    
    # 验证配置
    config_errors = validate_config(config)
    if config_errors:
        print("✗ 配置文件验证失败:")
        for error in config_errors:
            print(f"  - {error}")
        sys.exit(1)
    
    print("✓ 配置验证通过\n")
    
    # 打印配置摘要
    novel_config = config['novel']
    
    # 兼容单主角和多主角配置
    if 'protagonist' in novel_config:
        # 旧版单主角
        protagonist_info = novel_config['protagonist']['name']
    else:
        # 新版多主角
        protagonists = novel_config.get('characters', {}).get('protagonists', [])
        if protagonists:
            protagonist_names = [p['name'] for p in protagonists]
            protagonist_info = "、".join(protagonist_names) + f" 等{len(protagonists)}位主角"
        else:
            protagonist_info = "未设置"
    
    print_summary("小说配置", {
        "主角": protagonist_info,
        "叙事视角": novel_config['narrative_style']['perspective'],
        "总章节数": novel_config['total_chapters'],
        "每章字数": f"约{novel_config.get('words_per_chapter', 6000)}字",
        "OpenAI模型": config['openai']['model']
    })
    
    # 初始化组件
    print("初始化系统组件...")
    try:
        # 创建OpenAI客户端
        openai_client = OpenAIClient(
            api_key=config['openai']['api_key'],
            model=config['openai']['model'],
            temperature=config['openai'].get('temperature', 0.7),
            max_retries=config['openai'].get('max_retries', 3)
        )
        
        # 创建风格管理器
        style_keeper = StyleKeeper(config)
        
        print("✓ 系统初始化完成\n")
        
    except Exception as e:
        print(f"✗ 初始化失败: {str(e)}")
        sys.exit(1)
    
    # 确保输出目录存在
    ensure_dir(config.get('output', {}).get('chapter_cards_dir', 'output/chapter_cards'))
    ensure_dir(config.get('output', {}).get('chapters_dir', 'output/chapters'))
    
    # 记录开始时间
    start_time = time.time()
    
    try:
        # 执行任务
        if args.cards_only:
            # 仅生成章卡
            print("=" * 70)
            print("任务: 生成章卡")
            print("=" * 70)
            
            # 支持章卡分批生成
            start = args.start if args.start else 1
            end = args.end if args.end else None
            generate_and_save_cards(config, style_keeper, openai_client, start, end)
            
        elif args.write_only:
            # 仅生成内容
            print("=" * 70)
            print("任务: 生成章节内容")
            print("=" * 70)
            
            writer = ChapterWriter(config, style_keeper, openai_client)
            
            if args.chapters:
                # 生成指定章节
                chapter_numbers = [int(c.strip()) for c in args.chapters.split(',')]
                writer.generate_specific_chapters(chapter_numbers)
            else:
                # 生成所有章节或指定范围
                start = args.start if args.start else 1
                end = args.end if args.end else None
                writer.generate_all_chapters(start, end)
        
        else:
            # 完整流程
            print("=" * 70)
            print("任务: 完整流程（章卡 + 内容）")
            print("=" * 70)
            
            # 步骤1: 生成章卡
            print("\n【步骤 1/2】生成章卡")
            print("-" * 70)
            
            # 支持章卡分批生成
            start = args.start if args.start else 1
            end = args.end if args.end else None
            generate_and_save_cards(config, style_keeper, openai_client, start, end)
            
            # 步骤2: 生成内容
            print("\n【步骤 2/2】生成章节内容")
            print("-" * 70)
            
            writer = ChapterWriter(config, style_keeper, openai_client)
            
            if args.chapters:
                chapter_numbers = [int(c.strip()) for c in args.chapters.split(',')]
                writer.generate_specific_chapters(chapter_numbers)
            else:
                start = args.start if args.start else 1
                end = args.end if args.end else None
                writer.generate_all_chapters(start, end)
        
        # 计算耗时
        elapsed_time = time.time() - start_time
        hours = int(elapsed_time // 3600)
        minutes = int((elapsed_time % 3600) // 60)
        seconds = int(elapsed_time % 60)
        
        # 打印完成信息
        print("\n" + "=" * 70)
        print("🎉 任务完成！")
        print("=" * 70)
        print(f"耗时: {hours}小时 {minutes}分钟 {seconds}秒")
        print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 打印输出位置
        output_info = {
            "章卡位置": config.get('output', {}).get('chapter_cards_dir', 'output/chapter_cards'),
            "章节位置": config.get('output', {}).get('chapters_dir', 'output/chapters')
        }
        print_summary("输出文件", output_info)
        
        print("感谢使用 Novel Tomato！祝您创作愉快！🍅\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠ 用户中断操作")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n\n✗ 执行过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
