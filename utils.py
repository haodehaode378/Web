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
    

def get_first_day_of_current_month(date_str=None):
    # 如果提供了日期字符串，转换为日期对象，否则使用当前日期
    if date_str:
        current_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        current_date = datetime.now().date()
    
    # 将日期的日份替换为1，即得到当月第一天
    first_day = current_date.replace(day=1)
    return first_day

def get_first_day_of_next_month(date_str=None):
    # 如果提供了日期字符串，转换为日期对象，否则使用当前日期
    if date_str:
        current_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        current_date = datetime.now().date()
    
    # 计算下个月1日
    if current_date.month == 12:
        # 12月的下个月是次年1月
        next_month_first = current_date.replace(year=current_date.year + 1, month=1, day=1)
    else:
        # 其他月份直接加1个月
        next_month_first = current_date.replace(month=current_date.month + 1, day=1)
    
    return next_month_first
