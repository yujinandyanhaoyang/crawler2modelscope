# -*- coding: utf-8 -*-
"""
魔搭社区爬虫主程序
整合所有模块，完成完整的爬取流程：

1. 访问魔搭平台研习社页面
2. 获取最新文章列表
3. 访问文章详情页
4. 以 Markdown 格式保存到本地
5. (可选) 对文章进行分类

仅供学术研究使用
"""

import os
import json
import asyncio
import argparse
from datetime import datetime

from config import OUTPUT_DIR, LEARN_URL


async def run_full_pipeline(
    headless: bool = True,
    max_articles: int = None,
    save_html: bool = True,
    classify: bool = True,
    skip_crawl_list: bool = False,
    skip_crawl_detail: bool = False,
):
    """
    运行完整的爬取流程
    
    Args:
        headless: 是否使用无头模式（False可以看到浏览器操作）
        max_articles: 最大爬取文章数量（None表示全部）
        save_html: 是否保存原始HTML文件
        classify: 是否在最后进行文章分类
        skip_crawl_list: 跳过爬取文章列表（使用已有的articles.json）
        skip_crawl_detail: 跳过爬取文章详情（使用已有的article_details.json）
    """
    print("=" * 70)
    print("🚀 魔搭社区爬虫 - 完整流程")
    print("=" * 70)
    print("\n⚠️  注意事项:")
    print("   1. 本爬虫仅供学术研究使用")
    print("   2. 请遵守网站的使用条款")
    print("   3. 请勿将爬取的数据用于商业用途")
    print("=" * 70)
    
    print(f"\n📋 运行配置:")
    print(f"   • 无头模式: {headless}")
    print(f"   • 最大文章数: {max_articles if max_articles else '全部'}")
    print(f"   • 保存HTML: {save_html}")
    print(f"   • 文章分类: {classify}")
    print(f"   • 跳过列表爬取: {skip_crawl_list}")
    print(f"   • 跳过详情爬取: {skip_crawl_detail}")
    
    articles_json = os.path.join(OUTPUT_DIR, "articles.json")
    details_json = os.path.join(OUTPUT_DIR, "article_details.json")
    
    # ==================== 阶段1: 爬取文章列表 ====================
    if not skip_crawl_list:
        print("\n")
        print("=" * 70)
        print("📋 阶段 1/4: 爬取文章列表")
        print("=" * 70)
        
        from crawler import ModelScopeCrawler
        
        crawler = ModelScopeCrawler(headless=headless)
        
        try:
            articles = await crawler.crawl_all_articles(
                fetch_details=False,
                max_articles=max_articles,
            )
            
            if articles:
                crawler.save_to_json()
                crawler.save_to_csv()
                print(f"\n✅ 阶段1完成: 获取到 {len(articles)} 篇文章")
            else:
                print("\n❌ 未获取到文章列表，流程终止")
                return
        except Exception as e:
            print(f"\n❌ 爬取文章列表失败: {e}")
            return
    else:
        print("\n")
        print("=" * 70)
        print("📋 阶段 1/4: 跳过（使用已有的文章列表）")
        print("=" * 70)
        
        if not os.path.exists(articles_json):
            print(f"❌ 文件不存在: {articles_json}")
            print("请先运行完整流程获取文章列表")
            return
        
        with open(articles_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"✅ 已加载 {data.get('total_count', 0)} 篇文章")
    
    # ==================== 阶段2: 爬取文章详情 ====================
    if not skip_crawl_detail:
        print("\n")
        print("=" * 70)
        print("📖 阶段 2/4: 爬取文章详情")
        print("=" * 70)
        
        from detail_crawler import ArticleDetailCrawler
        
        detail_crawler = ArticleDetailCrawler(headless=headless)
        
        try:
            results = await detail_crawler.crawl_articles_from_json(
                articles_json,
                save_html=save_html,
                max_articles=max_articles,
            )
            
            if results:
                detail_crawler.save_results(results)
                print(f"\n✅ 阶段2完成: 爬取了 {len(results)} 篇文章详情")
            else:
                print("\n❌ 未获取到文章详情，流程终止")
                return
        except Exception as e:
            print(f"\n❌ 爬取文章详情失败: {e}")
            return
    else:
        print("\n")
        print("=" * 70)
        print("📖 阶段 2/4: 跳过（使用已有的文章详情）")
        print("=" * 70)
        
        if not os.path.exists(details_json):
            print(f"❌ 文件不存在: {details_json}")
            print("请先运行完整流程获取文章详情")
            return
        
        with open(details_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        results = data.get('articles', [])
        print(f"✅ 已加载 {len(results)} 篇文章详情")
    
    # ==================== 阶段3: 转换为 Markdown ====================
    print("\n")
    print("=" * 70)
    print("📝 阶段 3/4: 转换为 Markdown")
    print("=" * 70)
    
    from html_to_markdown import batch_convert_to_markdown
    
    # 如果跳过了详情爬取，需要从文件加载
    if skip_crawl_detail:
        with open(details_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        results = data.get('articles', [])
    
    md_files = batch_convert_to_markdown(results)
    print(f"\n✅ 阶段3完成: 转换了 {len(md_files)} 篇文章为 Markdown")
    
    # ==================== 阶段4: 文章分类 ====================
    if classify:
        print("\n")
        print("=" * 70)
        print("🏷️  阶段 4/4: 文章分类")
        print("=" * 70)
        
        from classify_articles import classify_all_articles, organize_files, save_results, print_summary
        
        # 分类
        classification_results = classify_all_articles()
        
        if classification_results:
            # 整理文件到分类目录
            organize_files(classification_results, copy_mode=True)
            
            # 保存分类结果
            save_results(classification_results)
            
            # 打印摘要
            print_summary(classification_results)
        else:
            print("⚠️ 没有文章被分类")
    else:
        print("\n")
        print("=" * 70)
        print("🏷️  阶段 4/4: 跳过分类")
        print("=" * 70)
    
    # ==================== 完成 ====================
    print("\n")
    print("=" * 70)
    print("🎉 全部流程完成！")
    print("=" * 70)
    print(f"\n📁 输出目录: {os.path.abspath(OUTPUT_DIR)}")
    print(f"   ├── articles.json         # 文章列表")
    print(f"   ├── articles.csv")
    print(f"   ├── article_details.json  # 文章详情")
    print(f"   ├── article_details.csv")
    print(f"   ├── html/                  # 原始HTML文件")
    print(f"   ├── markdown/              # Markdown文件")
    if classify:
        print(f"   ├── classified/           # 分类后的文件")
        print(f"   │   ├── 模型使用/")
        print(f"   │   ├── 技术问题/")
        print(f"   │   ├── 平台功能/")
        print(f"   │   └── 项目指导/")
        print(f"   └── classification_result.json")
    print("=" * 70)


async def quick_update(headless: bool = True, max_articles: int = 10):
    """
    快速更新：仅爬取最新的几篇文章
    
    Args:
        headless: 是否使用无头模式
        max_articles: 爬取文章数量
    """
    print("=" * 70)
    print("⚡ 快速更新模式")
    print("=" * 70)
    
    await run_full_pipeline(
        headless=headless,
        max_articles=max_articles,
        save_html=True,
        classify=True,
    )


async def convert_only():
    """
    仅转换：将已有的HTML转换为Markdown并分类
    """
    print("=" * 70)
    print("📝 仅转换模式（使用已有数据）")
    print("=" * 70)
    
    await run_full_pipeline(
        skip_crawl_list=True,
        skip_crawl_detail=True,
        classify=True,
    )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="魔搭社区爬虫 - 爬取研习社文章并转换为Markdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 完整流程（爬取所有文章）
  python main.py

  # 快速更新（仅爬取最新10篇）
  python main.py --quick

  # 爬取指定数量的文章
  python main.py -n 20

  # 显示浏览器操作（调试用）
  python main.py --no-headless -n 5

  # 仅转换（使用已有数据）
  python main.py --convert-only

  # 不进行分类
  python main.py --no-classify
        """
    )
    
    parser.add_argument(
        "-n", "--max-articles",
        type=int,
        default=None,
        help="最大爬取文章数量（默认：全部）"
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="显示浏览器窗口（默认：无头模式）"
    )
    parser.add_argument(
        "--no-html",
        action="store_true",
        help="不保存原始HTML文件"
    )
    parser.add_argument(
        "--no-classify",
        action="store_true",
        help="不进行文章分类"
    )
    parser.add_argument(
        "--quick", "-q",
        action="store_true",
        help="快速更新模式（仅爬取最新10篇文章）"
    )
    parser.add_argument(
        "--convert-only",
        action="store_true",
        help="仅转换模式（使用已有的article_details.json）"
    )
    parser.add_argument(
        "--skip-list",
        action="store_true",
        help="跳过爬取文章列表（使用已有的articles.json）"
    )
    parser.add_argument(
        "--skip-detail",
        action="store_true",
        help="跳过爬取文章详情（使用已有的article_details.json）"
    )
    
    args = parser.parse_args()
    
    # 快速更新模式
    if args.quick:
        asyncio.run(quick_update(
            headless=not args.no_headless,
            max_articles=10,
        ))
        return
    
    # 仅转换模式
    if args.convert_only:
        asyncio.run(convert_only())
        return
    
    # 完整流程
    asyncio.run(run_full_pipeline(
        headless=not args.no_headless,
        max_articles=args.max_articles,
        save_html=not args.no_html,
        classify=not args.no_classify,
        skip_crawl_list=args.skip_list,
        skip_crawl_detail=args.skip_detail,
    ))


if __name__ == "__main__":
    main()

