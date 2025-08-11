from datetime import datetime

def get_12_months(input_date_str: str) -> list:
    """
    根据输入日期（YYYY-MM-DD），生成“所选月往前推11个月”的12个月列表（YYYY-MM格式）
    """
    # 解析输入日期
    input_date = datetime.strptime(input_date_str, "%Y-%m-%d")
    result = []
    
    for i in range(12):
        # 计算往前推 i 个月的日期（i=0是当前月，i=11是往前推11个月）
        year = input_date.year
        month = input_date.month - i
        
        # 处理月份为0或负数（跨年情况）
        if month <= 0:
            year -= 1
            month += 12
        
        # 格式化为 YYYY-MM
        result.append(f"{year}-{month:02d}")
    
    # 按“从旧到新”排序（如2023-02, 2023-03 ... 2024-01）
    return result[::-1]