import pymysql
from datetime import datetime
import calendar
import sys
from typing import Dict, Any
from decimal import Decimal

def calculate_repair_rate_history (board_code: str, end_date_str: str = "", months: int = 12) -> Dict[str, Any]:
    if not end_date_str:
        end_date = datetime.now().date()
    else:
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()

    results = {
        "board_id": board_code,
        "ERI": {"numerator": [], "denominator": [], "rate": []},
        "YRR": {"numerator": [], "denominator": [], "rate": []},
        "LTR": {"numerator": [], "denominator": [], "rate": []},
        "FR": {"numerator": [], "denominator": [], "rate": []}
    }

    # 计算从结束日期前 (months-1) 个月到结束日期的数据
    for i in range(months-1, -1, -1):
        current_date = subtract_months(end_date, i)
        rates = calculate_repair_rate(board_code, current_date.strftime('%Y-%m-%d'))
        
        # 添加各类型的数据
        for rate_type in ["ERI", "YRR", "LTR", "FR"]:
            results[rate_type]["numerator"].append(rates[rate_type]["numerator"])
            results[rate_type]["denominator"].append(rates[rate_type]["denominator"])
            results[rate_type]["rate"].append(rates[rate_type]["rate"])

    return results
def calculate_repair_rate(board_code, end_date):
    conn = None
    try:
        # 连接到MySQL数据库
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='123456',
            database='三江',
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )

        with conn.cursor() as cursor:
            # 验证输入的日期格式
            try:
                end_date_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                print("错误：日期格式应为YYYY-MM-DD,例如 2023-10-01")
                return None

            # 计算各时间段的起始和结束日期
            periods = {
                'ERI': {
                    'start': subtract_months(end_date_dt, 6),
                    'end': subtract_months(end_date_dt, 1)
                },                
                'YRR': {
                    'start': subtract_months(end_date_dt, 18),
                    'end': subtract_months(end_date_dt, 7)
                },
                'LTR': {
                    'start': subtract_months(end_date_dt, 35),
                    'end': subtract_months(end_date_dt, 18)
                },
                'FR': {
                    'start': subtract_months(end_date_dt, 35),
                    'end': subtract_months(end_date_dt, 0) 
                }
            }

            results = {}

            # 计算每个时间段的返修率
            for period_name, dates in periods.items():
                # 查询分母：该时间段内生产的板件总数
                sql_denominator = """
                    SELECT COALESCE(SUM(quantity), 0) AS total
                    FROM material_stock
                    WHERE material_code = %s
                    AND date >= %s
                    AND date < %s
                """
                cursor.execute(sql_denominator, (board_code, dates['start'], dates['end']))
                denominator_result = cursor.fetchone()
                denominator = denominator_result['total'] if denominator_result else 0

                # 查询主要返修数
                if period_name == 'FR':
                    sql_numerator = """
                        SELECT COALESCE(SUM(count), 0) AS repaired
                        FROM repair_stats_sum
                        WHERE board_code = %s
                        AND category <> 'N/A'
                        AND repair_date >= %s
                        AND repair_date < %s
                        AND repair_date <= %s
                    """
                    cursor.execute(sql_numerator, (
                        board_code,
                        dates['start'],
                        dates['end'],
                        end_date_dt
                    ))
                else:
                    sql_numerator = """
                        SELECT COALESCE(SUM(count), 0) AS repaired
                        FROM repair_stats_sum
                        WHERE category = %s
                        AND board_code = %s
                        AND repair_date >= %s
                        AND repair_date < %s
                        AND repair_date <= %s
                    """
                    cursor.execute(sql_numerator, (
                        period_name,
                        board_code,
                        dates['start'],
                        dates['end'],
                        end_date_dt
                    ))
                
                numerator_result = cursor.fetchone()
                numerator = numerator_result['repaired'] if numerator_result else 0
                
                # 查询N/A类别的返修数（所有类型都需要加上N/A的1/3）
                sql_na_numerator = """
                    SELECT COALESCE(SUM(count), 0) AS na_repaired
                    FROM repair_stats_sum
                    WHERE board_code = %s
                    AND category = 'N/A'
                    AND repair_date >= %s
                    AND repair_date < %s
                    AND repair_date <= %s
                """
                cursor.execute(sql_na_numerator, (
                    board_code,
                    dates['start'],
                    dates['end'],
                    end_date_dt
                ))
                
                na_numerator_result = cursor.fetchone()
                na_numerator = na_numerator_result['na_repaired'] if na_numerator_result else 0
                
                # 将N/A类别的1/3加到总返修数中
                numerator += na_numerator * Decimal('1')/Decimal('3')

                # 计算返修率（避免除零错误）
                if denominator > 0:
                    rate = (numerator / denominator) * 100
                else:
                    rate = 0

                results[period_name] = {
                    'numerator': int(numerator),
                    'denominator': int(denominator),
                    'rate': float(rate)
                }

            return results

    except pymysql.Error as e:
        print(f"数据库错误 (code {e.args[0]}): {e.args[1]}")
        return None
    except Exception as e:
        print(f"程序错误: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        if conn:
            conn.close()
def subtract_months(dt, months):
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


def validate_date(date_str):
    """验证日期格式是否正确"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("错误：请提供两个参数，分别为板件代码和截止日期（YYYY-MM-DD）")
        sys.exit(1)

    board_code = sys.argv[1].strip()
    end_date = sys.argv[2].strip()

    if not validate_date(end_date):
        print("错误：日期格式不正确，请使用YYYY-MM-DD格式，例如 2023-10-01")
        sys.exit(1)

    # 计算返修率
    rates = calculate_repair_rate(board_code, end_date)

    if rates:
        print(f"\n返修率计算结果:")
        print(f"1.ERI 1-6个月返修率: {rates['ERI']['rate']:.2f}% "
                f"(返修数: {rates['ERI']['numerator']}, 总生产数: {rates['ERI']['denominator']})")
        print(f"2.YRR 7-18个月返修率: {rates['YRR']['rate']:.2f}% "
                f"(返修数: {rates['YRR']['numerator']}, 总生产数: {rates['YRR']['denominator']})")
        print(f"3.LTR 19个月返修率: {rates['LTR']['rate']:.2f}% "
                f"(返修数: {rates['LTR']['numerator']}, 总生产数: {rates['LTR']['denominator']})")
        print(f"4.FR 截止日期前返修率: {rates['FR']['rate']:.2f}% "
                f"(返修数: {rates['FR']['numerator']}, 总生产数: {rates['FR']['denominator']})")
    else:
        print("未能计算出返修率，请检查输入和数据库连接。")