#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成仪表盘风格的 HTML 数据报告
用法: python generate_dashboard.py <数据JSON> <分析JSON> <输出HTML路径> [选项]
"""

import sys
import json
import os
import argparse
from pathlib import Path
import io

# 设置标准输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def escape_html(text):
    """转义 HTML 特殊字符"""
    if text is None:
        return ""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def get_color_palette():
    """获取配色方案"""
    return [
        "#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6",
        "#1abc9c", "#34495e", "#e67e22", "#95a5a6", "#d35400"
    ]


def generate_dashboard_html(data, analysis, output_path, title=None, theme="blue"):
    """生成仪表盘风格的 HTML"""

    # 主题配色
    themes = {
        "blue": {
            "primary": "#3498db", "secondary": "#2980b9", "success": "#27ae60",
            "warning": "#f39c12", "danger": "#e74c3c", "dark": "#2c3e50",
            "light": "#ecf0f1", "bg": "#f5f7fa", "card_bg": "#ffffff"
        },
        "green": {
            "primary": "#2ecc71", "secondary": "#27ae60", "success": "#27ae60",
            "warning": "#f1c40f", "danger": "#e74c3c", "dark": "#1a5e20",
            "light": "#e8f5e9", "bg": "#f5f7fa", "card_bg": "#ffffff"
        },
        "dark": {
            "primary": "#e94560", "secondary": "#ff6b6b", "success": "#00d2d3",
            "warning": "#feca57", "danger": "#ff6b6b", "dark": "#1a1a2e",
            "light": "#2a2a4a", "bg": "#1a1a2e", "card_bg": "#16213e"
        }
    }

    theme_config = themes.get(theme, themes["blue"])

    headers = data.get("headers", [])
    table_data = data.get("data", [])
    sheet_name = data.get("sheet_name", data.get("type", ""))

    # 页面标题
    if not title:
        title = f"数据仪表盘 - {sheet_name}"

    overview = analysis.get("overview", {})
    columns = analysis.get("columns", [])
    group_analysis = analysis.get("group_analysis", [])
    summary = analysis.get("summary", {})

    # ====== 统计卡片数据 ======
    total_rows = overview.get("total_rows", 0)
    total_cols = overview.get("total_columns", 0)

    # 找出最适合展示的分类列
    main_category = group_analysis[0] if group_analysis else None

    # 计算数值列的总和
    numeric_sum = 0
    for col in columns:
        if col.get("type") == "numeric" and col.get("stats"):
            numeric_sum += col["stats"].get("sum", 0)

    # ====== 顶部统计卡片 ======
    cards_html = f"""
    <div class="stats-cards">
        <div class="stat-card primary">
            <div class="stat-icon">📊</div>
            <div class="stat-info">
                <div class="stat-value">{total_rows:,}</div>
                <div class="stat-label">总记录数</div>
            </div>
        </div>
        <div class="stat-card success">
            <div class="stat-icon">📋</div>
            <div class="stat-info">
                <div class="stat-value">{total_cols}</div>
                <div class="stat-label">数据列数</div>
            </div>
        </div>
        <div class="stat-card warning">
            <div class="stat-icon">📁</div>
            <div class="stat-info">
                <div class="stat-value">{len(group_analysis)}</div>
                <div class="stat-label">可分组字段</div>
            </div>
        </div>
        <div class="stat-card danger">
            <div class="stat-icon">🔢</div>
            <div class="stat-info">
                <div class="stat-value">{format_number(numeric_sum)}</div>
                <div class="stat-label">数值总和</div>
            </div>
        </div>
    </div>
    """

    # ====== 左侧分类列表 ======
    category_html = ""
    if main_category:
        dist = main_category.get("distribution", [])[:8]
        max_count = dist[0]["count"] if dist else 1
        colors = get_color_palette()

        items_html = ""
        for i, d in enumerate(dist):
            pct = (d["count"] / max_count) * 100
            items_html += f"""
            <div class="category-item">
                <div class="category-header">
                    <span class="category-name">{escape_html(str(d['value']))}</span>
                    <span class="category-count">{d['count']} ({d['percentage']}%)</span>
                </div>
                <div class="category-bar">
                    <div class="category-fill" style="width: {pct}%; background: {colors[i % len(colors)]}"></div>
                </div>
            </div>
            """

        category_html = f"""
        <div class="card">
            <div class="card-header">
                <h3>{escape_html(main_category['column'])}</h3>
                <span class="badge">{main_category['unique_values']} 项</span>
            </div>
            <div class="card-body">
                {items_html}
            </div>
        </div>
        """

    # ====== 中间饼图数据 ======
    # 找出第二个分组作为饼图数据
    pie_html = ""
    if len(group_analysis) > 1:
        second_group = group_analysis[1]
        dist = second_group.get("distribution", [])[:6]
        colors = get_color_palette()

        pie_labels = json.dumps([str(d["value"]) for d in dist])
        pie_data = json.dumps([d["count"] for d in dist])
        pie_colors = json.dumps(colors[:len(dist)])

        pie_html = f"""
        <div class="card">
            <div class="card-header">
                <h3>{escape_html(second_group['column'])} 分布</h3>
            </div>
            <div class="card-body chart-container">
                <canvas id="pieChart"></canvas>
            </div>
        </div>
        <script>
            new Chart(document.getElementById('pieChart'), {{
                type: 'doughnut',
                data: {{
                    labels: {pie_labels},
                    datasets: [{{
                        data: {pie_data},
                        backgroundColor: {pie_colors},
                        borderWidth: 0
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ position: 'bottom', labels: {{ padding: 15, usePointStyle: true }} }}
                    }}
                }}
            }});
        </script>
        """

    # ====== 右侧柱状图 ======
    # 尝试从文本列中提取时间趋势
    trend_html = ""
    for col in columns:
        col_name = str(col.get("name", ""))
        if "时间" in col_name or "时间" in col_name or "date" in col_name.lower():
            top_values = col.get("top_values", [])[:12]
            if len(top_values) >= 3:
                labels = json.dumps([str(v["value"])[:10] for v in top_values])
                values = json.dumps([v["count"] for v in top_values])

                trend_html = f"""
                <div class="card">
                    <div class="card-header">
                        <h3>{escape_html(col_name)} 趋势</h3>
                    </div>
                    <div class="card-body chart-container">
                        <canvas id="trendChart"></canvas>
                    </div>
                </div>
                <script>
                    new Chart(document.getElementById('trendChart'), {{
                        type: 'bar',
                        data: {{
                            labels: {labels},
                            datasets: [{{
                                label: '数量',
                                data: {values},
                                backgroundColor: '{theme_config["primary"]}',
                                borderRadius: 4
                            }}]
                        }},
                        options: {{
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {{ legend: {{ display: false }} }},
                            scales: {{
                                y: {{ beginAtZero: true }},
                                x: {{ ticks: {{ maxRotation: 45 }} }}
                            }}
                        }}
                    }});
                </script>
                """
            break

    # 如果没有时间列，用第一个分组的分布做柱状图
    if not trend_html and main_category:
        dist = main_category.get("distribution", [])[:10]
        if len(dist) >= 3:
            labels = json.dumps([str(d["value"]) for d in dist])
            values = json.dumps([d["count"] for d in dist])

            trend_html = f"""
            <div class="card">
                <div class="card-header">
                    <h3>{escape_html(main_category['column'])} 统计</h3>
                </div>
                <div class="card-body chart-container">
                    <canvas id="trendChart"></canvas>
                </div>
            </div>
            <script>
                new Chart(document.getElementById('trendChart'), {{
                    type: 'bar',
                    data: {{
                        labels: {labels},
                        datasets: [{{
                            label: '数量',
                            data: {values},
                            backgroundColor: '{theme_config["primary"]}',
                            borderRadius: 4
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        indexAxis: 'y',
                        plugins: {{ legend: {{ display: false }} }}
                    }}
                }});
            </script>
            """

    # ====== 底部数据表格 ======
    table_html = ""
    if table_data:
        # 只显示前10列
        display_headers = headers[:10]
        header_html = "".join([f"<th>{escape_html(h)}</th>" for h in display_headers])

        rows_html = ""
        for row in table_data[:30]:  # 最多30行
            cells = "".join([f"<td>{escape_html(str(cell))[:50]}</td>" for cell in row[:10]])
            rows_html += f"<tr>{cells}</tr>"

        table_html = f"""
        <div class="card full-width">
            <div class="card-header">
                <h3>📋 数据详情</h3>
                <span class="badge">共 {len(table_data)} 条</span>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>{header_html}</tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>
        </div>
        """

    # ====== 完整 HTML ======
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape_html(title)}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: {theme_config['bg']};
            color: {theme_config['dark']};
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{ max-width: 1600px; margin: 0 auto; }}

        /* 页面标题 */
        .page-header {{
            margin-bottom: 24px;
        }}
        .page-header h1 {{
            font-size: 28px;
            font-weight: 600;
            color: {theme_config['primary']};
            margin-bottom: 4px;
        }}
        .page-header .subtitle {{
            color: #666;
            font-size: 14px;
        }}

        /* 统计卡片 */
        .stats-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .stat-card {{
            background: {theme_config['card_bg']};
            border-radius: 12px;
            padding: 20px;
            display: flex;
            align-items: center;
            gap: 16px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            border-left: 4px solid {theme_config['primary']};
        }}
        .stat-card.success {{ border-left-color: {theme_config['success']}; }}
        .stat-card.warning {{ border-left-color: {theme_config['warning']}; }}
        .stat-card.danger {{ border-left-color: {theme_config['danger']}; }}
        .stat-icon {{ font-size: 36px; }}
        .stat-value {{ font-size: 32px; font-weight: 700; color: {theme_config['dark']}; }}
        .stat-label {{ font-size: 13px; color: #888; }}

        /* 卡片网格 */
        .dashboard-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 24px;
        }}
        .card {{
            background: {theme_config['card_bg']};
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            overflow: hidden;
        }}
        .card.full-width {{ grid-column: 1 / -1; }}
        .card-header {{
            padding: 16px 20px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .card-header h3 {{ font-size: 16px; font-weight: 600; color: {theme_config['dark']}; }}
        .badge {{
            background: {theme_config['primary']};
            color: white;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
        }}
        .card-body {{ padding: 20px; }}

        /* 分类列表 */
        .category-item {{ margin-bottom: 14px; }}
        .category-item:last-child {{ margin-bottom: 0; }}
        .category-header {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 6px;
            font-size: 13px;
        }}
        .category-name {{ font-weight: 500; }}
        .category-count {{ color: #888; }}
        .category-bar {{
            height: 8px;
            background: #eee;
            border-radius: 4px;
            overflow: hidden;
        }}
        .category-fill {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.3s ease;
        }}

        /* 图表容器 */
        .chart-container {{
            height: 250px;
            position: relative;
        }}

        /* 表格 */
        .table-wrapper {{
            overflow-x: auto;
            max-height: 400px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        th {{
            background: {theme_config['primary']};
            color: white;
            padding: 12px 14px;
            text-align: left;
            font-weight: 500;
            position: sticky;
            top: 0;
            white-space: nowrap;
        }}
        td {{
            padding: 10px 14px;
            border-bottom: 1px solid #eee;
            white-space: nowrap;
            max-width: 200px;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        tr:nth-child(even) {{ background: #fafafa; }}
        tr:hover {{ background: #f5f5f5; }}

        /* 响应式 */
        @media (max-width: 1200px) {{
            .dashboard-grid {{ grid-template-columns: 1fr 1fr; }}
        }}
        @media (max-width: 768px) {{
            body {{ padding: 12px; }}
            .dashboard-grid {{ grid-template-columns: 1fr; }}
            .stat-card {{ padding: 16px; }}
            .stat-value {{ font-size: 24px; }}
        }}

        /* 页脚 */
        .footer {{
            text-align: center;
            padding: 20px;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="page-header">
            <h1>{escape_html(title)}</h1>
            <div class="subtitle">数据来源: {escape_html(sheet_name)} | 生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>

        {cards_html}

        <div class="dashboard-grid">
            {category_html}
            {pie_html}
            {trend_html}
        </div>

        {table_html}

        <div class="footer">
            Generated with Excel Visualizer
        </div>
    </div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def format_number(n):
    """格式化数字"""
    if n is None or n == 0:
        return "0"
    if isinstance(n, float):
        if abs(n) >= 1000000:
            return f"{n/1000000:.1f}M"
        elif abs(n) >= 1000:
            return f"{n/1000:.1f}K"
    return str(n)


def main():
    parser = argparse.ArgumentParser(description="生成仪表盘报告")
    parser.add_argument("data_json", help="原始数据 JSON 文件")
    parser.add_argument("analysis_json", help="分析结果 JSON 文件")
    parser.add_argument("output_html", help="输出 HTML 文件路径")
    parser.add_argument("--title", help="报告标题")
    parser.add_argument("--theme", default="blue", choices=["blue", "green", "dark"], help="主题风格")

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
        output_path = generate_dashboard_html(data, analysis, args.output_html, args.title, args.theme)
        print(json.dumps({"success": True, "output": output_path}))
    except Exception as e:
        print(json.dumps({"error": f"生成报告失败: {str(e)}"}))
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
