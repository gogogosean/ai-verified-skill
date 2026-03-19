#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交互式配置脚本 - 让用户选择统计维度和展示选项
用法: python interactive_config.py <分析JSON>
"""

import sys
import json
import os
import io

# 设置标准输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def print_options(title, options, extra_info=None):
    """打印选项菜单"""
    print(f"\n{'='*50}")
    print(f"  {title}")
    print('='*50)
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt['label']}")
        if 'desc' in opt:
            print(f"     {opt['desc']}")
    if extra_info:
        print(f"\n{extra_info}")
    print()


def get_user_choice(max_choice):
    """获取用户选择"""
    while True:
        try:
            choice = input("请输入选项编号 (输入 q 退出): ").strip()
            if choice.lower() == 'q':
                return None
            num = int(choice)
            if 1 <= num <= max_choice:
                return num
            else:
                print(f"⚠️  请输入 1-{max_choice} 之间的数字")
        except ValueError:
            print("⚠️  请输入有效的数字")


def interactive_config(analysis):
    """交互式配置流程"""
    print("\n🔧 数据分析配置向导")
    print("="*50)

    config = {
        "theme": "blue",
        "primary_group": None,
        "secondary_group": None,
        "show_pie": True,
        "show_trend": True,
        "max_category_items": 10,
        "show_table": True,
        "table_rows": 30
    }

    group_analysis = analysis.get("group_analysis", [])

    # ====== 1. 选择主题 ======
    themes = [
        {"label": "蓝色专业风格 (blue)", "value": "blue"},
        {"label": "绿色清新风格 (green)", "value": "green"},
        {"label": "深色炫酷风格 (dark)", "value": "dark"}
    ]

    print_options("请选择主题风格", themes)
    choice = get_user_choice(len(themes))
    if choice is None:
        return None
    config["theme"] = themes[choice - 1]["value"]
    print(f"✅ 已选择: {themes[choice-1]['label']}")

    # ====== 2. 选择主分组 ======
    if not group_analysis:
        print("\n⚠️  未发现可分组的字段，将使用默认设置")
    else:
        group_options = [
            {"label": g["column"], "desc": f"{g['unique_values']} 个唯一值"}
            for g in group_analysis[:10]
        ]

        print_options("请选择主要分组维度（左侧栏）", group_options)
        print("  0. 不显示左侧栏")
        print()

        while True:
            try:
                choice = input("请输入选项编号: ").strip()
                num = int(choice)
                if 0 <= num <= len(group_options):
                    break
                print(f"⚠️  请输入 0-{len(group_options)} 之间的数字")
            except ValueError:
                print("⚠️  请输入有效的数字")

        if num > 0:
            config["primary_group"] = group_analysis[num - 1]["column"]
            print(f"✅ 已选择: {group_options[num-1]['label']}")
        else:
            config["primary_group"] = None

    # ====== 3. 选择饼图分组 ======
    remaining_groups = [g for g in group_analysis if g["column"] != config["primary_group"]]

    if remaining_groups:
        pie_options = [
            {"label": g["column"], "desc": f"{g['unique_values']} 个唯一值"}
            for g in remaining_groups[:8]
        ]

        print_options("请选择饼图分组维度（中间饼图）", pie_options)
        print("  0. 不显示饼图")
        print()

        while True:
            try:
                choice = input("请输入选项编号: ").strip()
                num = int(choice)
                if 0 <= num <= len(pie_options):
                    break
                print(f"⚠️  请输入 0-{len(pie_options)} 之间的数字")
            except ValueError:
                print("⚠️  请输入有效的数字")

        if num > 0:
            config["secondary_group"] = remaining_groups[num - 1]["column"]
            print(f"✅ 已选择: {pie_options[num-1]['label']}")
        else:
            config["show_pie"] = False
    else:
        config["show_pie"] = False

    # ====== 4. 选择柱状图/趋势图 ======
    columns = analysis.get("columns", [])
    time_columns = [c for c in columns if "时间" in c.get("name", "") or "时间" in c.get("name", "")]
    other_groups = [g for g in group_analysis if g["column"] not in [config["primary_group"], config["secondary_group"]]]

    trend_options = []
    if time_columns:
        trend_options.append({
            "label": f"时间趋势 ({time_columns[0]['name']})",
            "value": {"type": "time", "column": time_columns[0]["name"]}
        })

    for g in other_groups[:5]:
        trend_options.append({
            "label": f"分组统计 ({g['column']})",
            "value": {"type": "group", "column": g["column"]}
        })

    if trend_options:
        print_options("请选择柱状图/趋势图数据源（右侧）", trend_options)
        print("  0. 不显示柱状图")
        print()

        while True:
            try:
                choice = input("请输入选项编号: ").strip()
                num = int(choice)
                if 0 <= num <= len(trend_options):
                    break
                print(f"⚠️  请输入 0-{len(trend_options)} 之间的数字")
            except ValueError:
                print("⚠️  请输入有效的数字")

        if num > 0:
            config["trend_source"] = trend_options[num - 1]["value"]
            print(f"✅ 已选择: {trend_options[num-1]['label']}")
        else:
            config["show_trend"] = False

    # ====== 5. 显示数据条数 ======
    print("\n" + "="*50)
    print("  配置完成！")
    print("="*50)
    print(f"\n📊 当前配置:")
    print(f"   主题: {config['theme']}")
    print(f"   主分组: {config['primary_group'] or '不显示'}")
    print(f"   饼图: {'是' if config['show_pie'] else '否'}")
    print(f"   柱状图: {'是' if config['show_trend'] else '否'}")

    return config


def main():
    if len(sys.argv) < 2:
        print("用法: python interactive_config.py <分析JSON>")
        sys.exit(1)

    analysis_file = sys.argv[1]

    if not os.path.exists(analysis_file):
        print(json.dumps({"error": f"文件不存在: {analysis_file}"}))
        sys.exit(1)

    try:
        with open(analysis_file, "r", encoding="utf-8") as f:
            analysis = json.load(f)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON 解析失败: {str(e)}"}))
        sys.exit(1)

    config = interactive_config(analysis)

    if config:
        print("\n" + "="*50)
        # 输出 JSON 格式的配置，供其他脚本使用
        print(json.dumps(config, ensure_ascii=False))
    else:
        print("\n❌ 配置已取消")
        sys.exit(0)


if __name__ == "__main__":
    main()
