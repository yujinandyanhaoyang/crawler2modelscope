# -*- coding: utf-8 -*-
"""
工具函数模块
提供数据处理、清洗、导出等功能
"""

import json
import os
import re
from datetime import datetime

import pandas as pd

from config import OUTPUT_DIR


def clean_title(raw_title):
    """
    清洗标题，去除混入的作者、日期、阅读数等信息
    
    Args:
        raw_title: 原始标题字符串
        
    Returns:
        dict: 包含清洗后的标题和提取的元信息
    """
    result = {
        'title': raw_title,
        'author': '',
        'date': '',
        'views': 0,
    }
    
    if not raw_title:
        return result
    
    # 尝试提取日期 (格式: 2025.11.27 或 2025-11-27)
    date_pattern = r'(\d{4}[.-]\d{1,2}[.-]\d{1,2})'
    date_match = re.search(date_pattern, raw_title)
    if date_match:
        result['date'] = date_match.group(1)
    
    # 尝试提取阅读数 (格式: 1.7K 或 8.3K 或 纯数字)
    views_patterns = [
        r'(\d+\.?\d*)[Kk](\d*)',  # 1.7K, 8.3K20
        r'(\d{1,3}(?:,\d{3})+)',   # 1,574
        r'(?:^|[^\d])(\d{3,})(?:[^\d]|$)',  # 纯数字 >= 100
    ]
    
    for pattern in views_patterns:
        match = re.search(pattern, raw_title)
        if match:
            views_str = match.group(1)
            if 'K' in raw_title.upper() and '.' in views_str:
                # 处理 1.7K 格式
                result['views'] = int(float(views_str) * 1000)
            elif ',' in views_str:
                result['views'] = int(views_str.replace(',', ''))
            else:
                result['views'] = int(views_str)
            break
    
    # 清洗标题 - 移除日期、数字统计等
    clean = raw_title
    
    # 移除日期部分
    clean = re.sub(r'\d{4}[.-]\d{1,2}[.-]\d{1,2}', '', clean)
    
    # 移除阅读数部分 (如 8.3K20, 1.7K3)
    clean = re.sub(r'\d+\.?\d*[Kk]\d*', '', clean)
    
    # 移除末尾的纯数字
    clean = re.sub(r'\d+$', '', clean)
    
    # 清理多余空格
    clean = re.sub(r'\s+', ' ', clean).strip()
    
    result['title'] = clean
    
    return result


def load_articles(json_path=None):
    """
    加载文章列表
    
    Args:
        json_path: JSON文件路径，默认为 output/articles.json
        
    Returns:
        list: 文章列表
    """
    if json_path is None:
        json_path = os.path.join(OUTPUT_DIR, "articles.json")
    
    if not os.path.exists(json_path):
        print(f"❌ 文件不存在: {json_path}")
        return []
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data.get('articles', [])


def load_article_details(json_path=None):
    """
    加载文章详情
    
    Args:
        json_path: JSON文件路径，默认为 output/article_details.json
        
    Returns:
        list: 文章详情列表
    """
    if json_path is None:
        json_path = os.path.join(OUTPUT_DIR, "article_details.json")
    
    if not os.path.exists(json_path):
        print(f"❌ 文件不存在: {json_path}")
        return []
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data.get('articles', [])


def export_to_markdown(articles, output_dir=None):
    """
    将文章导出为Markdown文件
    
    Args:
        articles: 文章详情列表
        output_dir: 输出目录
    """
    if output_dir is None:
        output_dir = os.path.join(OUTPUT_DIR, "markdown")
    
    os.makedirs(output_dir, exist_ok=True)
    
    for article in articles:
        article_id = article.get('id', 'unknown')
        title = article.get('title', 'Untitled')
        content = article.get('content', '')
        author = article.get('author', '')
        date = article.get('publish_date', '')
        url = article.get('url', '')
        
        # 清理文件名中的非法字符
        safe_title = re.sub(r'[<>:"/\\|?*]', '', title)[:50]
        filename = f"{article_id}_{safe_title}.md"
        
        # 构建Markdown内容
        md_content = f"""# {title}

> **作者**: {author}  
> **发布日期**: {date}  
> **原文链接**: [{url}]({url})

---

{content}

---

*爬取时间: {article.get('crawl_time', '')}*
"""
        
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(md_content)
    
    print(f"✅ 已导出 {len(articles)} 篇文章到 {output_dir}")


