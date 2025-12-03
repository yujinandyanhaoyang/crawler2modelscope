# -*- coding: utf-8 -*-
"""
魔搭社区文章分类器
对 output/markdown 中的 .md 文件进行分类

分类类别：
- 模型使用：模型选择、参数配置、使用方法等
- 技术问题：代码调试、环境配置、性能优化等
- 平台功能：社区功能、工具使用、资源获取等
- 项目指导：开发建议、最佳实践、案例推荐等
"""

import os
import re
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional

import yaml


# ==================== 配置 ====================

# 输入输出路径
MARKDOWN_DIR = "output/markdown"
CLASSIFIED_DIR = "output/classified"
RESULT_FILE = "output/classification_result.json"

# 分类定义
CATEGORIES = {
    "模型使用": {
        "description": "模型选择、参数配置、使用方法等",
        "keywords": [
            # 模型相关
            "模型", "model", "参数", "parameter", "配置", "config",
            "推理", "inference", "调用", "api", "接口",
            "Qwen", "DeepSeek", "GLM", "FLUX", "Transformer",
            "文生图", "图生图", "文生视频", "多模态",
            "tokenizer", "embedding", "LoRA", "微调", "fine-tune",
            "预训练", "pretrain", "checkpoint", "权重",
            "prompt", "提示词", "生成", "generation",
            # 使用方式
            "使用方法", "快速开始", "使用教程", "使用 transformers",
            "模型推理", "模型链接", "体验方式", "调用代码",
        ],
        "patterns": [
            r"模型.*推荐",
            r"如何.*使用.*模型",
            r"模型.*部署",
            r"API.*调用",
            r".*模型.*参数",
        ]
    },
    "技术问题": {
        "description": "代码调试、环境配置、性能优化等",
        "keywords": [
            # 代码相关
            "代码", "code", "调试", "debug", "错误", "error", "bug",
            "异常", "exception", "报错", "失败",
            # 环境相关
            "环境", "environment", "安装", "install", "依赖", "dependency",
            "pip", "conda", "python", "cuda", "gpu", "cpu",
            "版本", "version", "兼容", "compatible",
            # 性能相关
            "性能", "performance", "优化", "optimize", "加速", "accelerate",
            "内存", "memory", "显存", "VRAM", "速度", "延迟", "latency",
            # 技术术语
            "算法", "algorithm", "架构", "architecture",
        ],
        "patterns": [
            r"如何.*解决",
            r".*问题.*处理",
            r"性能.*优化",
            r"环境.*配置",
        ]
    },
    "平台功能": {
        "description": "社区功能、工具使用、资源获取等",
        "keywords": [
            # 平台相关
            "平台", "社区", "community", "魔搭", "ModelScope",
            "创空间", "studio", "notebook", "工作台",
            # 功能相关
            "功能", "feature", "工具", "tool", "资源", "resource",
            "数据集", "dataset", "下载", "download", "上传", "upload",
            "免费", "free", "算力", "GPU资源", "xGPU",
            # 资源获取
            "模型库", "数据集库", "MCP", "AIGC专区",
            "API Inference", "体验", "在线",
        ],
        "patterns": [
            r"魔搭.*功能",
            r"社区.*资源",
            r"免费.*使用",
            r"平台.*介绍",
        ]
    },
    "项目指导": {
        "description": "开发建议、最佳实践、案例推荐等",
        "keywords": [
            # 指导相关
            "指南", "guide", "教程", "tutorial", "入门", "introduction",
            "案例", "case", "示例", "example", "实践", "practice",
            "最佳实践", "best practice", "建议", "suggestion",
            # 项目相关
            "项目", "project", "开发", "develop", "构建", "build",
            "设计", "design", "架构", "实现", "implementation",
            # 比赛/活动相关
            "比赛", "竞赛", "挑战赛", "活动", "课程", "研习",
            "招聘", "嘉年华", "回顾", "发布",
        ],
        "patterns": [
            r".*入门.*指南",
            r"如何.*开发",
            r".*最佳实践",
            r"项目.*实战",
            r"比赛.*报名",
            r"活动.*回顾",
        ]
    }
}


# ==================== 核心函数 ====================

