# -*- coding: utf-8 -*-
"""
HTML 转 Markdown 转换器
专门针对魔搭平台文章页面优化
保持原有网页的结构化信息
"""

import re
import os
from bs4 import BeautifulSoup, NavigableString, Tag
from urllib.parse import urljoin

from config import OUTPUT_DIR, BASE_URL


class HtmlToMarkdownConverter:
    """HTML 转 Markdown 转换器"""
    
    def __init__(self):
        self.images = []  # 收集所有图片
        self.in_list = False  # 是否在列表中
        
    def convert(self, html_content, title="", metadata=None):
        """
        将 HTML 转换为 Markdown
        
        Args:
            html_content: HTML 内容
            title: 文章标题
            metadata: 文章元数据 (作者、日期等)
            
        Returns:
            str: Markdown 格式的内容
        """
        self.images = []
        self.in_list = False
        
        soup = BeautifulSoup(html_content, "lxml")
        
        # 移除不需要的元素
        self._remove_unwanted_elements(soup)
        
        # 查找主要内容区域
        content_area = self._find_content_area(soup)
        
        if not content_area:
            content_area = soup
        
        # 转换为 Markdown
        markdown_lines = []
        
        # 添加 YAML front matter (元数据)
        if metadata:
            markdown_lines.append("---")
            for key, value in metadata.items():
                if value:
                    # 处理特殊字符
                    if isinstance(value, str):
                        value = value.replace('"', '\\"').replace('\n', ' ')
                    markdown_lines.append(f'{key}: "{value}"')
            markdown_lines.append("---")
            markdown_lines.append("")
        
        # 添加标题
        if title:
            markdown_lines.append(f"# {title}")
            markdown_lines.append("")
        
        # 转换内容
        content_md = self._process_content(content_area)
        
        # 清理内容
        content_md = self._clean_markdown(content_md)
        
        markdown_lines.append(content_md)
        
        # 添加图片列表 (如果有)
        if self.images:
            markdown_lines.append("")
            markdown_lines.append("---")
            markdown_lines.append("")
            markdown_lines.append("## 图片资源")
            markdown_lines.append("")
            for i, img in enumerate(self.images, 1):
                markdown_lines.append(f"{i}. {img}")
        
        return "\n".join(markdown_lines)
    
    def _remove_unwanted_elements(self, soup):
        """移除不需要的元素"""
        # 移除 script, style, svg 等
        for tag in soup.find_all(['script', 'style', 'svg', 'noscript', 'iframe', 'canvas']):
            tag.decompose()
        
        # 移除评论区、页脚等 (通过类名)
        unwanted_patterns = [
            'comment', 'footer', 'sidebar', 'nav',
            'acss-cj3hbu',  # 页脚
            'acss-1dmp39q', # 评论区
            'acss-150zki6', # 评论输入
            'acss-1wzm0uf', # 分享区
            'antd5-qrcode', # 二维码
        ]
        
        for pattern in unwanted_patterns:
            for elem in soup.find_all(class_=lambda x: x and pattern in str(x)):
                elem.decompose()
    
    def _find_content_area(self, soup):
        """查找主要内容区域"""
        # 魔搭平台的内容区域选择器 (按优先级)
        selectors = [
            '[data-cangjie-editable="true"]',  # 魔搭编辑器可编辑内容
            '.modelscope_ding_editor_none_content',  # 魔搭编辑器内容类
            '[data-cangjie-content="true"]',  # 魔搭编辑器内容
            '[class*="markdown-body"]',
            '[class*="article-content"]',
            'article',
            'main',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem
        
        return soup
    
    def _process_content(self, element):
        """处理内容元素"""
        if element is None:
            return ""
        
        result = []
        
        # 遍历所有子元素
        for child in element.children:
            if isinstance(child, NavigableString):
                text = str(child).strip()
                text = self._clean_text(text)
                if text:
                    result.append(text)
            elif isinstance(child, Tag):
                converted = self._convert_tag(child)
                if converted:
                    result.append(converted)
        
        return "\n".join(result)
    
    def _convert_tag(self, tag):
        """转换单个标签"""
        if tag is None:
            return ""
        
        tag_name = tag.name
        
        # 处理标题
        if tag_name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            level = int(tag_name[1])
            text = self._get_clean_text(tag)
            if text:
                return f"\n{'#' * level} {text}\n"
            return ""
        
        # 处理段落
        if tag_name == 'p':
            return self._convert_paragraph(tag)
        
        # 处理 div
        if tag_name == 'div':
            return self._convert_div(tag)
        
        # 处理图片
        if tag_name == 'img':
            return self._convert_image(tag)
        
        # 处理链接
        if tag_name == 'a':
            return self._convert_link(tag)
        
        # 处理列表
        if tag_name in ['ul', 'ol']:
            return self._convert_list(tag)
        
        # 处理列表项
        if tag_name == 'li':
            text = self._get_clean_text(tag)
            if text:
                return f"- {text}"
            return ""
        
        # 处理表格
        if tag_name == 'table':
            return self._convert_table(tag)
        
        # 处理分隔线
        if tag_name == 'hr':
            return "\n---\n"
        
        # 处理换行
        if tag_name == 'br':
            return "\n"
        
        # 处理粗体
        if tag_name in ['strong', 'b']:
            text = self._get_clean_text(tag)
            if text:
                return f"**{text}**"
            return ""
        
        # 处理斜体
        if tag_name in ['em', 'i']:
            text = self._get_clean_text(tag)
            if text:
                return f"*{text}*"
            return ""
        
        # 处理代码
        if tag_name == 'code':
            text = tag.get_text()
            return f"`{text}`"
        
        # 处理代码块
        if tag_name == 'pre':
            code = tag.find('code')
            text = code.get_text() if code else tag.get_text()
            return f"\n```\n{text}\n```\n"
        
        # 处理引用
        if tag_name == 'blockquote':
            text = self._get_clean_text(tag)
            lines = text.split('\n')
            return "\n" + "\n".join([f"> {line}" for line in lines]) + "\n"
        
        # 处理 span
        if tag_name == 'span':
            return self._convert_span(tag)
        
        # 其他标签：递归处理子元素
        return self._process_content(tag)
    
    def _convert_paragraph(self, tag):
        """转换段落"""
        # 检查是否是列表项 (魔搭平台特殊结构)
        if self._is_list_item(tag):
            text = self._get_clean_text(tag)
            if text:
                return f"- {text}"
            return ""
        
        # 普通段落
        content = self._process_inline_content(tag)
        content = content.strip()
        
        if content:
            return f"\n{content}\n"
        return ""
    
    def _convert_div(self, tag):
        """转换 div"""
        # 检查是否是分隔线
        if tag.get('data-type') == 'hr' or tag.select_one('[data-type="hr"]'):
            return "\n---\n"
        
        # 检查是否是表格
        if tag.get('data-type') == 'table' or tag.select_one('table'):
            table = tag.select_one('table')
            if table:
                return self._convert_table(table)
        
        # 检查是否是列表项
        if self._is_list_item(tag):
            text = self._get_clean_text(tag)
            if text:
                return f"- {text}"
            return ""
        
        # 递归处理
        return self._process_content(tag)
    
    def _convert_span(self, tag):
        """转换 span"""
        # 检查是否是图片容器
        img = tag.select_one('img')
        if img:
            return self._convert_image(img)
        
        # 检查样式
        style = tag.get('style', '')
        content = self._process_inline_content(tag)
        
        if not content or content == '\ufeff':
            return ""
        
        # 粗体
        if 'font-weight: bold' in style or 'font-weight:bold' in style:
            return f"**{content}**"
        
        return content
    
    def _convert_link(self, tag):
        """转换链接"""
        href = tag.get('href', '')
        text = self._get_clean_text(tag)
        
        if not text:
            text = href
        
        if href:
            if href.startswith('/'):
                href = urljoin(BASE_URL, href)
            return f"[{text}]({href})"
        
        return text
    
    def _convert_image(self, tag):
        """转换图片"""
        src = tag.get('src') or tag.get('data-src', '')
        alt = tag.get('alt', '图片')
        
        if not src or src.startswith('data:'):
            return ""
        
        # 处理图片 URL
        if src.startswith('//'):
            src = 'https:' + src
        elif src.startswith('/'):
            src = urljoin(BASE_URL, src)
        
        # 移除 URL 参数
        if '?' in src:
            base_src = src.split('?')[0]
        else:
            base_src = src
        
        # 收集图片
        if base_src not in self.images:
            self.images.append(base_src)
        
        return f"\n![{alt}]({base_src})\n"
    
    def _convert_list(self, tag):
        """转换列表"""
        is_ordered = tag.name == 'ol'
        items = []
        
        for i, li in enumerate(tag.find_all('li', recursive=False), 1):
            text = self._get_clean_text(li)
            if text:
                if is_ordered:
                    items.append(f"{i}. {text}")
                else:
                    items.append(f"- {text}")
        
        if items:
            return "\n" + "\n".join(items) + "\n"
        return ""
    
    def _convert_table(self, tag):
        """转换表格"""
        if tag is None:
            return ""
        
        rows = tag.find_all('tr')
        if not rows:
            return ""
        
        table_md = ["\n"]
        
        for i, row in enumerate(rows):
            cells = row.find_all(['th', 'td'])
            cell_texts = []
            for cell in cells:
                text = self._get_clean_text(cell)
                text = text.replace('|', '\\|').replace('\n', ' ')
                cell_texts.append(text)
            
            if cell_texts:
                table_md.append("| " + " | ".join(cell_texts) + " |")
                
                # 添加表头分隔符
                if i == 0:
                    table_md.append("| " + " | ".join(['---'] * len(cells)) + " |")
        
        table_md.append("")
        return "\n".join(table_md)
    
    def _process_inline_content(self, tag):
        """处理内联内容"""
        result = []
        
        for child in tag.children:
            if isinstance(child, NavigableString):
                text = str(child)
                text = self._clean_text(text)
                result.append(text)
            elif isinstance(child, Tag):
                if child.name == 'img':
                    result.append(self._convert_image(child))
                elif child.name == 'a':
                    result.append(self._convert_link(child))
                elif child.name in ['strong', 'b']:
                    text = self._get_clean_text(child)
                    if text:
                        result.append(f"**{text}**")
                elif child.name in ['em', 'i']:
                    text = self._get_clean_text(child)
                    if text:
                        result.append(f"*{text}*")
                elif child.name == 'code':
                    result.append(f"`{child.get_text()}`")
                elif child.name == 'br':
                    result.append("\n")
                elif child.name == 'span':
                    # 检查是否包含图片
                    img = child.select_one('img')
                    if img:
                        result.append(self._convert_image(img))
                    else:
                        style = child.get('style', '')
                        text = self._process_inline_content(child)
                        if text and text != '\ufeff':
                            if 'font-weight: bold' in style:
                                result.append(f"**{text}**")
                            else:
                                result.append(text)
                else:
                    result.append(self._process_inline_content(child))
        
        return "".join(result)
    
    def _is_list_item(self, tag):
        """检查是否是列表项"""
        # 魔搭平台的列表项特征
        classes = str(tag.get('class', ''))
        data_testid = tag.get('data-testid', '')
        data_format = tag.get('data-format', '')
        
        return (
            'list' in classes.lower() or 
            data_testid == 'list' or 
            data_format == 'bullet' or
            tag.select_one('.list-symbol')
        )
    
    def _get_clean_text(self, tag):
        """获取清理后的文本"""
        if tag is None:
            return ""
        
        text = tag.get_text(separator=' ', strip=True)
        return self._clean_text(text)
    
    def _clean_text(self, text):
        """清理文本"""
        if not text:
            return ""
        
        # 移除零宽字符
        text = text.replace('\ufeff', '').replace('\u200b', '')
        # 清理多余空格
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def _clean_markdown(self, content):
        """清理 Markdown 内容"""
        # 移除连续的空行 (保留最多2个)
        content = re.sub(r'\n{4,}', '\n\n\n', content)
        # 移除行首行尾空格
        lines = [line.rstrip() for line in content.split('\n')]
        content = '\n'.join(lines)
        # 确保文件以换行结尾
        if not content.endswith('\n'):
            content += '\n'
        return content


def convert_article_to_markdown(article_data, output_dir=None):
    """
    将文章数据转换为 Markdown 文件
    
    Args:
        article_data: 文章详情数据 (dict)
        output_dir: 输出目录
        
    Returns:
        str: 输出文件路径
    """
    if output_dir is None:
        output_dir = os.path.join(OUTPUT_DIR, "markdown")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 提取数据
    article_id = article_data.get('id', 'unknown')
    title = article_data.get('title', 'Untitled')
    html_content = article_data.get('content_html', '')
    url = article_data.get('url', '')
    author = article_data.get('author', '')
    publish_date = article_data.get('publish_date', '')
    cover_image = article_data.get('cover_image', '')
    stats = article_data.get('stats', {})
    
    # 准备元数据
    metadata = {
        'id': article_id,
        'title': title,
        'author': author if author else '魔搭社区',
        'date': publish_date,
        'url': url,
        'cover': cover_image,
        'views': stats.get('views', 0),
        'likes': stats.get('likes', 0),
    }
    
    # 转换为 Markdown
    converter = HtmlToMarkdownConverter()
    markdown_content = converter.convert(html_content, title=title, metadata=metadata)
    
    # 清理文件名
    safe_title = re.sub(r'[<>:"/\\|?*]', '', title)[:50]
    filename = f"{article_id}_{safe_title}.md"
    
    # 保存文件
    filepath = os.path.join(output_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    
    return filepath


def batch_convert_to_markdown(articles, output_dir=None):
    """
    批量转换文章为 Markdown
    
    Args:
        articles: 文章列表
        output_dir: 输出目录
        
    Returns:
        list: 输出文件路径列表
    """
    if output_dir is None:
        output_dir = os.path.join(OUTPUT_DIR, "markdown")
    
    os.makedirs(output_dir, exist_ok=True)
    
    filepaths = []
    for article in articles:
        try:
            filepath = convert_article_to_markdown(article, output_dir)
            filepaths.append(filepath)
            print(f"✅ 已转换: {article.get('title', 'Unknown')[:30]}...")
        except Exception as e:
            print(f"❌ 转换失败: {article.get('title', 'Unknown')[:30]}... - {e}")
    
    return filepaths


# 测试函数
def test_convert():
    """测试转换功能"""
    import json
    
    # 读取测试数据
    test_file = os.path.join(OUTPUT_DIR, "test_article_detail.json")
    
    if not os.path.exists(test_file):
        print(f"❌ 测试文件不存在: {test_file}")
        print("请先运行 detail_crawler.py 获取测试数据")
        return
    
    with open(test_file, 'r', encoding='utf-8') as f:
        article_data = json.load(f)
    
    # 转换
    filepath = convert_article_to_markdown(article_data)
    
    print(f"\n✅ 转换完成!")
    print(f"📄 输出文件: {filepath}")
    
    # 显示内容预览
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("\n" + "=" * 60)
    print("📋 Markdown 预览:")
    print("=" * 60)
    print(content[:2000])
    print("..." if len(content) > 2000 else "")
    print("=" * 60)
    print(f"\n总字符数: {len(content)}")


if __name__ == "__main__":
    test_convert()
