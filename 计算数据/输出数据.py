import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import os
from datetime import datetime
from config import DB_CONFIG1

def get_desktop_path():
    """获取桌面路径"""
    return os.path.join(os.environ["USERPROFILE"], "Desktop")

def load_db_data():
    """从数据库加载数据并进行预处理"""
    try:
        engine = create_engine(
            f"mysql+pymysql://{DB_CONFIG1['user']}:{DB_CONFIG1['password']}@{DB_CONFIG1['host']}"
            f"/{DB_CONFIG1['database']}?charset=utf8mb4"
        )

        with engine.connect() as conn:
            print("数据库连接成功")
            query = """
            SELECT 
                m.board_code, 
                m.material_desc,
                n.`count`, 
                n.repair_date, 
                n.category
            FROM 
                repair_stats_sum n
            JOIN 
                material_stats_sum m 
                ON n.board_code = m.board_code
            WHERE 
                YEAR(n.repair_date) BETWEEN 2023 AND 2025
            """
            df = pd.read_sql(query, conn)
            print(f"读取 {len(df)} 条数据")

            # 标准化列名并处理日期
            df.columns = df.columns.str.lower()
            df['repair_date'] = pd.to_datetime(df['repair_date'], errors='coerce')
            df = df.dropna(subset=['repair_date'])
            
            # 验证category列
            if 'category' not in df.columns:
                raise ValueError("数据中缺少category列")
            if df['category'].isna().all():
                raise ValueError("category列全为空值")
                
            # 过滤无效数据
            return df[df['category'] != 'NA']
            
    except Exception as e:
        print(f"数据库错误: {str(e)}")
        return None

def calculate_monthly_metric(group, target):
    """计算月度指标 (ERI/YRR/LTR)并四舍五入为整数"""
    # 过滤NA并确保有有效数据
    non_na = group[group['category'] != 'NA']
    total_non_na = non_na['count'].sum()
    if total_non_na == 0:
        return 0

    # 计算各类别计数
    wu_sum = non_na[non_na['category'] == 'wu']['count'].sum()
    target_sum = non_na[non_na['category'] == target]['count'].sum()

    # 关键修复：当全部为非NA且都是'wu'时，目标类别数量应为0
    if total_non_na == wu_sum:
        return 0

    # 正常情况计算
    non_wu_total = total_non_na - wu_sum
    multiplier = 1 + (wu_sum / non_wu_total)
    
    # 计算结果并四舍五入为整数
    result = target_sum * multiplier
    return round(result)

def get_stock_data():
    """从数据库获取入库数据"""
    try:
        engine = create_engine(
            f"mysql+pymysql://{DB_CONFIG1['user']}:{DB_CONFIG1['password']}@{DB_CONFIG1['host']}"
            f"/{DB_CONFIG1['database']}?charset=utf8mb4"
        )

        with engine.connect() as conn:
            print("获取入库数据...")
            query = """
            SELECT 
                ms.material_code,
                ms.date,
                ms.quantity
            FROM material_stock ms
            WHERE YEAR(ms.date) BETWEEN 2023 AND 2025
            """
            stock_df = pd.read_sql(query, conn)
            print(f"读取 {len(stock_df)} 条入库数据")
            
            # 处理日期
            stock_df['date'] = pd.to_datetime(stock_df['date'])
            stock_df['month'] = stock_df['date'].dt.strftime('%Y-%m')
            
            # 获取2023-01的数据作为基数
            base_df = stock_df[stock_df['month'] == '2023-01'].copy()
            base_df.rename(columns={'quantity': 'base_quantity'}, inplace=True)
            base_df = base_df[['material_code', 'base_quantity']]
            
            # 按月汇总
            monthly_stock = stock_df.groupby(['material_code', 'month'])['quantity'].sum().reset_index()
            
            # 合并基数数据
            stock_data = pd.merge(monthly_stock, base_df, on='material_code', how='left')
            stock_data['base_quantity'].fillna(0, inplace=True)
            
            # 计算分母: 当月数量 + 2023-01数量
            stock_data['denominator'] = stock_data['quantity'] + stock_data['base_quantity']
            
            # 转换为宽格式
            pivot_stock = stock_data.pivot_table(
                index='material_code',
                columns='month',
                values='denominator',
                fill_value=0
            ).reset_index()
            
            return pivot_stock
            
    except Exception as e:
        print(f"获取入库数据时出错: {str(e)}")
        return pd.DataFrame()

