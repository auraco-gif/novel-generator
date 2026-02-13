#!/usr/bin/env python3
"""
测试脚本 - 验证项目设置是否正确
运行此脚本确保所有模块可以正确导入
"""

import sys
import os

def test_imports():
    """测试所有模块导入"""
    print("=" * 60)
    print("Novel Tomato 项目设置测试")
    print("=" * 60)
    
    errors = []
    
    # 测试依赖包
    print("\n1. 测试依赖包...")
    dependencies = ['yaml', 'openai', 'tqdm']
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"  ✓ {dep}")
        except ImportError as e:
            errors.append(f"缺少依赖: {dep}")
            print(f"  ✗ {dep} - {str(e)}")
    
    # 测试项目模块
    print("\n2. 测试项目模块...")
    try:
        from src import utils
        print("  ✓ src.utils")
    except Exception as e:
        errors.append(f"utils 模块: {str(e)}")
        print(f"  ✗ src.utils - {str(e)}")
    
    try:
        from src import style_keeper
        print("  ✓ src.style_keeper")
    except Exception as e:
        errors.append(f"style_keeper 模块: {str(e)}")
        print(f"  ✗ src.style_keeper - {str(e)}")
    
    try:
        from src import chapter_planner
        print("  ✓ src.chapter_planner")
    except Exception as e:
        errors.append(f"chapter_planner 模块: {str(e)}")
        print(f"  ✗ src.chapter_planner - {str(e)}")
    
    try:
        from src import chapter_writer
        print("  ✓ src.chapter_writer")
    except Exception as e:
        errors.append(f"chapter_writer 模块: {str(e)}")
        print(f"  ✗ src.chapter_writer - {str(e)}")
    
    # 测试文件存在性
    print("\n3. 测试配置文件...")
    files = [
        'config.yaml',
        'prompts/chapter_plan.txt',
        'prompts/chapter_write.txt',
        'README.md',
        'QUICKSTART.md',
        'requirements.txt'
    ]
    
    for file in files:
        if os.path.exists(file):
            print(f"  ✓ {file}")
        else:
            errors.append(f"缺少文件: {file}")
            print(f"  ✗ {file}")
    
    # 测试配置文件加载
    print("\n4. 测试配置加载...")
    try:
        from src.utils import load_config, validate_config
        config = load_config('config.yaml')
        validation_errors = validate_config(config)
        
        if not validation_errors:
            print("  ✓ 配置文件格式正确")
        else:
            print("  ⚠ 配置文件有以下问题:")
            for err in validation_errors:
                print(f"    - {err}")
                if "api_key" not in err.lower():  # API key 缺失是正常的
                    errors.append(err)
    except Exception as e:
        errors.append(f"配置加载失败: {str(e)}")
        print(f"  ✗ 配置加载失败 - {str(e)}")
    
    # 总结
    print("\n" + "=" * 60)
    if not errors:
        print("✓ 所有测试通过！项目设置正确。")
        print("\n下一步:")
        print("  1. 设置 OPENAI_API_KEY 环境变量")
        print("  2. 编辑 config.yaml 配置你的小说")
        print("  3. 运行: python main.py --config config.yaml")
    else:
        print(f"✗ 发现 {len(errors)} 个问题:")
        for error in errors:
            print(f"  - {error}")
        print("\n请先解决这些问题再运行主程序。")
    print("=" * 60)
    
    return len(errors) == 0


if __name__ == '__main__':
    success = test_imports()
    sys.exit(0 if success else 1)
