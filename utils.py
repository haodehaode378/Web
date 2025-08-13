from datetime import datetime
import calendar
from typing import Optional

def subtract_months(dt, months: int) -> datetime.date:
    """从给定日期减去指定的月份数，返回DATE对象"""
    # 计算新的年份和月份
    year = dt.year - (months // 12)
    month = dt.month - (months % 12)

    # 处理月份为负数的情况
    if month <= 0:
        year -= 1
        month += 12

    # 获取该月的最后一天
    last_day = calendar.monthrange(year, month)[1]
    day = min(dt.day, last_day)

    # 返回新日期（作为DATE对象）
    return datetime(year, month, day).date()


def validate_date(date_str: str) -> bool:
    """验证日期格式是否正确（YYYY-MM-DD）"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False