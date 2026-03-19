#!/usr/bin/env python3
"""
根据 JSON 数据生成漂亮的 HTML 表格页面
用法: python generate_html.py <数据JSON文件> <输出HTML路径> [选项]
选项:
  --title <标题>
  --theme <light|dark|blue|green>
  --responsive <true|false>
"""

import sys
import json
import os
import argparse
from pathlib import Path

# HTML 模板
HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background-color: {bg_color};
            color: {text_color};
            padding: 20px;
            line-height: 1.6;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        .header {{
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 2px solid {accent_color};
        }}

        .header h1 {{
            font-size: 28px;
            font-weight: 600;
            color: {heading_color};
            margin-bottom: 8px;
        }}

        .stats {{
            display: flex;
            gap: 24px;
            flex-wrap: wrap;
        }}

        .stat-item {{
            background: {card_bg};
            padding: 12px 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .stat-label {{
            font-size: 12px;
            color: {muted_color};
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .stat-value {{
            font-size: 24px;
            font-weight: 600;
            color: {accent_color};
        }}

        .table-wrapper {{
            background: {card_bg};
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            overflow: hidden;
        }}

        .table-scroll {{
            overflow-x: auto;
            max-height: 70vh;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}

        thead {{
            position: sticky;
            top: 0;
            z-index: 10;
        }}

        th {{
            background: {accent_color};
            color: white;
            font-weight: 600;
            text-align: left;
            padding: 14px 16px;
            white-space: nowrap;
        }}

        td {{
            padding: 12px 16px;
            border-bottom: 1px solid {border_color};
            white-space: nowrap;
        }}

        tr:nth-child(even) {{
            background: {stripe_color};
        }}

        tr:hover {{
            background: {hover_color};
        }}

        .footer {{
            margin-top: 24px;
            text-align: center;
            color: {muted_color};
            font-size: 12px;
        }}

        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            .table-wrapper {{
                box-shadow: none;
            }}
            .table-scroll {{
                max-height: none;
            }}
        }}

        @media (max-width: 768px) {{
            body {{
                padding: 12px;
            }}
            .header h1 {{
                font-size: 22px;
            }}
            .stats {{
                gap: 12px;
            }}
            .stat-item {{
                padding: 8px 14px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <div class="stats">
                <div class="stat-item">
                    <div class="stat-label">数据行数</div>
                    <div class="stat-value">{row_count}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">数据列数</div>
                    <div class="stat-value">{col_count}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">数据来源</div>
                    <div class="stat-value">{source}</div>
                </div>
            </div>
        </div>

        <div class="table-wrapper">
            <div class="table-scroll">
                <table>
                    <thead>
                        <tr>
                            {headers}
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="footer">
             Generated with Excel Visualizer
        </div>
    </div>
</body>
</html>
'''

# 主题配置
THEMES = {
    "light": {
        "bg_color": "#f5f7fa",
        "card_bg": "#ffffff",
        "text_color": "#333333",
        "heading_color": "#2c3e50",
        "accent_color": "#3498db",
        "border_color": "#e8e8e8",
        "stripe_color": "#f8f9fa",
        "hover_color": "#eef2f7",
        "muted_color": "#7f8c8d",
    },
    "dark": {
        "bg_color": "#1a1a2e",
        "card_bg": "#16213e",
        "text_color": "#eaeaea",
        "heading_color": "#ffffff",
        "accent_color": "#e94560",
        "border_color": "#2a2a4a",
        "stripe_color": "#1f1f3a",
        "hover_color": "#252550",
        "muted_color": "#a0a0a0",
    },
    "blue": {
        "bg_color": "#e8f4fd",
        "card_bg": "#ffffff",
        "text_color": "#333333",
        "heading_color": "#1a5276",
        "accent_color": "#2980b9",
        "border_color": "#d4e6f1",
        "stripe_color": "#f0f7fb",
        "hover_color": "#d6eaf8",
        "muted_color": "#7f8c8d",
    },
    "green": {
        "bg_color": "#e8f5e9",
        "card_bg": "#ffffff",
        "text_color": "#333333",
        "heading_color": "#1b5e20",
        "accent_color": "#4caf50",
        "border_color": "#c8e6c9",
        "stripe_color": "#f1f8e9",
        "hover_color": "#dcedc8",
        "muted_color": "#7f8c8d",
    },
}


def escape_html(text):
    """转义 HTML 特殊字符"""
    if text is None:
        return ""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def generate_html(data, output_path, title=None, theme="light"):
    """生成 HTML 文件"""

    if theme not in THEMES:
        theme = "light"

    theme_config = THEMES[theme]

    # 获取数据
    headers = data.get("headers", [])
    table_data = data.get("data", [])
    source = data.get("sheet_name", data.get("type", ""))

    # 生成标题
    if not title:
        title = Path(output_path).stem

    # 生成表头 HTML
    headers_html = "".join([f"<th>{escape_html(h)}</th>" for h in headers])

    # 生成数据行 HTML
    rows_html = ""
    for row in table_data:
        cells = "".join([f"<td>{escape_html(cell)}</td>" for cell in row])
        rows_html += f"<tr>{cells}</tr>\n"

    # 填充模板
    html = HTML_TEMPLATE.format(
        title=title,
        row_count=len(table_data),
        col_count=len(headers),
        source=source,
        headers=headers_html,
        rows=rows_html,
        **theme_config
    )

    # 写入文件
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def main():
    parser = argparse.ArgumentParser(description="生成 HTML 表格页面")
    parser.add_argument("data_json", help="JSON 数据文件路径")
    parser.add_argument("output_html", help="输出 HTML 文件路径")
    parser.add_argument("--title", help="页面标题")
    parser.add_argument("--theme", default="light", choices=["light", "dark", "blue", "green"], help="主题风格")
    parser.add_argument("--responsive", default="true", choices=["true", "false"], help="响应式布局")

    args = parser.parse_args()

    # 读取 JSON 数据
    if not os.path.exists(args.data_json):
        print(json.dumps({"error": f"数据文件不存在: {args.data_json}"}))
        sys.exit(1)

    try:
        with open(args.data_json, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON 解析失败: {str(e)}"}))
        sys.exit(1)

    # 检查错误
    if "error" in data:
        print(json.dumps(data))
        sys.exit(1)

    # 生成 HTML
    try:
        output_path = generate_html(data, args.output_html, args.title, args.theme)
        print(json.dumps({"success": True, "output": output_path}))
    except Exception as e:
        print(json.dumps({"error": f"生成 HTML 失败: {str(e)}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
