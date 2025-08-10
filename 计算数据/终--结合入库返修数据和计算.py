#!/usr/bin/env python
# -*- coding: utf-8 -*-
import pandas as pd
import pymysql
from datetime import datetime, timedelta
from pymysql import MySQLError
from db_utils import create_db_connection, close_db_connection
from config import DB_CONFIG, EXCEL_CONFIG,DB_CONFIG1

def create_repair_table(conn, table_name):
    """创建返修数据表（包含repair_date和result字段，category允许为null）"""
    create_sql = f"""
    CREATE TABLE IF NOT EXISTS `{table_name}` (
        `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
        `board_code` VARCHAR(255) COMMENT '对应Excel第23列',
        `repair_date` DATE COMMENT '对应Excel第11列',
        `count` INT COMMENT '对应Excel第12列',
        `production_date` DATE COMMENT '对应Excel第23列',
        category VARCHAR(20) NULL,  -- 明确允许为NULL
        import_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute(create_sql)
    except MySQLError as e:
        print(f"建表失败: {e}")

def get_valid_board_codes(conn):
    """从物料表获取有效board_code列表"""
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT board_code FROM material_stats_sum")
            valid_codes = [str(row[0]).strip() for row in cursor.fetchall() if row[0] is not None]
            print(f"从物料表获取到{len(valid_codes)}个有效board_code")
            return valid_codes
    except MySQLError as e:
        print(f"读取物料表失败: {e}")
        return []

def safe_int_convert(value):
    """安全转换值为整数"""
    try:
        return int(value)
    except (ValueError, TypeError):
        return None

def parse_date(date_str):
    """解析日期字符串，支持多种格式"""
    if not date_str or str(date_str).strip() == "":
        return None
    
    date_formats = ['%Y-%m-%d', '%Y/%m/%d', '%Y年%m月%d日', '%Y%m%d']
    for fmt in date_formats:
        try:
            return datetime.strptime(str(date_str).strip(), fmt)
        except ValueError:
            continue
    return None


def insert_repair_data(conn, table_name, excel_path, sheet_name, valid_codes):
    """处理并插入返修数据（category字段为null）"""
    try:
        # 读取Excel时包含第O列（索引14）作为repair_date
        df = pd.read_excel(
            excel_path,
            sheet_name=sheet_name,
            usecols=[10,11,14, 22],  # 包含O列（索引14）
            header=0
        )
        
        df.columns = ["repair_date_str","count","production_date_str" , "board_code"]
        total_rows = len(df)
        print(f"读取到返修数据共{total_rows}行（含O列数据）")

        # 数据清洗步骤
        df = df.dropna(subset=["board_code"])  # 过滤board_code为空的行
        print(f"过滤空board_code后剩余{len(df)}行")
        if df.empty:
            print("无有效board_code数据，终止处理")
            return

        # 处理board_code格式
        df["board_code"] = df["board_code"].astype(str).str.strip()

        # 转换数值列并过滤无效值
        df["count"] = df["count"].apply(safe_int_convert) 
        df = df.dropna(how="all", subset=["count"])
        print(f"过滤无效数值后剩余{len(df)}行")
        if df.empty:
            print("无有效数值数据，终止处理")
            return

        # 解析repair_date
        df["repair_date"] = df["repair_date_str"].apply(parse_date)
        # 保留原始字符串用于存储
        df["repair_date_str"] = df["repair_date_str"].astype(str).str.strip()

        df["production_date"] = df["production_date_str"].apply(parse_date)
        # 保留原始字符串用于存储
        df["production_date_str"] = df["production_date_str"].astype(str).str.strip()


        # 匹配有效board_code
        df = df[df["board_code"].isin(valid_codes)]
        print(f"匹配物料表后剩余{len(df)}行有效数据")
        if df.empty:
            print("无匹配物料表的数据，终止处理")
            return

        # 批量插入数据库（不包含category字段值，使其为null）
        records = [
            (row["board_code"], row["repair_date_str"], row["count"], row["production_date_str"])
            for _, row in df.iterrows()
        ]
        insert_sql = f"""
        INSERT INTO `{table_name}` (board_code, repair_date, count, production_date)
        VALUES (%s, %s, %s, %s)
        """
        with conn.cursor() as cursor:
            cursor.executemany(insert_sql, records)
            conn.commit()
        print(f"成功插入{len(records)}条数据到{table_name}表，所有category字段均为null")

    except MySQLError as e:
        print(f"数据库操作失败: {e}")
        conn.rollback()
    except Exception as e:
        print(f"数据处理错误: {e}")

def main():
    """主函数：建表→读取数据→入库"""
    conn = create_db_connection(
        DB_CONFIG["host"],
        DB_CONFIG["user"],
        DB_CONFIG["password"],
        DB_CONFIG["database"]
    )
    if not conn:
        return
    
    try:
        create_repair_table(conn, DB_CONFIG["repair_table"])
        valid_codes = get_valid_board_codes(conn)
        if not valid_codes:
            print("物料表无有效数据，无法继续")
            return

        insert_repair_data(
            conn,
            DB_CONFIG["repair_table"],
            EXCEL_CONFIG["path"],
            EXCEL_CONFIG["repair_sheet"],
            valid_codes
        )
    finally:
        close_db_connection(conn)


def update_category_in_repair_stats_sum():
    conn = None
    try:
        # 1. 建立数据库连接
        conn = pymysql.connect(
            host=DB_CONFIG1['host'],
            user=DB_CONFIG1['user'],
            password=DB_CONFIG1['password'],
            database=DB_CONFIG1['database'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        print("数据库连接成功")

        # 2. 查询需要的数据（仅查询计算 category 所需字段）
        query_sql = """
        SELECT id, repair_date, production_date 
        FROM repair_stats_sum;
        """
        with conn.cursor() as cursor:
            cursor.execute(query_sql)
            data = cursor.fetchall()
        df = pd.DataFrame(data)
        print(f"从 repair_stats_sum 表读取到 {len(df)} 条数据")

        if df.empty:
            print("表中无数据，无需处理")
            return

        # 3. 定义分类逻辑函数
        def get_category(row):
            # 处理 production_date 为空的情况
            if pd.isna(row['production_date']) or str(row['production_date']).strip() in ['', 'nan']:
                return 'N/A'
            
            try:
                # 解析生产日期
                production_date = pd.Timestamp(row['production_date'])
                
                # 解析返修日期并构造当月 1 号
                repair_date = pd.Timestamp(row['repair_date'])
                first_day_of_repair_month = pd.Timestamp(f"{repair_date.year}-{repair_date.month}-01")
                
                # 计算日期差
                date_diff = (first_day_of_repair_month - production_date).days
                
                # 分类判断
                if 0 < date_diff <= 180:
                    return 'ERI'
                elif 180 < date_diff <= 540:
                    return 'YRR'
                elif date_diff > 540:
                    return 'LTR'
                else:
                    return 'NA'
            except Exception as e:
                print(f"数据行 id={row['id']} 处理失败: {str(e)}")
                return 'NA'

        # 4. 应用分类逻辑
        df['category'] = df.apply(get_category, axis=1)

        # 5. 批量更新 category 字段
        update_sql = """
        UPDATE repair_stats_sum 
        SET category = %s 
        WHERE id = %s;
        """
        update_data = [(row['category'], row['id']) for _, row in df.iterrows()]
        
        with conn.cursor() as cursor:
            cursor.executemany(update_sql, update_data)
            conn.commit()
        print(f"成功更新 {len(update_data)} 条数据的 category 字段")

        # 6. 打印分类分布统计
        category_counts = df['category'].value_counts()
        print(f"分类结果分布: \n{category_counts}")

    except pymysql.MySQLError as e:
        print(f"数据库操作失败: {e}")
        if conn:
            conn.rollback()
    except Exception as e:
        print(f"处理过程中发生错误: {e}")
    finally:
        if conn:
            conn.close()
            print("数据库连接已关闭")

if __name__ == "__main__":
    main()
    update_category_in_repair_stats_sum()
