#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取 Excel 或 CSV 文件数据的脚本
用法: python read_data.py <文件路径> [sheet_name_or_index]
"""

import sys
import json
import os
import io
from pathlib import Path

# 设置标准输出编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

try:
    import openpyxl
except ImportError:
    print(json.dumps({"error": "请安装 openpyxl: pip install openpyxl"}))
    sys.exit(1)


def read_excel(file_path, sheet_name_or_index=None):
    """读取 Excel 文件"""
    try:
        wb = openpyxl.load_workbook(file_path, data_only=True)
    except Exception as e:
        return {"error": f"无法读取 Excel 文件: {str(e)}"}

    sheet_names = wb.sheetnames

    # 如果未指定 Sheet 且有多个 Sheet，返回 Sheet 列表供选择
    if sheet_name_or_index is None:
        if len(sheet_names) == 1:
            sheet = wb[sheet_names[0]]
        else:
            return {
                "type": "excel",
                "sheets": sheet_names,
                "message": "请指定要处理的 Sheet 名称或索引（0-based）"
            }
    else:
        # 根据名称或索引选择 Sheet
        try:
            # 尝试作为索引
            idx = int(sheet_name_or_index)
            if 0 <= idx < len(sheet_names):
                sheet = wb[sheet_names[idx]]
            else:
                return {"error": f"Sheet 索引 {idx} 超出范围，有效范围: 0-{len(sheet_names)-1}"}
        except ValueError:
            # 尝试作为名称
            if sheet_name_or_index in sheet_names:
                sheet = wb[sheet_name_or_index]
            else:
                return {"error": f"Sheet '{sheet_name_or_index}' 不存在，可用 Sheet: {sheet_names}"}

    # 读取数据
    data = []
    for row in sheet.iter_rows(values_only=True):
        data.append(list(row))

    wb.close()

    return {
        "type": "excel",
        "sheet_name": sheet.title,
        "rows": len(data),
        "columns": len(data[0]) if data else 0,
        "headers": data[0] if data else [],
        "data": data[1:] if len(data) > 1 else []
    }


def read_csv(file_path):
    """读取 CSV 文件"""
    try:
        import csv
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            data = list(reader)
    except UnicodeDecodeError:
        # 尝试其他编码
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                reader = csv.reader(f)
                data = list(reader)
        except Exception as e:
            return {"error": f"无法读取 CSV 文件 (GBK 编码也失败): {str(e)}"}
    except Exception as e:
        return {"error": f"无法读取 CSV 文件: {str(e)}"}

    if not data:
        return {"error": "CSV 文件为空"}

    # 检测真正的表头：查找包含常见表头关键词的行
    # 例如：目标端、下一跳、启用、备注 等
    header_keywords = ['目标端', '下一跳', '启用', '备注', 'ID', '名称', '类型', '状态',
                       'destination', 'next hop', 'enable', 'remark', 'name', 'type', 'status']

    # 跳过元数据行（通常是前几行，包含冒号后的值）
    data_start = 0
    for i, row in enumerate(data[:5]):  # 只检查前5行
        if len(row) >= 3:
            # 检查是否有元数据特征（包含"："或"="且值看起来像元数据）
            is_metadata = False
            for cell in row[:3]:  # 只检查前几个单元格
                cell_str = str(cell).strip()
                if '：' in cell_str or ':' in cell_str:
                    # 检查冒号后面是否是值（不是关键词）
                    parts = cell_str.replace('：', ':').split(':')
                    if len(parts) >= 2 and parts[1].strip():
                        # 检查是否包含表头关键词
                        if not any(kw in parts[1] for kw in header_keywords):
                            is_metadata = True
                            break
            if is_metadata:
                data_start = i + 1

    # 如果还没找到表头，尝试根据内容特征判断
    if data_start == 0 and len(data) > 1:
        # 检查第一行是否像表头
        first_row = [str(cell).strip().lower() for cell in data[0]]
        if not any(kw.lower() in first_row for kw in header_keywords):
            # 可能是数据，表头在下一行
            data_start = 1

    headers = data[data_start] if data_start < len(data) else []
    table_data = data[data_start + 1:] if data_start + 1 < len(data) else []

    # 提取文件信息（用于标题等）
    file_info = {}
    for i in range(data_start):
        row = data[i]
        if len(row) >= 2:
            key = str(row[0]).strip().replace('：', ':').replace('：', '')
            if ':' in key:
                parts = key.split(':')
                file_info[parts[0].strip()] = parts[1].strip() if len(parts) > 1 else ""

    result = {
        "type": "csv",
        "rows": len(table_data),
        "columns": len(headers) if headers else 0,
        "headers": headers,
        "data": table_data
    }

    if file_info:
        result["file_info"] = file_info

    return result


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python read_data.py <文件路径> [sheet_name_or_index]"}))
        sys.exit(1)

    file_path = sys.argv[1]
    sheet_name_or_index = sys.argv[2] if len(sys.argv) > 2 else None

    # 验证文件存在
    if not os.path.exists(file_path):
        print(json.dumps({"error": f"文件不存在: {file_path}"}))
        sys.exit(1)

    # 获取文件扩展名
    ext = Path(file_path).suffix.lower()

    if ext in ['.xlsx', '.xls']:
        result = read_excel(file_path, sheet_name_or_index)
    elif ext == '.csv':
        result = read_csv(file_path)
    else:
        result = {"error": f"不支持的文件格式: {ext}，仅支持 .xlsx, .xls, .csv"}

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
