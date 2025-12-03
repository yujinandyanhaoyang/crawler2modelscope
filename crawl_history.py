# -*- coding: utf-8 -*-
"""
爬取历史管理模块
用于记录已爬取的文章，支持增量爬取
避免重复爬取，减少资源消耗
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Set, Optional
from pathlib import Path

from config import OUTPUT_DIR, CRAWL_HISTORY_FILE


class CrawlHistoryManager:
    """爬取历史管理器"""
    
    def __init__(self, history_file: str = None):
        """
        初始化历史管理器
        
        Args:
            history_file: 历史记录文件路径（默认使用配置文件中的路径）
        """
        if history_file is None:
            history_file = os.path.join(OUTPUT_DIR, CRAWL_HISTORY_FILE)
        
        self.history_file = history_file
        self.history = self._load_history()
    
    def _load_history(self) -> Dict:
        """加载历史记录"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"⚠️ 加载历史记录失败: {e}，将创建新记录")
                return self._create_empty_history()
        return self._create_empty_history()
    
    def _create_empty_history(self) -> Dict:
        """创建空的历史记录结构"""
        return {
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "total_crawled": 0,
            "crawled_articles": {},  # {article_id: {url, title, crawl_time, ...}}
            "crawl_sessions": [],    # 每次爬取的会话记录
        }
    
    def save(self):
        """保存历史记录到文件"""
        self.history["last_updated"] = datetime.now().isoformat()
        self.history["total_crawled"] = len(self.history["crawled_articles"])
        
        # 确保目录存在（处理目录路径为空的情况）
        dir_path = os.path.dirname(self.history_file)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
    
    def is_crawled(self, article_id: str) -> bool:
        """
        检查文章是否已被爬取
        
        Args:
            article_id: 文章ID
            
        Returns:
            bool: 是否已爬取
        """
        return str(article_id) in self.history["crawled_articles"]
    
    def get_crawled_ids(self) -> Set[str]:
        """获取所有已爬取的文章ID集合"""
        return set(self.history["crawled_articles"].keys())
    
    def add_article(self, article_id: str, article_info: Dict):
        """
        添加已爬取的文章记录
        
        Args:
            article_id: 文章ID
            article_info: 文章信息（url, title等）
        """
        self.history["crawled_articles"][str(article_id)] = {
            "url": article_info.get("url", ""),
            "title": article_info.get("title", ""),
            "crawl_time": datetime.now().isoformat(),
            "author": article_info.get("author", ""),
            "category": article_info.get("category", ""),
        }
    
    def add_batch(self, articles: List[Dict]):
        """
        批量添加已爬取的文章记录
        
        Args:
            articles: 文章列表
        """
        for article in articles:
            article_id = article.get("id") or self._extract_id_from_url(article.get("url", ""))
            if article_id:
                self.add_article(article_id, article)
    
    def _extract_id_from_url(self, url: str) -> Optional[str]:
        """从URL中提取文章ID"""
        if not url:
            return None
        # https://modelscope.cn/learn/2555 -> 2555
        parts = url.rstrip('/').split('/')
        if parts:
            return parts[-1].split('?')[0]
        return None
    
    def filter_new_articles(self, articles: List[Dict]) -> List[Dict]:
        """
        过滤出未爬取的新文章
        
        Args:
            articles: 文章列表
            
        Returns:
            List[Dict]: 未爬取的文章列表
        """
        crawled_ids = self.get_crawled_ids()
        new_articles = []
        
        for article in articles:
            article_id = article.get("id") or self._extract_id_from_url(article.get("url", ""))
            if article_id and str(article_id) not in crawled_ids:
                new_articles.append(article)
        
        return new_articles
    
    def start_session(self) -> str:
        """
        开始新的爬取会话
        
        Returns:
            str: 会话ID
        """
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        session = {
            "session_id": session_id,
            "start_time": datetime.now().isoformat(),
            "end_time": None,
            "articles_crawled": 0,
            "articles_skipped": 0,
            "status": "running",
        }
        self.history["crawl_sessions"].append(session)
        return session_id
    
    def end_session(self, session_id: str, crawled: int, skipped: int, status: str = "completed"):
        """
        结束爬取会话
        
        Args:
            session_id: 会话ID
            crawled: 本次爬取的文章数
            skipped: 跳过的文章数（已存在）
            status: 状态 (completed/failed/interrupted)
        """
        for session in self.history["crawl_sessions"]:
            if session["session_id"] == session_id:
                session["end_time"] = datetime.now().isoformat()
                session["articles_crawled"] = crawled
                session["articles_skipped"] = skipped
                session["status"] = status
                break
        self.save()
    
    def get_statistics(self) -> Dict:
        """获取爬取统计信息"""
        total_sessions = len(self.history["crawl_sessions"])
        completed_sessions = sum(
            1 for s in self.history["crawl_sessions"] 
            if s.get("status") == "completed"
        )
        
        return {
            "total_articles": len(self.history["crawled_articles"]),
            "total_sessions": total_sessions,
            "completed_sessions": completed_sessions,
            "created_at": self.history["created_at"],
            "last_updated": self.history["last_updated"],
        }
    
    def print_statistics(self):
        """打印统计信息"""
        stats = self.get_statistics()
        print("\n📊 爬取历史统计:")
        print(f"   • 已爬取文章数: {stats['total_articles']}")
        print(f"   • 爬取会话数: {stats['total_sessions']} (成功: {stats['completed_sessions']})")
        print(f"   • 首次爬取: {stats['created_at'][:10]}")
        print(f"   • 最后更新: {stats['last_updated'][:10]}")
    
    def clear_history(self, confirm: bool = False):
        """
        清除所有历史记录
        
        Args:
            confirm: 确认清除（需要显式传入True）
        """
        if not confirm:
            print("⚠️ 请传入 confirm=True 确认清除历史记录")
            return
        
        self.history = self._create_empty_history()
        self.save()
        print("✅ 历史记录已清除")
    
    def export_crawled_urls(self, output_file: str = None) -> str:
        """
        导出已爬取的URL列表
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            str: 输出文件路径
        """
        if output_file is None:
            output_file = os.path.join(OUTPUT_DIR, "crawled_urls.txt")
        
        urls = [
            info["url"] 
            for info in self.history["crawled_articles"].values()
            if info.get("url")
        ]
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("\n".join(sorted(urls)))
        
        print(f"📄 已导出 {len(urls)} 个URL到: {output_file}")
        return output_file


