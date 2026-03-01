from docx import Document
from docx.shared import Inches
import os
import base64
import re
import httpx
import aiofiles
import pandas as pd
import logging
from typing import Optional

from ..core.config import settings

logger = logging.getLogger(__name__)

HAS_MARKDOWN = False
try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    pass

WORD_CONVERT_API_URL = settings.WORD_CONVERT_API_URL
WORD_API_TOKEN = settings.WORD_API_TOKEN

# Ensure API token is set
if not WORD_API_TOKEN:
    logger.warning("WORD_API_TOKEN not set in environment variables")

def parse_markdown_simple(markdown_text):
    sections = []
    current_section = {'title': '', 'content': ''}
    
    for line in markdown_text.split('\n'):
        line = line.strip()
        if not line:
            if current_section['content'] or current_section['title']:
                sections.append(current_section.copy())
                current_section = {'title': '', 'content': ''}
        elif line.startswith('### '):
            if current_section['content']:
                sections.append(current_section.copy())
            current_section = {'title': line.replace('### ', ''), 'content': ''}
        elif line.startswith('## '):
            if current_section['content']:
                sections.append(current_section.copy())
            current_section = {'title': line.replace('## ', ''), 'content': ''}
        elif line.startswith('# '):
            if current_section['content']:
                sections.append(current_section.copy())
            current_section = {'title': line.replace('# ', ''), 'content': ''}
        else:
            if not line.startswith('[PLOT:'):
                current_section['content'] += line + '\n'
    
    if current_section['content'] or current_section['title']:
        sections.append(current_section)

    return sections

def dataframe_to_markdown(df, index=False):
    """
    将 DataFrame 转换为 Markdown 表格格式

    Args:
        df: pandas DataFrame
        index: 是否包含索引列（默认否）

    Returns:
        str: Markdown 表格格式字符串
    """
    df = df.copy()

    if index:
        df = df.reset_index()

    headers = df.columns.tolist()
    rows = [[str(val) for val in row.values] for _, row in df.iterrows()]

    md_lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|"
    ]
    for row in rows:
        md_lines.append("| " + " | ".join(row) + " |")

    return "\n".join(md_lines)

async def create_word_report_via_api(markdown_text, image_paths, output_path) -> str:
    content = markdown_text
    alt_texts = {
        'distribution': '分数分布图',
        'comparison': '班级对比图',
        'radar': '雷达图'
    }

    for name, path in image_paths.items():
        if os.path.exists(path):
            async with aiofiles.open(path, mode='rb') as f:
                img_data = await f.read()
            base64_data = base64.b64encode(img_data).decode('utf-8')
            img_data_uri = f'data:image/png;base64,{base64_data}'
            alt_text = alt_texts.get(name.lower(), name)

            for name_variant in [name, name.lower(), name.upper(), name.capitalize()]:
                old_formats = [
                    f'![{alt_text}](PLOT:{name_variant})',
                    f'![{name}](PLOT:{name_variant})',
                ]
                for old_format in old_formats:
                    content = content.replace(old_format, f'![{alt_text}]({img_data_uri})')

                old_formats_compact = [
                    f'[PLOT:{name_variant}]',
                ]
                for old_format in old_formats_compact:
                    content = content.replace(old_format, f'![{alt_text}]({img_data_uri})')

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            headers = {
                "Authorization": f"Bearer {WORD_API_TOKEN}",
                "Content-Type": "application/json"
            }

            payload = {
                "markdown_text": content
            }

            print(f"[DEBUG] Sending request to external API, content length: {len(content)}")
            response = await client.post(WORD_CONVERT_API_URL, json=payload, headers=headers)

            if response.status_code == 200:
                result = response.json()
                print(f"[DEBUG] API response: {result}")

                if "download_url" in result:
                    download_url = result["download_url"]
                    docx_response = await client.get(download_url)

                    with open(output_path, 'wb') as f:
                        f.write(docx_response.content)

                    print(f"[DEBUG] Word report saved via external API: {output_path}")
                    return output_path
                else:
                    raise Exception(f"API response missing download_url: {result}")
            else:
                error_detail = response.text
                raise Exception(f"API request failed: HTTP {response.status_code} - {error_detail}")

    except httpx.ConnectError:
        print(f"[WARNING] External API unreachable: {WORD_CONVERT_API_URL}")
        raise Exception(f"无法连接到远程转换服务: {WORD_CONVERT_API_URL}")
    except Exception as e:
        print(f"[ERROR] External API conversion failed: {e}")
        raise e

