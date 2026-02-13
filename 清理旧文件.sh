#!/bin/bash
# 清理旧的小说生成文件脚本

echo "🧹 开始清理旧文件..."
echo ""

# 清理旧的章卡合并文件
if [ -f "output/chapter_cards/all_chapters.json" ]; then
    echo "✓ 删除旧的章卡合并文件: all_chapters.json"
    rm output/chapter_cards/all_chapters.json
fi

# 清理旧的章节内容
if ls output/chapters/第*.md 1> /dev/null 2>&1; then
    echo "✓ 删除旧的章节内容文件"
    rm output/chapters/第*.md
fi

# 清理章节摘要
if [ -f "output/chapters/chapter_summaries.json" ]; then
    echo "✓ 删除旧的章节摘要文件"
    rm output/chapters/chapter_summaries.json
fi

echo ""
echo "✅ 清理完成！现在可以重新生成小说了。"
echo ""
echo "建议执行："
echo "  python3 main.py --config config_shesi_mama.yaml --start 1 --end 10"
