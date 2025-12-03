# 魔搭研习社爬虫

用于爬取 [魔搭平台研习社](https://modelscope.cn/learn) 文章列表的爬虫程序，仅供学术研究使用。

## 功能特点

- 🔄 支持API和HTML两种爬取方式
- 🔁 自动重试机制
- ⏱️ 请求频率控制
- 📊 支持导出JSON和CSV格式
- 🐛 调试模式保存原始HTML

## 项目结构

```
crawler/
├── crawler.py       # 主爬虫程序
├── config.py        # 配置文件
├── requirements.txt # 依赖列表
├── README.md        # 说明文档
└── output/          # 输出目录
    ├── articles.json
    ├── articles.csv
    └── debug_page.html
```

## 安装

1. 确保已安装 Python 3.8+

2. 安装依赖：

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本使用

```bash
python crawler.py
```

### 在代码中使用

```python
from crawler import ModelScopeCrawler

# 创建爬虫实例
crawler = ModelScopeCrawler()

# 爬取文章（最多爬取5页）
articles = crawler.crawl_articles(max_pages=5)

# 保存数据
crawler.save_to_json()  # 保存为 JSON
crawler.save_to_csv()   # 保存为 CSV
```

### 获取文章详情

```python
# 获取单篇文章详情
detail = crawler.fetch_article_detail("https://modelscope.cn/learn/xxx")
print(detail['content'])
```

## 配置说明

在 `config.py` 中可以修改以下配置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `REQUEST_DELAY` | 请求间隔(秒) | 1 |
| `TIMEOUT` | 请求超时(秒) | 30 |
| `MAX_RETRIES` | 最大重试次数 | 3 |
| `OUTPUT_DIR` | 输出目录 | output |

## 注意事项

⚠️ **重要提醒**：

1. **仅供学术研究使用**：本爬虫程序仅用于学术研究目的
2. **遵守robots.txt**：请遵守目标网站的爬虫协议
3. **合理请求频率**：已设置请求间隔，请勿修改为过快的频率
4. **禁止商业用途**：请勿将爬取的数据用于商业目的
5. **尊重版权**：爬取的内容版权归原作者所有

## 常见问题

### Q: 爬取不到数据怎么办？

A: 可能的原因：
1. 网站使用JavaScript动态加载 → 考虑使用Selenium/Playwright
2. 需要登录访问 → 添加Cookie或登录逻辑
3. 页面结构变化 → 检查debug_page.html调整选择器

### Q: 如何处理动态加载的页面？

A: 可以安装 Selenium 或 Playwright：

```bash
pip install selenium playwright
playwright install chromium
```

## 许可证

本项目仅供学术研究使用，请遵守相关法律法规。

## 免责声明

本工具仅供学习和研究使用。使用者需自行承担使用本工具的风险和责任。请确保您的使用符合目标网站的服务条款和当地法律法规。