def export_to_excel(articles, output_path=None):
    """
    将文章导出为Excel文件
    
    Args:
        articles: 文章详情列表
        output_path: 输出文件路径
    """
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, "articles_export.xlsx")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # 准备数据
    data = []
    for article in articles:
        data.append({
            'ID': article.get('id', ''),
            '标题': article.get('title', ''),
            '作者': article.get('author', ''),
            '发布日期': article.get('publish_date', ''),
            'URL': article.get('url', ''),
            '阅读数': article.get('stats', {}).get('views', 0),
            '点赞数': article.get('stats', {}).get('likes', 0),
            '标签': ', '.join(article.get('tags', [])),
            '内容长度': len(article.get('content', '')),
            '内容摘要': article.get('content', '')[:200] + '...' if len(article.get('content', '')) > 200 else article.get('content', ''),
            '爬取时间': article.get('crawl_time', ''),
        })
    
    df = pd.DataFrame(data)
    df.to_excel(output_path, index=False, engine='openpyxl')
    
    print(f"✅ 已导出到 {output_path}")


def filter_learn_articles(articles):
    """
    过滤出研习社文章 (排除studios等)
    
    Args:
        articles: 文章列表
        
    Returns:
        list: 过滤后的文章列表
    """
    return [
        a for a in articles 
        if '/learn/' in a.get('url', '') and 'studios' not in a.get('url', '')
    ]


def get_article_stats(articles):
    """
    获取文章统计信息
    
    Args:
        articles: 文章详情列表
        
    Returns:
        dict: 统计信息
    """
    total = len(articles)
    total_content_length = sum(len(a.get('content', '')) for a in articles)
    total_views = sum(a.get('stats', {}).get('views', 0) for a in articles)
    
    # 按作者统计
    authors = {}
    for a in articles:
        author = a.get('author', '未知')
        if author:
            authors[author] = authors.get(author, 0) + 1
    
    # 按日期统计
    dates = {}
    for a in articles:
        date = a.get('publish_date', '')
        if date:
            # 提取年月
            match = re.search(r'(\d{4})[.-](\d{1,2})', date)
            if match:
                year_month = f"{match.group(1)}-{match.group(2).zfill(2)}"
                dates[year_month] = dates.get(year_month, 0) + 1
    
    return {
        'total_articles': total,
        'total_content_length': total_content_length,
        'avg_content_length': total_content_length // total if total > 0 else 0,
        'total_views': total_views,
        'authors': dict(sorted(authors.items(), key=lambda x: x[1], reverse=True)),
        'by_month': dict(sorted(dates.items())),
    }


def print_stats(stats):
    """打印统计信息"""
    print("\n" + "=" * 60)
    print("📊 文章统计信息")
    print("=" * 60)
    print(f"总文章数: {stats['total_articles']}")
    print(f"总内容长度: {stats['total_content_length']:,} 字符")
    print(f"平均内容长度: {stats['avg_content_length']:,} 字符")
    print(f"总阅读数: {stats['total_views']:,}")
    
    print("\n📝 作者分布 (Top 10):")
    for author, count in list(stats['authors'].items())[:10]:
        print(f"  {author}: {count} 篇")
    
    print("\n📅 月度分布:")
    for month, count in stats['by_month'].items():
        print(f"  {month}: {count} 篇")
    
    print("=" * 60)


if __name__ == "__main__":
    # 测试工具函数
    print("测试标题清洗功能:")
    test_titles = [
        "一站式学习指南：解锁研习社课程体系魔搭社区编辑部1,5741",
        "魔搭平台免费资源list一文介绍魔搭平台上好用的、免费的资源魔搭社区编辑部2025.10.308.3K20",
        "招人啦！魔搭社区技术&开发者运营实习生招聘启动🔊魔搭社区实习生招聘启动啦！一起玩转AI开发者社区❗️魔搭社区编辑部2025.11.271.7K3",
    ]
    
    for title in test_titles:
        result = clean_title(title)
        print(f"\n原始: {title}")
        print(f"清洗: {result['title']}")
        print(f"日期: {result['date']}, 阅读数: {result['views']}")