def build_reports(df):
    """生成三种指标的报表"""
    if df is None or df.empty:
        return {}

    # 预先生成物料描述映射 (board_code -> material_desc)
    material_map = df[['board_code', 'material_desc']].drop_duplicates()
    
    # 按板号和月份分组计算
    grouped = df.groupby(['board_code', df['repair_date'].dt.to_period('M')])
    reports = {}
    
    for target in ['ERI', 'YRR', 'LTR']:
        # 计算指标
        result = grouped.apply(
            lambda x: calculate_monthly_metric(x, target)
        ).reset_index(name=target)
        
        # 添加物料描述
        result = result.merge(material_map, on='board_code', how='left')
        
        # 将日期转换为YYYY-MM格式
        result['repair_date'] = result['repair_date'].dt.strftime('%Y-%m')
        
        reports[target] = result
        
    return reports

def calculate_percentage(reports, stock_data):
    """将原始数据转换为百分比形式"""
    percent_reports = {}
    
    for target, df in reports.items():
        # 合并入库数据
        merged = pd.merge(df, stock_data, left_on='board_code', right_on='material_code', how='left')
        
        # 只保留需要的列
        columns_to_keep = ['board_code', 'material_desc', 'repair_date', target]
        merged = merged[columns_to_keep + stock_data.columns[1:].tolist()]
        
        # 计算百分比
        for month_col in stock_data.columns[1:]:
            if month_col in merged.columns:
                # 避免除以0
                merged[month_col] = merged[month_col].replace(0, np.nan)
                
                # 计算百分比: (值 * 12 * 100) / (当月数量 + 2023-01数量)
                merged[target] = np.where(
                    merged['repair_date'] == month_col,
                    (merged[target] * 12 * 100) / merged[month_col],
                    merged[target]
                )
        
        # 清理数据
        merged.drop(columns=stock_data.columns[1:].tolist(), inplace=True)
        
        # 处理NaN和无穷大值
        merged[target] = merged[target].replace([np.inf, -np.inf], np.nan).fillna(0)
        
        # 保留两位小数
        merged[target] = merged[target].round(2)
        
        percent_reports[target] = merged
    
    return percent_reports

def export_to_excel(reports):
    """将报表导出到Excel，并在每个表底部添加累计行"""
    if not reports:
        print("无有效数据，跳过导出")
        return

    file_path = os.path.join(
        get_desktop_path(),
        f"ERI_YRR_LTR_Percentage_Report_{datetime.now().strftime('%Y%m%d')}.xlsx"
    )

    try:
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            for sheet, df in reports.items():
                # 创建透视表
                pivot = df.pivot_table(
                    index=['board_code', 'material_desc'],
                    columns='repair_date',
                    values=sheet,
                    aggfunc='sum',
                    fill_value=0
                ).reset_index()
                
                # 添加累计行
                total_row = pivot.iloc[:, 2:].sum().to_frame().T
                total_row.insert(0, 'material_desc', '累计')
                total_row.insert(0, 'board_code', '')
                
                # 合并到透视表
                pivot_with_total = pd.concat([pivot, total_row], ignore_index=True)
                
                # 保存到工作表
                pivot_with_total.to_excel(writer, sheet_name=sheet, index=False)
                
                # 设置百分比格式
                workbook = writer.book
                worksheet = writer.sheets[sheet]
                
                # 确定数据范围
                num_rows = len(pivot_with_total)
                num_cols = len(pivot_with_total.columns)
                
                # 设置百分比格式（跳过前两列）
                percent_format = workbook.add_format({'num_format': '0.00%'})
                
                # 应用格式
                for col_idx in range(2, num_cols):
                    worksheet.set_column(col_idx, col_idx, None, percent_format)
                
        print(f"百分比报表已成功导出至: {file_path}")
        return True
    except Exception as e:
        print(f"导出失败: {str(e)}")
        return False

def main():
    """主执行流程"""
    print(f"开始执行: {datetime.now()}")
    
    # 数据加载
    df = load_db_data()
    if df is None or df.empty:
        print("无有效数据，程序终止")
        return

    # 数据验证
    print("数据摘要:")
    print(f"- 总记录数: {len(df)}")
    print(f"- 时间范围: {df['repair_date'].min().date()} 至 {df['repair_date'].max().date()}")
    print(f"- Category分布: {dict(df['category'].value_counts())}")
    
    # 获取入库数据
    stock_data = get_stock_data()
    if stock_data.empty:
        print("警告: 未获取到入库数据，将使用原始数据")
        stock_data = pd.DataFrame(columns=['material_code'])
    
    # 生成报表
    print("\n生成原始报表中...")
    reports = build_reports(df)
    
    # 转换为百分比
    print("\n转换为百分比...")
    percent_reports = calculate_percentage(reports, stock_data)
    
    # 导出结果
    print("\n导出报表...")
    if export_to_excel(percent_reports):
        print("操作成功完成")
    else:
        print("操作完成但有错误")

if __name__ == "__main__":
    main()