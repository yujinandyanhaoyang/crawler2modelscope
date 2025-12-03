# -*- coding: utf-8 -*-
"""
魔搭研习社文章详情爬虫
用于爬取文章的完整内容
使用 Playwright 处理动态加载页面
仅供学术研究使用
"""

import json
import os
import asyncio
import re
from datetime import datetime
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup
from tqdm import tqdm

from config import (
    BASE_URL,
    REQUEST_DELAY,
    TIMEOUT,
    OUTPUT_DIR,
)
from html_to_markdown import convert_article_to_markdown, batch_convert_to_markdown


class ArticleDetailCrawler:
    """文章详情爬虫类"""

    def __init__(self, headless=True):
        """
        初始化爬虫
        
        Args:
            headless: 是否使用无头模式
        """
        self.headless = headless
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None

    async def init_browser(self):
        """初始化浏览器"""
        from playwright.async_api import async_playwright
        
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
            ]
        )
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='zh-CN',
        )
        self.page = await self.context.new_page()
        self.page.set_default_timeout(TIMEOUT * 1000)
        
        print("✅ 浏览器初始化完成")

    async def close_browser(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        print("✅ 浏览器已关闭")

    async def wait_for_content(self):
        """等待页面内容加载完成"""
        try:
            await self.page.wait_for_load_state('networkidle', timeout=15000)
        except Exception:
            pass
        await asyncio.sleep(2)

    async def scroll_page(self):
        """滚动页面加载完整内容"""
        for _ in range(3):
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)

    async def fetch_article_detail(self, url, save_html=False):
        """
        获取单篇文章的详细内容
        
        Args:
            url: 文章URL
            save_html: 是否保存原始HTML
            
        Returns:
            dict: 文章详情
        """
        try:
            print(f"  📖 正在获取: {url}")
            await self.page.goto(url)
            await self.wait_for_content()
            await self.scroll_page()
            
            # 获取页面HTML
            html_content = await self.page.content()
            soup = BeautifulSoup(html_content, "lxml")
            
            # 提取文章ID
            article_id = url.split('/')[-1].split('?')[0]
            
            # 保存HTML用于调试
            if save_html:
                html_dir = os.path.join(OUTPUT_DIR, "html")
                os.makedirs(html_dir, exist_ok=True)
                html_path = os.path.join(html_dir, f"article_{article_id}.html")
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(html_content)
            
            # ============ 提取文章信息 ============
            
            # 1. 提取标题
            title = await self._extract_title(soup)
            
            # 2. 提取作者信息
            author = await self._extract_author(soup)
            
            # 3. 提取发布日期
            publish_date = await self._extract_date(soup)
            
            # 4. 提取文章内容 (Markdown/HTML)
            content, content_html = await self._extract_content(soup)
            
            # 5. 提取阅读数/点赞数等统计信息
            stats = await self._extract_stats(soup)
            
            # 6. 提取标签/分类
            tags = await self._extract_tags(soup)
            
            # 7. 提取封面图片
            cover_image = await self._extract_cover_image(soup)
            
            # 8. 使用JavaScript提取更多数据
            js_data = await self._extract_via_js()
            
            article_detail = {
                'id': article_id,
                'url': url,
                'title': title,
                'author': author,
                'publish_date': publish_date,
                'content': content,
                'content_html': content_html,
                'stats': stats,
                'tags': tags,
                'cover_image': cover_image,
                'js_data': js_data,
                'crawl_time': datetime.now().isoformat(),
            }
            
            return article_detail
            
        except Exception as e:
            print(f"  ❌ 获取文章详情失败: {e}")
            return {
                'url': url,
                'error': str(e),
                'crawl_time': datetime.now().isoformat(),
            }

    async def _extract_title(self, soup):
        """提取标题"""
        title = ""
        
        # 尝试多种选择器
        selectors = [
            'h1',
            '[class*="title"]',
            '[class*="Title"]',
            'meta[property="og:title"]',
        ]
        
        for selector in selectors:
            if selector.startswith('meta'):
                elem = soup.select_one(selector)
                if elem:
                    title = elem.get('content', '')
            else:
                elem = soup.select_one(selector)
                if elem:
                    title = elem.get_text(strip=True)
            
            if title and len(title) > 2:
                break
        
        return title

    async def _extract_author(self, soup):
        """提取作者信息"""
        author = ""
        
        selectors = [
            '[class*="author"]',
            '[class*="Author"]',
            '[class*="user"]',
            '[class*="creator"]',
            '[class*="nickname"]',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                author = elem.get_text(strip=True)
                if author and len(author) > 1:
                    break
        
        return author

    async def _extract_date(self, soup):
        """提取发布日期"""
        date = ""
        
        selectors = [
            '[class*="date"]',
            '[class*="time"]',
            '[class*="Date"]',
            '[class*="Time"]',
            'time',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                date = elem.get_text(strip=True)
                # 尝试获取datetime属性
                if elem.get('datetime'):
                    date = elem.get('datetime')
                if date:
                    break
        
        # 尝试从文本中提取日期格式
        if not date:
            date_pattern = r'\d{4}[-./]\d{1,2}[-./]\d{1,2}'
            text = soup.get_text()
            match = re.search(date_pattern, text)
            if match:
                date = match.group()
        
        return date

    async def _extract_content(self, soup):
        """提取文章内容"""
        content = ""
        content_html = ""
        
        # 常见的内容容器选择器
        selectors = [
            '[class*="markdown"]',
            '[class*="Markdown"]',
            '[class*="article-content"]',
            '[class*="articleContent"]',
            '[class*="content"]',
            '[class*="Content"]',
            '.prose',
            'article',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                content_html = str(elem)
                content = elem.get_text(separator='\n', strip=True)
                if len(content) > 100:  # 确保内容足够长
                    break
        
        return content, content_html

    async def _extract_stats(self, soup):
        """提取统计信息"""
        stats = {
            'views': 0,
            'likes': 0,
            'comments': 0,
        }
        
        # 尝试提取阅读数
        view_patterns = [
            r'(\d+(?:,\d+)*)\s*(?:阅读|浏览|views?|reads?)',
            r'(?:阅读|浏览)\s*(\d+(?:,\d+)*)',
        ]
        
        text = soup.get_text()
        for pattern in view_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                stats['views'] = int(match.group(1).replace(',', ''))
                break
        
        # 尝试提取点赞数
        like_patterns = [
            r'(\d+(?:,\d+)*)\s*(?:点赞|喜欢|likes?)',
            r'(?:点赞|喜欢)\s*(\d+(?:,\d+)*)',
        ]
        
        for pattern in like_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                stats['likes'] = int(match.group(1).replace(',', ''))
                break
        
        return stats

    async def _extract_tags(self, soup):
        """提取标签"""
        tags = []
        
        selectors = [
            '[class*="tag"]',
            '[class*="Tag"]',
            '[class*="label"]',
            '[class*="category"]',
        ]
        
        for selector in selectors:
            elems = soup.select(selector)
            for elem in elems:
                tag = elem.get_text(strip=True)
                if tag and len(tag) < 20 and tag not in tags:
                    tags.append(tag)
        
        return tags

    async def _extract_cover_image(self, soup):
        """提取封面图片"""
        cover = ""
        
        # 尝试从meta标签获取
        og_image = soup.select_one('meta[property="og:image"]')
        if og_image:
            cover = og_image.get('content', '')
        
        # 尝试从文章中获取第一张图片
        if not cover:
            img = soup.select_one('article img, [class*="content"] img')
            if img:
                cover = img.get('src', '')
        
        return cover

    async def _extract_via_js(self):
        """通过JavaScript提取页面数据"""
        try:
            js_data = await self.page.evaluate('''() => {
                const data = {};
                
                // 尝试获取页面初始状态
                if (window.__INITIAL_STATE__) {
                    data.initialState = window.__INITIAL_STATE__;
                }
                
                // 尝试获取detail_data
                if (window.__detail_data__) {
                    data.detailData = window.__detail_data__;
                }
                
                // 获取所有script标签中的JSON数据
                const scripts = document.querySelectorAll('script[type="application/json"]');
                scripts.forEach((script, i) => {
                    try {
                        data[`scriptData_${i}`] = JSON.parse(script.textContent);
                    } catch(e) {}
                });
                
                return data;
            }''')
            return js_data
        except Exception:
            return {}

    async def crawl_articles_from_json(self, json_path, save_html=False, max_articles=None, 
                                        incremental=True):
        """
        从JSON文件读取文章列表并爬取详情
        
        Args:
            json_path: articles.json文件路径
            save_html: 是否保存原始HTML
            max_articles: 最大爬取数量
            incremental: 是否启用增量模式（跳过已爬取的文章）
        """
        # 读取文章列表
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        articles = data.get('articles', [])
        
        # 过滤出研习社文章 (排除studios等)
        learn_articles = [
            a for a in articles 
            if '/learn/' in a.get('url', '') and 'studios' not in a.get('url', '')
        ]
        
        total_found = len(learn_articles)
        skipped_count = 0
        history = None
        
        # 增量模式：过滤已爬取的文章
        if incremental:
            from crawl_history import get_history_manager
            history = get_history_manager()
            
            original_count = len(learn_articles)
            learn_articles = history.filter_new_articles(learn_articles)
            skipped_count = original_count - len(learn_articles)
            
            if skipped_count > 0:
                print(f"📋 增量模式: 跳过 {skipped_count} 篇已爬取文章")
        
        if max_articles:
            learn_articles = learn_articles[:max_articles]
        
        print(f"\n📚 共有 {len(learn_articles)} 篇研习社文章待爬取 (总发现: {total_found})")
        
        if not learn_articles:
            print("✅ 没有新文章需要爬取")
            return []
        
        try:
            await self.init_browser()
            
            results = []
            for article in tqdm(learn_articles, desc="爬取文章详情"):
                url = article.get('url')
                if url:
                    detail = await self.fetch_article_detail(url, save_html=save_html)
                    results.append(detail)
                    
                    # 增量模式：实时记录已爬取的文章
                    if incremental and history and 'error' not in detail:
                        history.add_article(detail.get('id', ''), detail)
                    
                    await asyncio.sleep(REQUEST_DELAY)
            
            # 保存历史记录
            if incremental and history:
                history.save()
            
            return results
            
        finally:
            await self.close_browser()

    def save_results(self, results, filename="article_details.json"):
        """保存爬取结果"""
        output_path = os.path.join(OUTPUT_DIR, filename)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        
        output_data = {
            "crawl_time": datetime.now().isoformat(),
            "total_count": len(results),
            "articles": results,
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 详情数据已保存到: {output_path}")
        
        # 同时保存CSV (不含HTML内容)
        csv_data = []
        for article in results:
            csv_data.append({
                'id': article.get('id', ''),
                'url': article.get('url', ''),
                'title': article.get('title', ''),
                'author': article.get('author', ''),
                'publish_date': article.get('publish_date', ''),
                'content_length': len(article.get('content', '')),
                'views': article.get('stats', {}).get('views', 0),
                'likes': article.get('stats', {}).get('likes', 0),
                'tags': ', '.join(article.get('tags', [])),
                'crawl_time': article.get('crawl_time', ''),
            })
        
        csv_path = os.path.join(OUTPUT_DIR, "article_details.csv")
        df = pd.DataFrame(csv_data)
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"💾 CSV数据已保存到: {csv_path}")
        
        return output_path
    
    def save_as_markdown(self, results):
        """将结果保存为 Markdown 文件"""
        print(f"\n📝 正在转换为 Markdown...")
        md_files = batch_convert_to_markdown(results)
        print(f"✅ 已转换 {len(md_files)} 篇文章为 Markdown")
        return md_files


async def test_single_article(url="https://modelscope.cn/learn/2555"):
    """测试爬取单篇文章"""
    print("=" * 60)
    print("🧪 测试爬取单篇文章详情")
    print("=" * 60)
    
    crawler = ArticleDetailCrawler(headless=False)
    
    try:
        await crawler.init_browser()
        detail = await crawler.fetch_article_detail(url, save_html=True)
        
        # 打印结果
        print("\n" + "=" * 60)
        print("📋 文章详情:")
        print("-" * 60)
        print(f"ID: {detail.get('id')}")
        print(f"标题: {detail.get('title')}")
        print(f"作者: {detail.get('author')}")
        print(f"发布日期: {detail.get('publish_date')}")
        print(f"标签: {detail.get('tags')}")
        print(f"统计: {detail.get('stats')}")
        print(f"封面图: {detail.get('cover_image')}")
        print(f"内容长度: {len(detail.get('content', ''))} 字符")
        print("-" * 60)
        print("内容预览 (前500字):")
        print(detail.get('content', '')[:500])
        print("=" * 60)
        
        # 保存测试结果
        test_output = os.path.join(OUTPUT_DIR, "test_article_detail.json")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(test_output, "w", encoding="utf-8") as f:
            json.dump(detail, f, ensure_ascii=False, indent=2)
        print(f"\n💾 测试结果已保存到: {test_output}")
        
        # 转换为 Markdown
        md_path = convert_article_to_markdown(detail)
        print(f"📝 Markdown已保存到: {md_path}")
        
        return detail
        
    finally:
        await crawler.close_browser()


async def main():
    """主函数 - 爬取所有文章详情"""
    print("=" * 60)
    print("魔搭研习社文章详情爬虫")
    print("=" * 60)
    print("\n⚠️  注意事项:")
    print("1. 本爬虫仅供学术研究使用")
    print("2. 请遵守网站的使用条款")
    print("3. 请勿将爬取的数据用于商业用途")
    print("=" * 60)
    
    # 检查articles.json是否存在
    json_path = os.path.join(OUTPUT_DIR, "articles.json")
    if not os.path.exists(json_path):
        print(f"❌ 文件不存在: {json_path}")
        print("请先运行 crawler.py 获取文章列表")
        return
    
    crawler = ArticleDetailCrawler(headless=True)
    
    # 爬取所有文章详情
    results = await crawler.crawl_articles_from_json(
        json_path,
        save_html=True,  # 保存原始HTML
        max_articles=None,  # 设置数量限制，None表示全部
    )
    
    # 保存结果
    if results:
        crawler.save_results(results)
        
        # 转换为 Markdown
        crawler.save_as_markdown(results)
        
        # 统计成功/失败数量
        success = sum(1 for r in results if 'error' not in r)
        failed = len(results) - success
        
        print("\n" + "=" * 60)
        print(f"✅ 爬取完成!")
        print(f"   成功: {success} 篇")
        print(f"   失败: {failed} 篇")
        print(f"   Markdown文件保存在: {os.path.join(OUTPUT_DIR, 'markdown')}")
        print("=" * 60)


def run_test():
    """运行单篇文章测试"""
    asyncio.run(test_single_article())


def run():
    """运行完整爬取"""
    asyncio.run(main())


if __name__ == "__main__":
    # 运行完整爬取
    run()

