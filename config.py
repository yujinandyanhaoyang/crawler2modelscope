# -*- coding: utf-8 -*-
"""
魔搭研习社爬虫配置文件
"""

# 目标URL
BASE_URL = "https://modelscope.cn"
LEARN_URL = f"{BASE_URL}/learn"

# API接口 (如果网站使用API加载数据)
API_URL = f"{BASE_URL}/api/v1/learn"

# 请求头配置
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://modelscope.cn/learn",
}

# 爬虫设置
REQUEST_DELAY = 1  # 请求间隔(秒)，避免对服务器造成压力
TIMEOUT = 30  # 请求超时时间(秒)
MAX_RETRIES = 3  # 最大重试次数

# 输出设置
OUTPUT_DIR = "output"
OUTPUT_JSON = "articles.json"
OUTPUT_CSV = "articles.csv"

# ==================== 增量爬取配置 ====================
# 单次最大爬取文章数（防止过度下载）
MAX_ARTICLES_PER_RUN = 100

# 爬取历史记录文件
CRAWL_HISTORY_FILE = "crawl_history.json"

# 是否默认启用增量模式
DEFAULT_INCREMENTAL = True

