import pandas as pd
import pymysql
from datetime import datetime
from config import DB_CONFIG1

def create_new_repair_table():
    conn = None
    try:
        
        conn = pymysql.connect(
            host=DB_CONFIG1['host'],
            user=DB_CONFIG1['user'],
            password=DB_CONFIG1['password'],
            database=DB_CONFIG1['database'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = conn.cursor()
        print("数据库连接成功")

        # 创建新表，去掉year和month字段
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS new_repair_stats (
            id INT, 
            board_code VARCHAR(255), 
            `count` INT, 
            repair_date VARCHAR(255), 
            correct_the_production_date VARCHAR(255),
            import_time DATETIME, 
            category VARCHAR(20)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        cursor.execute(create_table_sql)
        conn.commit()
        print("新表创建成功（若不存在）")

        # 查询原表数据，去掉year和month字段相关查询
        query_sql = "SELECT id, board_code, `count`, repair_date, correct_the_production_date, import_time FROM repair_stats_eri;"
        cursor.execute(query_sql)
        data = cursor.fetchall()  # 获取所有数据
        df = pd.DataFrame(data)   # 转换为 DataFrame
        print(f"从原表读取到 {len(df)} 条数据")

        if df.empty:
            print("原表无数据，终止处理")
            return

        # 处理分类逻辑：(repair_date对应的当月1号 - correct_the_production_date) 计算日期差
        def get_category(row):
            # 1. correct_the_production_date为空 → 'wu'
            if pd.isna(row['correct_the_production_date']) or str(row['correct_the_production_date']).strip() in ['', 'nan']:
                return 'wu'
            
            try:
                # 3. 解析correct_the_production_date
                production_date = pd.Timestamp(row['correct_the_production_date'])
                
                # 4. 解析repair_date并构造当月1号
                repair_date = pd.Timestamp(row['repair_date'])
                first_day_of_repair_month = pd.Timestamp(f"{repair_date.year}-{repair_date.month}-01")
                
                # 5. 计算日期差
                date_diff = (first_day_of_repair_month - production_date).days
                
                # 6. 分类判断
                if 0 < date_diff <= 180:
                    return 'ERI'
                elif 180 < date_diff <= 540:
                    return 'YRR'
                elif date_diff > 540:
                    return 'LTR'
                else:
                    return 'NA'
                
            except Exception as e:
                print(f"数据行 {row['id']} 处理失败: {str(e)}")
                return 'NA'

        # 应用分类逻辑
        df['category'] = df.apply(get_category, axis=1)
        df['repair_date_dt'] = pd.to_datetime(df['repair_date'], errors='coerce')
        # 筛选出 repair_date 年份 >= 2023 的数据
        df = df[df['repair_date_dt'].dt.year >= 2023]
        # 清理临时列
        df.drop('repair_date_dt', axis=1, inplace=True)

        # 批量插入新表，去掉year和month字段相关插入
        insert_sql = """
        INSERT INTO new_repair_stats 
        (id, board_code, `count`, repair_date, correct_the_production_date, import_time, category)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        # 转换数据格式（处理 None 值）
        insert_data = []
        for _, row in df.iterrows():
            insert_data.append((
                row['id'],
                row['board_code'] if not pd.isna(row['board_code']) else None,
                row['count'] if not pd.isna(row['count']) else None,
                row['repair_date'] if not pd.isna(row['repair_date']) else None,
                row['correct_the_production_date'] if not pd.isna(row['correct_the_production_date']) else None,
                row['import_time'] if not pd.isna(row['import_time']) else None,
                row['category']
            ))
        
        cursor.executemany(insert_sql, insert_data)
        conn.commit()

        # 打印分类分布
        category_counts = df['category'].value_counts()
        print(f"分类结果分布: \n{category_counts}")
        print(f"成功插入 {len(df)} 条数据")

    except pymysql.MySQLError as e:
        print(f"数据库操作失败: {e}")
        if conn:
            conn.rollback()
    except Exception as e:
        print(f"处理失败: {e}")
    finally:
        if conn:
            conn.close()
            print("数据库连接已关闭")

if __name__ == "__main__":
    create_new_repair_table()