def parse_markdown_frontmatter(content: str) -> Tuple[Dict, str]:
    """
    解析 Markdown 文件的 YAML frontmatter 和正文
    
    Args:
        content: Markdown 文件内容
        
    Returns:
        (frontmatter_dict, body_text)
    """
    frontmatter = {}
    body = content
    
    # 匹配 YAML frontmatter
    pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
    match = re.match(pattern, content, re.DOTALL)
    
    if match:
        try:
            frontmatter = yaml.safe_load(match.group(1)) or {}
        except yaml.YAMLError:
            frontmatter = {}
        body = match.group(2)
    
    return frontmatter, body


def calculate_category_score(text: str, category_config: Dict) -> float:
    """
    计算文本与某个分类的匹配分数
    
    Args:
        text: 要分析的文本（小写化后的）
        category_config: 分类配置（包含keywords和patterns）
        
    Returns:
        匹配分数
    """
    score = 0.0
    text_lower = text.lower()
    
    # 关键词匹配
    for keyword in category_config["keywords"]:
        keyword_lower = keyword.lower()
        # 统计关键词出现次数，但设置上限防止某个关键词过度影响
        count = min(text_lower.count(keyword_lower), 5)
        score += count * 1.0
    
    # 正则模式匹配（更高权重）
    for pattern in category_config.get("patterns", []):
        if re.search(pattern, text, re.IGNORECASE):
            score += 3.0
    
    return score


