# 魔搭研习社爬虫

用于爬取 [魔搭平台研习社](https://modelscope.cn/learn) 文章的完整爬虫系统，支持**翻页爬取**、增量爬取、Markdown转换和自动分类。

**仅供学术研究使用**

## ✨ 功能特点

- 🚀 **完整流程**：一键完成爬取→转换→分类
- 📄 **翻页爬取**：自动翻页获取多页文章，突破单页限制
- 📈 **增量爬取**：自动跳过已爬取文章，避免重复下载
- 📝 **Markdown转换**：将HTML内容转换为结构化Markdown
- 🏷️ **智能分类**：自动将文章分类到4个类别
- 🔒 **安全限制**：单次最多爬取100篇，保护平台正常运营
- 📊 **历史统计**：记录爬取历史，支持断点续爬

## 📁 项目结构

```
crawler/
├── main.py              # 主程序入口（推荐使用）
├── config.py            # 配置文件
├── crawler.py           # 文章列表爬虫（支持翻页）
├── detail_crawler.py    # 文章详情爬虫
├── html_to_markdown.py  # HTML转Markdown转换器
├── classify_articles.py # 文章分类器
├── crawl_history.py     # 爬取历史管理
├── requirements.txt     # 依赖列表
├── README.md            # 说明文档
└── output/              # 输出目录
    ├── articles.json           # 文章列表
    ├── articles.csv
    ├── article_details.json    # 文章详情
    ├── article_details.csv
    ├── crawl_history.json      # 爬取历史记录
    ├── classification_result.json
    ├── html/                   # 原始HTML文件
    ├── markdown/               # Markdown文件
    └── classified/             # 分类后的文件
        ├── 模型使用/
        ├── 技术问题/
        ├── 平台功能/
        └── 项目指导/
```

## 🔧 安装

### 1. 环境要求

- Python 3.8+
- 推荐使用 conda 环境

### 2. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器（必须！）
playwright install chromium

# (Linux服务器) 安装系统依赖
playwright install-deps
```

## 🚀 使用方法

### 基本使用（推荐）

```bash
# 增量爬取（默认最多100篇新文章，自动翻页）
python main.py

# 快速更新（增量，最新10篇）
python main.py --quick

# 爬取指定数量的新文章
python main.py -n 50
```

### 完整命令参数

```bash
python main.py [选项]

选项:
  -n, --max-articles N   最大爬取文章数量（默认：100）
  --no-headless          显示浏览器窗口（调试用）
  --no-html              不保存原始HTML文件
  --no-classify          不进行文章分类
  --no-incremental       禁用增量模式（重新爬取所有文章）
  --quick, -q            快速更新模式（增量，最新10篇）
  --convert-only         仅转换模式（使用已有数据）
  --skip-list            跳过爬取文章列表
  --skip-detail          跳过爬取文章详情
  --history              显示爬取历史统计
```

### 示例

```bash
# 查看爬取历史统计
python main.py --history

# 完整爬取（忽略历史，重新爬取）
python main.py --no-incremental

# 显示浏览器操作（调试用）
python main.py --no-headless -n 5

# 仅转换（使用已有数据，不重新爬取）
python main.py --convert-only
```

## 📄 翻页爬取说明

爬虫会自动访问多个页面获取文章列表：

| 页码 | URL |
|------|-----|
| 第1页 | `https://modelscope.cn/learn` |
| 第2页 | `https://modelscope.cn/learn?page=2&sort=gmt_modified` |
| 第3页 | `https://modelscope.cn/learn?page=3&sort=gmt_modified` |
| ... | ... |

**翻页逻辑**：
- 根据需要爬取的文章数量自动估算页数
- 每页约20篇文章，会多爬几页确保获取足够的新文章
- 自动去重：同一页面内和跨页面的重复文章会被过滤
- 遇到空页面或无新文章时自动停止

## 🏷️ 文章分类

文章会自动分类到以下4个类别：

| 类别 | 描述 | 关键特征 |
|------|------|----------|
| **模型使用** | 模型选择、参数配置、使用方法等 | 模型推荐、API调用、推理、微调 |
| **技术问题** | 代码调试、环境配置、性能优化等 | 安装、调试、报错、CUDA、内存 |
| **平台功能** | 社区功能、工具使用、资源获取等 | 创空间、Notebook、免费资源 |
| **项目指导** | 开发建议、最佳实践、案例推荐等 | 教程、入门指南、比赛、活动 |

## ⚙️ 配置说明

在 `config.py` 中可以修改以下配置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `REQUEST_DELAY` | 请求间隔(秒) | 1 |
| `TIMEOUT` | 请求超时(秒) | 30 |
| `MAX_RETRIES` | 最大重试次数 | 3 |
| `OUTPUT_DIR` | 输出目录 | output |
| `MAX_ARTICLES_PER_RUN` | 单次最大爬取数 | 100 |
| `DEFAULT_INCREMENTAL` | 默认启用增量模式 | True |

在 `crawler.py` 中可以修改翻页配置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `DEFAULT_MAX_PAGES` | 默认最多爬取页数 | 10 |
| `PAGE_URL_TEMPLATE` | 翻页URL模板 | `https://modelscope.cn/learn?page={page}&sort=gmt_modified` |

## 📊 工作流程

```
┌─────────────────────────────────────────────────────────┐
│                    python main.py                        │
└─────────────────────────────────────────────────────────┘
                           │
    ┌──────────────────────┼──────────────────────┐
    ▼                      ▼                      ▼
┌─────────┐         ┌─────────────┐        ┌──────────┐
│ 阶段1   │         │   阶段2     │        │  阶段3   │
│ 爬取列表 │ ──────▶ │ 爬取详情    │ ──────▶│ 转Markdown│
│ (翻页)  │         │ (增量跳过)  │        │          │
└─────────┘         └─────────────┘        └──────────┘
     │                                            │
     │  自动翻页                                   ▼
     │  Page 1 → 2 → 3...                  ┌──────────┐
     └─────────────────────────────────────│  阶段4   │
                                           │ 智能分类  │
                                           └──────────┘
```

## ⚠️ 注意事项

1. **仅供学术研究使用**：本爬虫程序仅用于学术研究目的
2. **遵守robots.txt**：请遵守目标网站的爬虫协议
3. **合理请求频率**：已设置请求间隔，请勿修改为过快的频率
4. **禁止商业用途**：请勿将爬取的数据用于商业目的
5. **尊重版权**：爬取的内容版权归原作者所有

## ❓ 常见问题

### Q: Playwright 报错找不到浏览器？

```bash
playwright install chromium
playwright install-deps  # Linux服务器需要
```

### Q: 如何清除爬取历史重新开始？

```bash
# 删除历史记录文件
rm output/crawl_history.json

# 或使用非增量模式
python main.py --no-incremental
```

### Q: 如何只进行分类不重新爬取？

```bash
python main.py --convert-only
```

### Q: 翻页爬取时文章重复怎么办？

爬虫已内置去重逻辑：
- 同一页面内的重复文章会被过滤
- 跨页面的重复文章也会被过滤
- 增量模式下已爬取的文章会被跳过

### Q: 如何爬取更多页面的文章？

修改 `crawler.py` 中的 `DEFAULT_MAX_PAGES` 值，或者多次运行程序（增量模式会自动爬取新文章）。

## 📜 许可证

本项目仅供学术研究使用，请遵守相关法律法规。

## ⚖️ 免责声明

本工具仅供学习和研究使用。使用者需自行承担使用本工具的风险和责任。请确保您的使用符合目标网站的服务条款和当地法律法规。
