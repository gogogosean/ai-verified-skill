#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据分析脚本 - 对 Excel/CSV 数据进行统计分析
用法: python analyze_data.py <数据JSON文件>
"""

import sys
import json
import os
import io
from collections import Counter
from pathlib import Path

# 设置标准输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


def is_numeric(value):
    """判断值是否为数值"""
    if value is None or value == '':
        return False
    try:
        float(str(value).replace(',', '').replace('%', ''))
        return True
    except (ValueError, TypeError):
        return False


def parse_numeric(value):
    """解析数值"""
    if value is None or value == '':
        return None
    try:
        return float(str(value).replace(',', '').replace('%', ''))
    except (ValueError, TypeError):
        return None


def analyze_column(headers, data, col_idx):
    """分析单列数据"""
    column_name = headers[col_idx] if col_idx < len(headers) else f"列{col_idx}"
    values = [row[col_idx] if col_idx < len(row) else None for row in data]

    # 过滤空值
    non_empty = [v for v in values if v is not None and v != '']
    empty_count = len(values) - len(non_empty)

    result = {
        "name": column_name,
        "total_count": len(values),
        "empty_count": empty_count,
        "unique_count": len(set(str(v) for v in non_empty)) if non_empty else 0
    }

    # 判断列类型
    numeric_values = [parse_numeric(v) for v in non_empty]
    numeric_count = sum(1 for v in numeric_values if v is not None)

    if numeric_count > len(non_empty) * 0.5:  # 超过50%为数值，则认为是数值列
        result["type"] = "numeric"
        valid_numerics = [v for v in numeric_values if v is not None]
        if valid_numerics:
            result["stats"] = {
                "min": min(valid_numerics),
                "max": max(valid_numerics),
                "sum": sum(valid_numerics),
                "avg": sum(valid_numerics) / len(valid_numerics),
                "count": len(valid_numerics)
            }
            if HAS_NUMPY:
                result["stats"]["median"] = float(np.median(valid_numerics))
                result["stats"]["std"] = float(np.std(valid_numerics))
    else:
        result["type"] = "text"
        # 文本列统计
        if non_empty:
            counter = Counter(str(v) for v in non_empty)
            top_values = counter.most_common(10)
            result["top_values"] = [
                {"value": v, "count": c} for v, c in top_values
            ]
            result["most_common"] = top_values[0][0] if top_values else None

    return result


def group_analysis(headers, data):
    """分组分析 - 找出可以进行分组的列"""
    groupable = []

    for col_idx, header in enumerate(headers):
        values = [row[col_idx] if col_idx < len(row) else None for row in data]
        non_empty = [v for v in values if v is not None and v != '']

        if not non_empty:
            continue

        unique_count = len(set(str(v) for v in non_empty))
        total_count = len(non_empty)

        # 适合分组的列：唯一值数量适中（2-50个），且不是ID类
        if 2 <= unique_count <= 50:
            # 检查是否是ID类（全是数字或像ID）
            is_id_like = all(str(v).isdigit() or len(str(v)) > 20 for v in non_empty[:100] if len(non_empty) > 0)

            if not is_id_like:
                counter = Counter(str(v) for v in non_empty)
                groupable.append({
                    "column": header,
                    "column_index": col_idx,
                    "unique_values": unique_count,
                    "distribution": [
                        {"value": v, "count": c, "percentage": round(c / total_count * 100, 1)}
                        for v, c in counter.most_common(20)
                    ]
                })

    return groupable


def detect_data_patterns(headers, data):
    """检测数据模式"""
    patterns = []

    # 检测IP列
    ip_pattern = []
    for col_idx, header in enumerate(headers):
        if 'ip' in str(header).lower() or 'IP' in str(header):
            ip_pattern.append(header)

    if ip_pattern:
        patterns.append({
            "type": "ip_address",
            "description": f"检测到 IP 地址列: {', '.join(ip_pattern)}"
        })

    # 检测状态列
    status_columns = []
    for col_idx, header in enumerate(headers):
        header_lower = str(header).lower()
        if '状态' in header or 'status' in header_lower:
            values = [row[col_idx] for row in data[:50] if col_idx < len(row)]
            unique_status = list(set(v for v in values if v))
            status_columns.append({
                "column": header,
                "values": unique_status
            })

    if status_columns:
        patterns.append({
            "type": "status",
            "description": f"检测到状态列",
            "details": status_columns
        })

    # 检测日期列
    date_columns = []
    for col_idx, header in enumerate(headers):
        header_lower = str(header).lower()
        if '时间' in header or 'date' in header_lower or '时间' in header_lower:
            date_columns.append(header)

    if date_columns:
        patterns.append({
            "type": "date",
            "description": f"检测到日期/时间列: {', '.join(date_columns)}"
        })

    return patterns


def full_analysis(data):
    """完整的数据分析"""
    headers = data.get("headers", [])
    table_data = data.get("data", [])

    if not headers or not table_data:
        return {"error": "数据为空"}

    result = {
        "overview": {
            "total_rows": len(table_data),
            "total_columns": len(headers),
            "memory_usage_estimate": sys.getsizeof(str(table_data)) // 1024  # KB
        },
        "columns": [],
        "group_analysis": [],
        "patterns": []
    }

    # 分析每一列
    for col_idx in range(len(headers)):
        col_analysis = analyze_column(headers, table_data, col_idx)
        result["columns"].append(col_analysis)

    # 分组分析
    result["group_analysis"] = group_analysis(headers, table_data)

    # 数据模式检测
    result["patterns"] = detect_data_patterns(headers, table_data)

    # 总结
    numeric_cols = [c for c in result["columns"] if c.get("type") == "numeric"]
    text_cols = [c for c in result["columns"] if c.get("type") == "text"]

    # 检测是否有时间列
    time_columns = [p for p in result["patterns"] if p.get("type") == "date"]
    has_time_column = len(time_columns) > 0
    time_column_names = []
    if has_time_column:
        for p in time_columns:
            if "details" in p:
                for d in p["details"]:
                    time_column_names.append(d.get("column", ""))

    result["summary"] = {
        "numeric_columns": len(numeric_cols),
        "text_columns": len(text_cols),
        "columns_with_empty": sum(1 for c in result["columns"] if c.get("empty_count", 0) > 0),
        "has_time_column": has_time_column,
        "time_column_names": time_column_names,
        "recommendations": generate_recommendations(result)
    }

    return result


def generate_recommendations(analysis):
    """生成分析建议"""
    recommendations = []

    # 检查缺失值
    for col in analysis["columns"]:
        if col.get("empty_count", 0) > 0:
            pct = col["empty_count"] / col["total_count"] * 100
            if pct > 10:
                recommendations.append(f"列 '{col['name']}' 有 {pct:.1f}% 的空值，建议检查数据完整性")

    # 检查数值列的异常值
    for col in analysis["columns"]:
        if col.get("type") == "numeric" and col.get("stats"):
            stats = col["stats"]
            if "max" in stats and "min" in stats:
                if stats["max"] > stats["min"] * 1000:
                    recommendations.append(f"列 '{col['name']}' 数值范围较大，可能存在异常值")

    # 分组建议
    if analysis["group_analysis"]:
        top_group = analysis["group_analysis"][0]
        recommendations.append(f"建议按 '{top_group['column']}' 分组分析，该列有 {top_group['unique_values']} 个不同值")

    return recommendations


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python analyze_data.py <数据JSON文件>"}))
        sys.exit(1)

    data_file = sys.argv[1]

    if not os.path.exists(data_file):
        print(json.dumps({"error": f"数据文件不存在: {data_file}"}))
        sys.exit(1)

    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON 解析失败: {str(e)}"}))
        sys.exit(1)

    if "error" in data:
        print(json.dumps(data))
        sys.exit(1)

    # 执行分析
    result = full_analysis(data)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