def classify_article(filepath: str) -> Dict:
    """
    对单篇文章进行分类
    
    Args:
        filepath: Markdown 文件路径
        
    Returns:
        分类结果字典
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    frontmatter, body = parse_markdown_frontmatter(content)
    
    # 获取标题（优先从frontmatter获取）
    title = frontmatter.get("title", "")
    if not title:
        # 尝试从正文第一个标题获取
        title_match = re.search(r'^#\s+(.+)$', body, re.MULTILINE)
        if title_match:
            title = title_match.group(1)
    
    # 组合用于分类的文本（标题权重更高，所以重复3次）
    classification_text = f"{title} {title} {title} {body}"
    
    # 计算各分类得分
    scores = {}
    for category, config in CATEGORIES.items():
        scores[category] = calculate_category_score(classification_text, config)
    
    # 选择得分最高的分类
    best_category = max(scores, key=scores.get)
    max_score = scores[best_category]
    
    # 如果最高分太低，标记为"未分类"
    if max_score < 2.0:
        best_category = "未分类"
    
    return {
        "filepath": filepath,
        "filename": os.path.basename(filepath),
        "title": title,
        "article_id": frontmatter.get("id", ""),
        "author": frontmatter.get("author", ""),
        "date": frontmatter.get("date", ""),
        "url": frontmatter.get("url", ""),
        "category": best_category,
        "scores": scores,
        "confidence": max_score,
    }


def classify_all_articles(input_dir: str = MARKDOWN_DIR) -> List[Dict]:
    """
    对目录中所有 Markdown 文件进行分类
    
    Args:
        input_dir: 输入目录路径
        
    Returns:
        所有文章的分类结果列表
    """
    results = []
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"❌ 输入目录不存在: {input_dir}")
        return results
    
    md_files = list(input_path.glob("*.md"))
    
    if not md_files:
        print(f"⚠️ 目录中没有找到 .md 文件: {input_dir}")
        return results
    
    print(f"\n📂 正在分类 {len(md_files)} 篇文章...\n")
    
    for md_file in md_files:
        try:
            result = classify_article(str(md_file))
            results.append(result)
            print(f"  ✅ [{result['category']}] {result['title'][:40]}...")
        except Exception as e:
            print(f"  ❌ 处理失败: {md_file.name} - {e}")
    
    return results


def organize_files(results: List[Dict], output_dir: str = CLASSIFIED_DIR, copy_mode: bool = True):
    """
    根据分类结果整理文件到对应目录
    
    Args:
        results: 分类结果列表
        output_dir: 输出目录
        copy_mode: True 复制文件, False 移动文件
    """
    output_path = Path(output_dir)
    
    # 创建分类目录
    for category in list(CATEGORIES.keys()) + ["未分类"]:
        category_dir = output_path / category
        category_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n📁 正在整理文件到 {output_dir}...\n")
    
    for result in results:
        src = Path(result["filepath"])
        dst_dir = output_path / result["category"]
        dst = dst_dir / src.name
        
        try:
            if copy_mode:
                shutil.copy2(src, dst)
            else:
                shutil.move(src, dst)
            print(f"  📄 {src.name} → {result['category']}/")
        except Exception as e:
            print(f"  ❌ 文件操作失败: {src.name} - {e}")


def save_results(results: List[Dict], output_file: str = RESULT_FILE):
    """
    保存分类结果到 JSON 文件
    
    Args:
        results: 分类结果列表
        output_file: 输出文件路径
    """
    # 统计信息
    category_counts = {}
    for result in results:
        cat = result["category"]
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    output_data = {
        "classification_time": datetime.now().isoformat(),
        "total_count": len(results),
        "category_counts": category_counts,
        "categories_definition": {
            k: v["description"] for k, v in CATEGORIES.items()
        },
        "articles": results,
    }
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 分类结果已保存到: {output_file}")


def print_summary(results: List[Dict]):
    """
    打印分类统计摘要
    
    Args:
        results: 分类结果列表
    """
    print("\n" + "=" * 60)
    print("📊 分类统计摘要")
    print("=" * 60)
    
    # 统计各分类数量
    category_counts = {}
    for result in results:
        cat = result["category"]
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    # 按数量排序显示
    sorted_cats = sorted(category_counts.items(), key=lambda x: -x[1])
    
    for category, count in sorted_cats:
        desc = CATEGORIES.get(category, {}).get("description", "")
        percentage = (count / len(results)) * 100 if results else 0
        print(f"\n📌 {category} ({count}篇, {percentage:.1f}%)")
        if desc:
            print(f"   └─ {desc}")
        
        # 显示该分类下的文章标题
        articles_in_cat = [r for r in results if r["category"] == category]
        for article in articles_in_cat[:5]:  # 最多显示5篇
            title = article["title"][:35] + "..." if len(article["title"]) > 35 else article["title"]
            print(f"      • {title}")
        if len(articles_in_cat) > 5:
            print(f"      ... 还有 {len(articles_in_cat) - 5} 篇")
    
    print("\n" + "=" * 60)
    print(f"✅ 共分类 {len(results)} 篇文章")
    print("=" * 60)


# ==================== 主函数 ====================

def main(
    input_dir: str = MARKDOWN_DIR,
    output_dir: str = CLASSIFIED_DIR,
    result_file: str = RESULT_FILE,
    organize: bool = True,
    copy_mode: bool = True,
):
    """
    主函数：执行文章分类流程
    
    Args:
        input_dir: 输入目录（包含待分类的 .md 文件）
        output_dir: 输出目录（整理后的分类目录）
        result_file: 分类结果 JSON 文件路径
        organize: 是否整理文件到分类目录
        copy_mode: True 复制文件, False 移动文件
    """
    print("=" * 60)
    print("🏷️  魔搭社区文章分类器")
    print("=" * 60)
    print("\n📋 分类类别：")
    for cat, config in CATEGORIES.items():
        print(f"   • {cat}: {config['description']}")
    
    # 1. 分类所有文章
    results = classify_all_articles(input_dir)
    
    if not results:
        print("\n⚠️ 没有文章被分类")
        return
    
    # 2. 整理文件到分类目录
    if organize:
        organize_files(results, output_dir, copy_mode)
    
    # 3. 保存分类结果
    save_results(results, result_file)
    
    # 4. 打印摘要
    print_summary(results)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="魔搭社区文章分类器")
    parser.add_argument(
        "-i", "--input",
        default=MARKDOWN_DIR,
        help=f"输入目录路径 (默认: {MARKDOWN_DIR})"
    )
    parser.add_argument(
        "-o", "--output",
        default=CLASSIFIED_DIR,
        help=f"输出目录路径 (默认: {CLASSIFIED_DIR})"
    )
    parser.add_argument(
        "--no-organize",
        action="store_true",
        help="不整理文件到分类目录，仅输出分类结果"
    )
    parser.add_argument(
        "--move",
        action="store_true",
        help="移动文件而非复制（默认复制）"
    )
    
    args = parser.parse_args()
    
    main(
        input_dir=args.input,
        output_dir=args.output,
        organize=not args.no_organize,
        copy_mode=not args.move,
    )