def create_word_report(markdown_text, image_paths, output_path):
    doc = Document()
    doc.add_heading('智能成绩分析报告', 0)

    print(f"[DEBUG] Creating Word report with {len(image_paths)} images: {list(image_paths.keys())}")

    sections = parse_markdown_simple(markdown_text)
    print(f"[DEBUG] Parsed {len(sections)} sections from Markdown")

    for section in sections:
        if section['title']:
            doc.add_heading(section['title'], level=1)

        content_lines = section['content'].split('\n')
        i = 0
        while i < len(content_lines):
            line = content_lines[i].strip()

            is_image_line = line.startswith('![') or line.startswith('[PLOT:')
            if is_image_line:
                chart_placeholder = line
                chart_name = ""

                if line.startswith('!['):
                    markdown_image = line
                    chart_name = markdown_image.split('(')[1].rstrip(')') if '(' in markdown_image else ''
                    chart_name_key = chart_name.replace('PLOT:', '').strip()
                else:
                    chart_name_key = line.replace('[PLOT:', '').replace(']', '').strip()

                chart_name_lower = chart_name_key.lower().replace(' ', '').replace('-', '')
                print(f"[DEBUG] Found chart placeholder: {chart_placeholder}")

                found = False
                for name, path in image_paths.items():
                    name_normalized = name.lower().replace(' ', '').replace('-', '')
                    if name_normalized == chart_name_lower or name.lower() == chart_name_key.lower():
                        if path and os.path.exists(path):
                            print(f"[DEBUG] INSERTING CHART: {path}")
                            try:
                                doc.add_picture(path, width=Inches(6))
                                found = True
                            except Exception as e:
                                print(f"[WARNING] Failed to insert image: {e}")
                            break

                if not found:
                    print(f"[WARNING] Chart not found for placeholder: {chart_placeholder}")
            elif line:
                p = doc.add_paragraph(line)
                if line.startswith('**') and line.endswith('**'):
                    p.runs[0].bold = True
            i += 1

    doc.save(output_path)
    print(f"[DEBUG] Word report saved to: {output_path}")
    return output_path

def create_html_report(markdown_text, image_paths, output_path):
    html = '''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body { font-family: Arial, sans-serif, "Microsoft YaHei", "SimHei", sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; line-height: 1.8; color: #1e293b; }
  h1, h2, h3, h4, h5, h6 { color: #1e293b; margin-top: 1.8em; margin-bottom: 0.8em; font-weight:  600; }
  h1 { font-size: 2em; border-bottom: 2px solid #3b82f6; padding-bottom: 0.5em; }
  h2 { font-size: 1.6em; border-bottom: 1px solid #cbd5e1; padding-bottom: 0.3em; }
  h3 { font-size: 1.4em; }
  p { margin: 1em 0; }
  ul, ol { margin: 1em 0; padding-left: 1.8em; }
  li { margin: 0.5em 0; }
  strong { color: #2563eb; font-weight: 600; }
  em { color: #64748b; font-style: italic; }
  code { background: #f1f5f9; padding: 0.2em 0.4em; border-radius: 4px; font-family: monospace; font-size: 0.9em; }
  pre { background: #1e293b; color: #f1f5f9; padding: 1em; border-radius: 8px; overflow-x: auto; }
  pre code { background: none; padding: 0; color: inherit; }
  blockquote { border-left: 4px solid #3b82f6; padding-left: 1em; margin: 1em 0; color: #64748b; font-style: italic; }
  table { width: 100%; border-collapse: collapse; margin: 1.5em 0; }
  th, td { border: 1px solid #e2e8f0; padding: 12px; text-align: left; }
  th { background-color: #f1f5f9; font-weight: 600; }
  tr:nth-child(even) { background-color: #f8fafc; }
  img { max-width: 100%; height: auto; display: block; margin: 20px auto; border: 1px solid #e2e8f0; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
</style>
</head>
<body>
'''

    if HAS_MARKDOWN:
        md = markdown.Markdown(extensions=['tables', 'fenced_code', 'nl2br', 'sane_lists'])
        content = md.convert(markdown_text)
    else:
        content = simple_markdown_to_html_with_tables(markdown_text)

    alt_texts = {
        'distribution': '分数分布图',
        'comparison': '班级对比图',
        'radar': '雷达图'
    }

    for name, path in image_paths.items():
        if os.path.exists(path):
            with open(path, 'rb') as f:
                img_data = f.read()
            base64_data = base64.b64encode(img_data).decode('utf-8')
            img_data_uri = f'data:image/png;base64,{base64_data}'
            alt_text = alt_texts.get(name.lower(), name)

            for name_variant in [name, name.lower(), name.upper(), name.capitalize()]:
                old_formats = [
                    f'![{alt_text}](PLOT:{name_variant})',
                    f'![{name}](PLOT:{name_variant})',
                ]
                for old_format in old_formats:
                    content = content.replace(old_format, f'<img src="{img_data_uri}" alt="{alt_text}">')

                old_formats_compact = [
                    f'[PLOT:{name_variant}]',
                ]
                for old_format in old_formats_compact:
                    content = content.replace(old_format, f'<img src="{img_data_uri}" alt="{name}">')

    html += '<div>' + content + '</div></body></html>'

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    return output_path

