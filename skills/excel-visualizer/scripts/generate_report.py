#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成数据分析报告 HTML
用法: python generate_report.py <数据JSON> <分析JSON> <输出HTML路径> [选项]
"""

import sys
import json
import os
import argparse
from pathlib import Path
import io

# 设置标准输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def format_number(n):
    """格式化数字"""
    if n is None:
        return "-"
    if isinstance(n, float):
        if abs(n) >= 1000000:
            return f"{n/1000000:.2f}M"
        elif abs(n) >= 1000:
            return f"{n/1000:.2f}K"
        elif abs(n) < 0.01:
            return f"{n:.4f}"
        else:
            return f"{n:.2f}"
    return str(n)


def escape_html(text):
    """转义 HTML 特殊字符"""
    if text is None:
        return ""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def generate_report_html(data, analysis, output_path, title=None, theme="blue"):
    """生成完整的分析报告 HTML"""

    # 主题配置
    themes = {
        "blue": {"primary": "#2980b9", "secondary": "#3498db", "bg": "#e8f4fd", "card_bg": "#ffffff", "text": "#2c3e50"},
        "green": {"primary": "#27ae60", "secondary": "#2ecc71", "bg": "#e8f5e9", "card_bg": "#ffffff", "text": "#1a5e20"},
        "dark": {"primary": "#e94560", "secondary": "#ff6b6b", "bg": "#1a1a2e", "card_bg": "#16213e", "text": "#eaeaea"},
        "light": {"primary": "#3498db", "secondary": "#5dade2", "bg": "#f5f7fa", "card_bg": "#ffffff", "text": "#2c3e50"}
    }

    theme_config = themes.get(theme, themes["blue"])

    headers = data.get("headers", [])
    table_data = data.get("data", [])
    sheet_name = data.get("sheet_name", data.get("type", ""))

    # 页面标题
    if not title:
        title = f"数据分析报告 - {sheet_name}"

    # 生成统计概览卡片
    overview = analysis.get("overview", {})
    summary = analysis.get("summary", {})

    overview_html = f"""
    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-icon">📊</div>
            <div class="stat-content">
                <div class="stat-value">{overview.get('total_rows', 0)}</div>
                <div class="stat-label">数据行数</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon">📋</div>
            <div class="stat-content">
                <div class="stat-value">{overview.get('total_columns', 0)}</div>
                <div class="stat-label">数据列数</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon">🔢</div>
            <div class="stat-content">
                <div class="stat-value">{summary.get('numeric_columns', 0)}</div>
                <div class="stat-label">数值列</div>
            </div>
        </div>
        <div class="stat-card">
            <div class="stat-icon">📝</div>
            <div class="stat-content">
                <div class="stat-value">{summary.get('text_columns', 0)}</div>
                <div class="stat-label">文本列</div>
            </div>
        </div>
    </div>
    """

    # 列分析
    columns_html = "<div class='columns-grid'>"
    for col in analysis.get("columns", [])[:8]:  # 只显示前8列
        col_type = col.get("type", "text")
        if col_type == "numeric":
            stats = col.get("stats", {})
            stats_html = f"""
            <div class="column-card">
                <h4>{escape_html(col['name'])}</h4>
                <div class="column-type numeric">数值列</div>
                <div class="column-stats">
                    <div><span>最小值:</span> <strong>{format_number(stats.get('min'))}</strong></div>
                    <div><span>最大值:</span> <strong>{format_number(stats.get('max'))}</strong></div>
                    <div><span>平均值:</span> <strong>{format_number(stats.get('avg'))}</strong></div>
                    <div><span>总和:</span> <strong>{format_number(stats.get('sum'))}</strong></div>
                </div>
            </div>
            """
        else:
            top_values = col.get("top_values", [])[:5]
            top_html = "".join([
                f"<div class='top-item'><span class='value'>{escape_html(v['value'])}</span><span class='count'>{v['count']}</span></div>"
                for v in top_values
            ])
            stats_html = f"""
            <div class="column-card">
                <h4>{escape_html(col['name'])}</h4>
                <div class="column-type text">文本列</div>
                <div class="column-stats">
                    <div><span>唯一值:</span> <strong>{col.get('unique_count', 0)}</strong></div>
                    <div><span>空值:</span> <strong>{col.get('empty_count', 0)}</strong></div>
                </div>
                <div class="top-values">Top 5:</div>
                {top_html}
            </div>
            """
        columns_html += stats_html
    columns_html += "</div>"

    # 分组分析
    group_analysis = analysis.get("group_analysis", [])
    group_html = ""
    if group_analysis:
        group_html = "<div class='group-section'><h3>📈 分组分析</h3>"
        for group in group_analysis[:3]:  # 最多显示3个分组
            dist_items = group.get("distribution", [])[:8]
            dist_html = "".join([
                f"<div class='dist-item'><span class='dist-label'>{escape_html(d['value'])}</span><div class='dist-bar'><div class='dist-fill' style='width:{d['percentage']}%'></div></div><span class='dist-value'>{d['count']} ({d['percentage']}%)</span></div>"
                for d in dist_items
            ])
            group_html += f"""
            <div class="group-card">
                <h4>按 {escape_html(group['column'])} 分组</h4>
                <div class="distribution">{dist_html}</div>
            </div>
            """
        group_html += "</div>"

    # 建议
    recommendations = summary.get("recommendations", [])
    rec_html = ""
    if recommendations:
        rec_html = "<div class='recommendations'><h3>💡 分析建议</h3><ul>"
        for rec in recommendations:
            rec_html += f"<li>{escape_html(rec)}</li>"
        rec_html += "</ul></div>"

    # 数据表格预览
    table_preview = ""
    if table_data:
        headers_html = "".join([f"<th>{escape_html(h)}</th>" for h in headers])
        rows_html = ""
        for row in table_data[:50]:  # 最多显示50行
            cells = "".join([f"<td>{escape_html(cell)}</td>" for cell in row[:8]])  # 最多8列
            rows_html += f"<tr>{cells}</tr>"
        table_preview = f"""
        <div class="table-section">
            <h3>📋 数据预览 (前50行)</h3>
            <div class="table-wrapper">
                <table>
                    <thead><tr>{headers_html}</tr></thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
        </div>
        """

    # 完整的 HTML
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape_html(title)}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: {theme_config['bg']}; color: {theme_config['text']}; padding: 20px; line-height: 1.6; }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        h1 {{ font-size: 28px; margin-bottom: 8px; color: {theme_config['primary']}; }}
        h2 {{ font-size: 22px; margin: 24px 0 16px; color: {theme_config['text']}; }}
        h3 {{ font-size: 18px; margin: 20px 0 12px; color: {theme_config['text']}; }}
        h4 {{ font-size: 15px; margin-bottom: 8px; color: {theme_config['primary']}; }}
        .header {{ margin-bottom: 24px; padding-bottom: 16px; border-bottom: 3px solid {theme_config['primary']}; }}
        .subtitle {{ color: #666; font-size: 14px; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }}
        .stat-card {{ background: {theme_config['card_bg']}; padding: 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); display: flex; align-items: center; gap: 16px; }}
        .stat-icon {{ font-size: 32px; }}
        .stat-value {{ font-size: 28px; font-weight: 600; color: {theme_config['primary']}; }}
        .stat-label {{ font-size: 13px; color: #666; }}
        .columns-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }}
        .column-card {{ background: {theme_config['card_bg']}; padding: 16px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); }}
        .column-type {{ font-size: 12px; padding: 4px 8px; border-radius: 4px; display: inline-block; margin-bottom: 8px; }}
        .column-type.numeric {{ background: #e8f5e9; color: #2e7d32; }}
        .column-type.text {{ background: #e3f2fd; color: #1565c0; }}
        .column-stats {{ font-size: 13px; color: #555; }}
        .column-stats div {{ margin: 4px 0; }}
        .column-stats span {{ color: #888; }}
        .top-values {{ font-size: 12px; color: #888; margin: 8px 0 4px; }}
        .top-item {{ display: flex; justify-content: space-between; font-size: 12px; padding: 3px 0; border-bottom: 1px solid #eee; }}
        .top-item .count {{ color: {theme_config['primary']}; font-weight: 600; }}
        .group-section {{ background: {theme_config['card_bg']}; padding: 20px; border-radius: 12px; margin: 20px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .group-card {{ margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid #eee; }}
        .group-card:last-child {{ border-bottom: none; margin-bottom: 0; }}
        .distribution {{ margin-top: 12px; }}
        .dist-item {{ display: flex; align-items: center; gap: 12px; margin: 6px 0; font-size: 13px; }}
        .dist-label {{ min-width: 100px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
        .dist-bar {{ flex: 1; height: 16px; background: #eee; border-radius: 8px; overflow: hidden; }}
        .dist-fill {{ height: 100%; background: linear-gradient(90deg, {theme_config['primary']}, {theme_config['secondary']}); border-radius: 8px; }}
        .dist-value {{ min-width: 80px; text-align: right; color: #666; }}
        .recommendations {{ background: {theme_config['card_bg']}; padding: 20px; border-radius: 12px; margin: 20px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1); border-left: 4px solid {theme_config['primary']}; }}
        .recommendations ul {{ margin-left: 20px; }}
        .recommendations li {{ margin: 8px 0; color: #555; }}
        .table-section {{ background: {theme_config['card_bg']}; padding: 20px; border-radius: 12px; margin: 20px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .table-wrapper {{ overflow-x: auto; max-height: 500px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
        th {{ background: {theme_config['primary']}; color: white; padding: 12px; text-align: left; position: sticky; top: 0; }}
        td {{ padding: 10px 12px; border-bottom: 1px solid #eee; white-space: nowrap; }}
        tr:nth-child(even) {{ background: #f8f9fa; }}
        tr:hover {{ background: #e8f4fc; }}
        .footer {{ text-align: center; padding: 20px; color: #999; font-size: 12px; }}
        @media (max-width: 768px) {{ body {{ padding: 12px; }} .stat-card {{ padding: 14px; }} .stat-value {{ font-size: 22px; }} }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{escape_html(title)}</h1>
            <div class="subtitle">数据来源: {escape_html(sheet_name)} | 生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>

        {overview_html}

        <h2>📊 列分析</h2>
        {columns_html}

        {group_html}

        {rec_html}

        {table_preview}

        <div class="footer">Generated with Excel Visualizer</div>
    </div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def main():
    parser = argparse.ArgumentParser(description="生成数据分析报告")
    parser.add_argument("data_json", help="原始数据 JSON 文件")
    parser.add_argument("analysis_json", help="分析结果 JSON 文件")
    parser.add_argument("output_html", help="输出 HTML 文件路径")
    parser.add_argument("--title", help="报告标题")
    parser.add_argument("--theme", default="blue", choices=["blue", "green", "dark", "light"], help="主题风格")

    args = parser.parse_args()

    # 读取数据
    if not os.path.exists(args.data_json):
        print(json.dumps({"error": f"数据文件不存在: {args.data_json}"}))
        sys.exit(1)
    if not os.path.exists(args.analysis_json):
        print(json.dumps({"error": f"分析文件不存在: {args.analysis_json}"}))
        sys.exit(1)

    try:
        with open(args.data_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        with open(args.analysis_json, "r", encoding="utf-8") as f:
            analysis = json.load(f)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON 解析失败: {str(e)}"}))
        sys.exit(1)

    # 生成报告
    try:
        output_path = generate_report_html(data, analysis, args.output_html, args.title, args.theme)
        print(json.dumps({"success": True, "output": output_path}))
    except Exception as e:
        print(json.dumps({"error": f"生成报告失败: {str(e)}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