# 全局实例（方便直接导入使用）
_history_manager = None

def get_history_manager() -> CrawlHistoryManager:
    """获取全局历史管理器实例"""
    global _history_manager
    if _history_manager is None:
        _history_manager = CrawlHistoryManager()
    return _history_manager


def is_article_crawled(article_id: str) -> bool:
    """检查文章是否已爬取（便捷函数）"""
    return get_history_manager().is_crawled(article_id)


def filter_new_articles(articles: List[Dict]) -> List[Dict]:
    """过滤出未爬取的文章（便捷函数）"""
    return get_history_manager().filter_new_articles(articles)


def record_crawled_articles(articles: List[Dict]):
    """记录已爬取的文章（便捷函数）"""
    manager = get_history_manager()
    manager.add_batch(articles)
    manager.save()


# 命令行工具
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="爬取历史管理工具")
    parser.add_argument("--stats", action="store_true", help="显示统计信息")
    parser.add_argument("--export", action="store_true", help="导出已爬取URL列表")
    parser.add_argument("--clear", action="store_true", help="清除历史记录")
    parser.add_argument("--list", type=int, default=0, help="列出最近N篇已爬取文章")
    
    args = parser.parse_args()
    
    manager = CrawlHistoryManager()
    
    if args.stats:
        manager.print_statistics()
    
    if args.export:
        manager.export_crawled_urls()
    
    if args.clear:
        confirm = input("确定要清除所有历史记录吗？(yes/no): ")
        if confirm.lower() == "yes":
            manager.clear_history(confirm=True)
    
    if args.list > 0:
        print(f"\n📋 最近 {args.list} 篇已爬取文章:")
        articles = list(manager.history["crawled_articles"].items())[-args.list:]
        for article_id, info in articles:
            print(f"   • [{article_id}] {info.get('title', 'N/A')[:40]}")
    
    if not any([args.stats, args.export, args.clear, args.list]):
        manager.print_statistics()