def simple_markdown_to_html(text):
    lines = text.split('\n')
    html = []
    in_code_block = False
    in_list = False

    for line in lines:
        if line.strip().startswith('```'):
            in_code_block = not in_code_block
            if in_code_block:
                html.append('<pre><code>')
            else:
                html.append('</code></pre>')
            continue

        if in_code_block:
            html.append(line + '\n')
            continue

        if not line.strip():
            if in_list:
                html.append('</ul>')
                in_list = False
            html.append('<br>')
            continue

        if line.strip().startswith('# '):
            if in_list:
                html.append('</ul>')
                in_list = False
            html.append(f'<h1>{line.strip()[2:]}</h1>')
        elif line.strip().startswith('## '):
            if in_list:
                html.append('</ul>')
                in_list = False
            html.append(f'<h2>{line.strip()[3:]}</h2>')
        elif line.strip().startswith('### '):
            if in_list:
                html.append('</ul>')
                in_list = False
            html.append(f'<h3>{line.strip()[4:]}</h3>')
        elif line.strip().startswith('- ') or line.strip().startswith('* '):
            list_item = line.strip()[2:]
            list_item = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', list_item)
            list_item = re.sub(r'\*(.+?)\*', r'<em>\1</em>', list_item)
            list_item = re.sub(r'`(.+?)`', r'<code>\1</code>', list_item)
            html.append(f'<ul><li>{list_item}</li></ul>')
        elif line.strip().startswith('> '):
            html.append(f'<blockquote>{line.strip()[2:]}</blockquote>')
        else:
            if in_list:
                html.append('</ul>')
                in_list = False
            paragraph = line.strip()
            paragraph = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', paragraph)
            paragraph = re.sub(r'\*(.+?)\*', r'<em>\1</em>', paragraph)
            paragraph = re.sub(r'`(.+?)`', r'<code>\1</code>', paragraph)
            html.append(f'<p>{paragraph}</p>')

    if in_list:
        html.append('</ul>')

    return ''.join(html)

def simple_markdown_to_html_with_tables(text):
    """
    增强版支持表格的 Markdown 转 HTML
    """
    lines = text.split('\n')
    html = []
    in_table = False
    table_rows = []
    in_code_block = False

    for line in lines:
        if line.strip().startswith('```'):
            in_code_block = not in_code_block
            if in_code_block:
                html.append('<pre><code>')
            else:
                html.append('</code></pre>')
            continue

        if in_code_block:
            html.append(line + '\n')
            continue

        line_stripped = line.strip()
        is_table = line_stripped.startswith('|') and line_stripped.endswith('|')

        if is_table:
            if not in_table:
                in_table = True
                table_rows = []
            cells = [cell.strip() for cell in line_stripped.split('|')][1:-1]
            is_separator = all(set(cell.replace(' ', '')) == {'-'} for cell in cells)
            if not is_separator:
                table_rows.append(cells)
            continue

        if in_table and table_rows:
            html.append('<table class="data-table"><thead><tr>')
            header_done = False
            for i, cells in enumerate(table_rows):
                tag = 'th' if i == 0 else 'td'
                if i == 0:
                    for cell in cells:
                        html.append(f'<th>{cell.strip()}</th>')
                    html.append('</tr></thead><tbody>')
                else:
                    if i == 1:
                        html.append('<tr>')
                    for cell in cells:
                        html.append(f'<td>{cell.strip()}</td>')
                    html.append('</tr>')
            html.append('</tbody></table>')
            in_table = False
            table_rows = []

        if not line_stripped:
            html.append('<br>')
            continue

        if line_stripped.startswith('# '):
            html.append(f'<h1>{line_stripped[2:]}</h1>')
        elif line_stripped.startswith('## '):
            html.append(f'<h2>{line_stripped[3:]}</h2>')
        elif line_stripped.startswith('### '):
            html.append(f'<h3>{line_stripped[4:]}</h3>')
        elif line_stripped.startswith('- ') or line_stripped.startswith('* '):
            list_item = line_stripped[2:]
            list_item = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', list_item)
            list_item = re.sub(r'\*(.+?)\*', r'<em>\1</em>', list_item)
            list_item = re.sub(r'`(.+?)`', r'<code>\1</code>', list_item)
            html.append(f'<ul><li>{list_item}</li></ul>')
        elif line_stripped.startswith('> '):
            html.append(f'<blockquote>{line_stripped[2:]}</blockquote>')
        else:
            paragraph = line_stripped
            paragraph = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', paragraph)
            paragraph = re.sub(r'\*(.+?)\*', r'<em>\1</em>', paragraph)
            paragraph = re.sub(r'`(.+?)`', r'<code>\1</code>', paragraph)
            if paragraph:
                html.append(f'<p>{paragraph}</p>')

    return ''.join(html)