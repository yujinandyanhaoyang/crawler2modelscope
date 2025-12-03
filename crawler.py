# -*- coding: utf-8 -*-
"""
魔搭研习社文章爬虫
用于爬取 https://modelscope.cn/learn 的文章列表
使用 Playwright 处理动态加载页面
仅供学术研究使用
"""

import json
import os
import time
import asyncio
from datetime import datetime
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup
from tqdm import tqdm

from config import (
    BASE_URL,
    LEARN_URL,
    REQUEST_DELAY,
    TIMEOUT,
    OUTPUT_DIR,
    OUTPUT_JSON,
    OUTPUT_CSV,
)


class ModelScopeCrawler:
    """魔搭研习社爬虫类 - 使用 Playwright 处理动态页面"""

    def __init__(self, headless=True):
        """
        初始化爬虫
        
        Args:
            headless: 是否使用无头模式，False可以看到浏览器操作
        """
        self.headless = headless
        self.articles = []
        self.browser = None
        self.context = None
        self.page = None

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
        
        # 设置超时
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
            # 等待页面加载完成的多种策略
            await self.page.wait_for_load_state('networkidle', timeout=15000)
        except Exception:
            pass
        
        # 额外等待确保动态内容渲染
        await asyncio.sleep(2)

    async def scroll_to_load_more(self, scroll_times=3):
        """滚动页面加载更多内容"""
        for i in range(scroll_times):
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1.5)
            print(f"  📜 滚动加载 {i + 1}/{scroll_times}")

    async def crawl_learn_page(self):
        """爬取研习社页面"""
        print(f"\n🌐 正在访问: {LEARN_URL}")
        
        await self.page.goto(LEARN_URL)
        await self.wait_for_content()
        
        # 保存截图用于调试
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        screenshot_path = os.path.join(OUTPUT_DIR, "page_screenshot.png")
        await self.page.screenshot(path=screenshot_path, full_page=True)
        print(f"📸 已保存页面截图: {screenshot_path}")
        
        # 滚动加载更多内容
        await self.scroll_to_load_more(scroll_times=5)
        
        # 获取页面HTML
        html_content = await self.page.content()
        
        # 保存HTML用于调试
        html_path = os.path.join(OUTPUT_DIR, "debug_page.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"📄 已保存页面HTML: {html_path}")
        
        # 解析文章列表
        articles = await self.parse_articles(html_content)
        
        return articles

    async def parse_articles(self, html_content):
        """解析文章列表"""
        soup = BeautifulSoup(html_content, "lxml")
        articles = []
        
        # 方法1: 查找文章卡片元素
        # 根据魔搭平台常见的类名模式
        card_selectors = [
            'div[class*="card"]',
            'div[class*="item"]',
            'div[class*="article"]',
            'div[class*="learn"]',
            'a[class*="card"]',
            'a[class*="item"]',
        ]
        
        for selector in card_selectors:
            try:
                elements = await self.page.query_selector_all(selector)
                if elements and len(elements) > 0:
                    print(f"  🔍 使用选择器 '{selector}' 找到 {len(elements)} 个元素")
            except Exception:
                pass
        
        # 方法2: 查找所有链接，筛选研习社相关的
        links = soup.find_all('a', href=True)
        seen_urls = set()
        
        for link in links:
            href = link.get('href', '')
            
            # 筛选研习社文章链接
            if any(pattern in href for pattern in ['/learn/', '/studios/', '/headlines/']):
                full_url = urljoin(BASE_URL, href)
                
                if full_url in seen_urls:
                    continue
                seen_urls.add(full_url)
                
                # 提取标题
                title = link.get_text(strip=True)
                if not title:
                    # 尝试从子元素获取标题
                    title_elem = link.find(['h1', 'h2', 'h3', 'h4', 'span', 'p'])
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                
                if title and len(title) > 2:
                    articles.append({
                        'title': title,
                        'url': full_url,
                        'source': 'link_parse'
                    })
        
        # 方法3: 使用JavaScript直接获取页面数据
        try:
            js_data = await self.page.evaluate('''() => {
                const articles = [];
                
                // 尝试获取React/Vue状态中的数据
                if (window.__INITIAL_STATE__) {
                    return window.__INITIAL_STATE__;
                }
                
                // 尝试获取页面上所有文章卡片
                const cards = document.querySelectorAll('[class*="card"], [class*="item"], [class*="article"]');
                cards.forEach(card => {
                    const link = card.querySelector('a');
                    const title = card.querySelector('h1, h2, h3, h4, [class*="title"]');
                    const desc = card.querySelector('p, [class*="desc"], [class*="summary"]');
                    
                    if (link && title) {
                        articles.push({
                            title: title.innerText.trim(),
                            url: link.href,
                            description: desc ? desc.innerText.trim() : ''
                        });
                    }
                });
                
                return { articles };
            }''')
            
            if js_data and isinstance(js_data, dict):
                if 'articles' in js_data:
                    for item in js_data['articles']:
                        if item.get('title') and item.get('url'):
                            item['source'] = 'js_extract'
                            articles.append(item)
                            
        except Exception as e:
            print(f"  ⚠️ JavaScript提取失败: {e}")
        
        # 去重
        unique_articles = []
        seen_titles = set()
        for article in articles:
            title = article.get('title', '')
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_articles.append(article)
        
        print(f"\n✅ 共解析到 {len(unique_articles)} 篇文章")
        return unique_articles

    async def fetch_article_detail(self, article_url):
        """获取文章详情"""
        try:
            print(f"  📖 正在获取: {article_url}")
            await self.page.goto(article_url)
            await self.wait_for_content()
            
            # 获取页面内容
            html_content = await self.page.content()
            soup = BeautifulSoup(html_content, "lxml")
            
            # 提取文章标题
            title = ""
            title_selectors = ['h1', 'h2', '[class*="title"]']
            for selector in title_selectors:
                elem = soup.select_one(selector)
                if elem:
                    title = elem.get_text(strip=True)
                    break
            
            # 提取文章内容
            content = ""
            content_selectors = [
                '[class*="markdown"]',
                '[class*="content"]',
                '[class*="article"]',
                'article',
                '.prose',
            ]
            for selector in content_selectors:
                elem = soup.select_one(selector)
                if elem:
                    content = elem.get_text(strip=True)
                    if len(content) > 100:  # 确保内容足够长
                        break
            
            # 提取作者
            author = ""
            author_selectors = ['[class*="author"]', '[class*="user"]', '[class*="creator"]']
            for selector in author_selectors:
                elem = soup.select_one(selector)
                if elem:
                    author = elem.get_text(strip=True)
                    break
            
            await asyncio.sleep(REQUEST_DELAY)
            
            return {
                'url': article_url,
                'title': title,
                'content': content,
                'author': author,
                'crawl_time': datetime.now().isoformat(),
            }
            
        except Exception as e:
            print(f"  ❌ 获取文章详情失败: {e}")
            return None

    async def crawl_all_articles(self, fetch_details=False, max_articles=None):
        """爬取所有文章"""
        print("=" * 60)
        print("🚀 魔搭研习社爬虫 - Playwright版本")
        print("=" * 60)
        
        try:
            await self.init_browser()
            
            # 爬取文章列表
            self.articles = await self.crawl_learn_page()
            
            if max_articles:
                self.articles = self.articles[:max_articles]
            
            # 是否获取文章详情
            if fetch_details and self.articles:
                print(f"\n📚 开始获取文章详情 (共 {len(self.articles)} 篇)...")
                for i, article in enumerate(tqdm(self.articles, desc="获取详情")):
                    detail = await self.fetch_article_detail(article['url'])
                    if detail:
                        article.update(detail)
                    await asyncio.sleep(REQUEST_DELAY)
            
        finally:
            await self.close_browser()
        
        return self.articles

    def save_to_json(self, filepath=None):
        """保存为JSON格式"""
        if not filepath:
            filepath = os.path.join(OUTPUT_DIR, OUTPUT_JSON)

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        output_data = {
            "crawl_time": datetime.now().isoformat(),
            "source": LEARN_URL,
            "total_count": len(self.articles),
            "articles": self.articles,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"💾 数据已保存到: {filepath}")
        return filepath

    def save_to_csv(self, filepath=None):
        """保存为CSV格式"""
        if not filepath:
            filepath = os.path.join(OUTPUT_DIR, OUTPUT_CSV)

        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        if self.articles:
            df = pd.DataFrame(self.articles)
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            print(f"💾 数据已保存到: {filepath}")
        else:
            print("⚠️ 没有数据可保存")

        return filepath


async def main():
    """主函数"""
    print("=" * 60)
    print("魔搭研习社爬虫 - 学术研究用途")
    print("=" * 60)
    print("\n⚠️  注意事项:")
    print("1. 本爬虫仅供学术研究使用")
    print("2. 请遵守网站的使用条款")
    print("3. 请勿将爬取的数据用于商业用途")
    print("=" * 60)

    # 创建爬虫实例 (headless=False 可以看到浏览器操作)
    # 首次运行建议设为 False 观察页面加载情况
    crawler = ModelScopeCrawler(headless=False)

    # 爬取文章列表
    articles = await crawler.crawl_all_articles(
        fetch_details=False,  # 设为True可获取文章详情
        max_articles=50,      # 限制最大文章数
    )

    if articles:
        # 保存数据
        crawler.save_to_json()
        crawler.save_to_csv()

        # 打印前10篇文章
        print("\n" + "=" * 60)
        print("📋 文章列表预览 (前10篇):")
        print("-" * 60)
        for i, article in enumerate(articles[:10], 1):
            print(f"{i}. {article.get('title', 'N/A')}")
            print(f"   🔗 {article.get('url', 'N/A')}")
            print()
    else:
        print("\n❌ 未能获取到文章数据。")
        print("请检查:")
        print("1. output/page_screenshot.png 查看页面截图")
        print("2. output/debug_page.html 查看页面HTML")


def run():
    """同步运行入口"""
    asyncio.run(main())


if __name__ == "__main__":
    run()
