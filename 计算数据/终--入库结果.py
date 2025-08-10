import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import os
from datetime import datetime
from config import DB_CONFIG1  # 请确保config.py中存在数据库配置

def load_db_data():
    """从数据库加载返修数据并关联生产时间（首次入库时间）"""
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
                -- 获取板件首次入库时间作为生产时间
                (SELECT MIN(date) FROM material_stock WHERE material_code = m.board_code) AS production_date
            FROM 
                repair_stats_sum n
            JOIN 
                material_stats_sum m 
                ON n.board_code = m.board_code
            WHERE 
                YEAR(n.repair_date) BETWEEN 2023 AND 2025
            """
            df = pd.read_sql(query, conn)
            print(f"读取 {len(df)} 条返修数据")
            
            # 数据预处理
            df.columns = df.columns.str.lower()
            # 转换日期格式并过滤无效值
            df['repair_date'] = pd.to_datetime(df['repair_date'], errors='coerce')
            df['production_date'] = pd.to_datetime(df['production_date'], errors='coerce')
            df = df.dropna(subset=['repair_date', 'production_date'])  # 过滤缺少关键日期的数据
            
            # 统一板件编码格式
            df['board_code'] = df['board_code'].str.strip().str.upper()
            
            return df
    except Exception as e:
        print(f"数据库错误: {str(e)}")
        return None

def process_time_diff(df):
    """计算生产时间到统计月底的时间差（精确到月）"""
    # 统计月结束日期（当月最后一天）
    df['month_end'] = df['repair_date'] + pd.offsets.MonthEnd(0)
    
    # 计算月份差（生产日期到统计月底）
    # 先转换为日期差（天），再除以30.44（平均每月天数）得到月份差
    df['months_diff'] = ((df['month_end'] - df['production_date']).dt.days / 30.44).round().astype(int)
    
    # 标记各指标的分子范围
    df['is_eri'] = df['months_diff'].between(0, 6)   # 0-6个月
    df['is_yrr'] = df['months_diff'].between(7, 18)  # 7-18个月
    df['is_tlr'] = df['months_diff'] >= 19           # ≥19个月
    
    # 添加统计月列（格式：2023-01）
    df['stat_month'] = df['repair_date'].dt.to_period('M')
    return df

def calculate_numerators(df):
    """按板号和统计截止月分组，计算ERI/YRR/TLR的分子（符合条件的返修数量）"""
    # 使用分组求和避免警告
    eri_num = df[df['is_eri']].groupby(['board_code', 'stat_month'])['count'].sum().reset_index(name='eri_num')
    yrr_num = df[df['is_yrr']].groupby(['board_code', 'stat_month'])['count'].sum().reset_index(name='yrr_num')
    tlr_num = df[df['is_tlr']].groupby(['board_code', 'stat_month'])['count'].sum().reset_index(name='tlr_num')
    
    # 合并分子结果
    numerators = eri_num.merge(yrr_num, on=['board_code', 'stat_month'], how='outer')
    numerators = numerators.merge(tlr_num, on=['board_code', 'stat_month'], how='outer')
    return numerators.fillna(0)  # 无数据的填0

def get_period_production():
    """获取每个板件每个月的生产量数据，用于计算分母（仅从2023年1月开始）"""
    try:
        engine = create_engine(
            f"mysql+pymysql://{DB_CONFIG1['user']}:{DB_CONFIG1['password']}@{DB_CONFIG1['host']}"
            f"/{DB_CONFIG1['database']}?charset=utf8mb4"
        )
        with engine.connect() as conn:
            query = """
            SELECT 
                material_code,
                DATE_FORMAT(date, '%%Y-%%m') as month,  # 使用双百分号进行转义
                SUM(quantity) as quantity
            FROM material_stock
            -- 仅从2023年1月开始
            WHERE date >= '2023-01-01'
            GROUP BY material_code, month
            """
            prod_df = pd.read_sql(query, conn)
            # 转换为period类型方便月份计算
            prod_df['month'] = pd.to_datetime(prod_df['month']).dt.to_period('M')
            # 统一板件编码格式
            prod_df['material_code'] = prod_df['material_code'].str.strip().str.upper()
            print(f"读取 {len(prod_df)} 条生产量数据")
            
            # 检查生产数据
            total_production = prod_df['quantity'].sum()
            unique_boards = prod_df['material_code'].nunique()
            print(f"总生产量: {total_production}, 唯一板件数: {unique_boards}")
            
            return prod_df
    except Exception as e:
        print(f"获取生产量数据错误: {str(e)}")
        return pd.DataFrame(columns=['material_code', 'month', 'quantity'])

def calculate_denominators(numerators, prod_df):
    """按板号和统计截止月，计算ERI/YRR/TLR的分母（对应时间段的生产量总和）"""
    denominators_list = []
    
    # 定义最早月份（2023年1月）
    earliest_period = pd.Period('2023-01', freq='M')
    
    # 预先处理生产数据（提高性能）
    if not prod_df.empty:
        prod_df = prod_df.set_index('material_code')
    
    # 创建生产数据索引的副本用于查找
    prod_index = set(prod_df.index) if not prod_df.empty else set()
    
    for _, row in numerators.iterrows():
        board_code = row['board_code']
        stat_month = row['stat_month']
        
        eri_den = 0
        yrr_den = 0
        tlr_den = 0
        
        # 检查板件是否有生产数据
        if board_code in prod_index:
            mc_prod = prod_df.loc[[board_code]]
            
            # 1. ERI分母：统计月及前5个月（共6个月）
            eri_start = max(stat_month - 5, earliest_period)  # 确保不早于2023-01
            eri_mask = (mc_prod['month'] >= eri_start) & (mc_prod['month'] <= stat_month)
            eri_den = mc_prod.loc[eri_mask, 'quantity'].sum()
            
            # 2. YRR分母：前6个月至前17个月（共12个月）
            yrr_start = max(stat_month - 17, earliest_period)  # 确保不早于2023-01
            yrr_end = stat_month - 6
            yrr_mask = (mc_prod['month'] >= yrr_start) & (mc_prod['month'] <= yrr_end)
            yrr_den = mc_prod.loc[yrr_mask, 'quantity'].sum()
            
            # 3. TLR分母：前18个月及更早
            tlr_end = stat_month - 18
            tlr_mask = (mc_prod['month'] <= tlr_end) & (mc_prod['month'] >= earliest_period)
            tlr_den = mc_prod.loc[tlr_mask, 'quantity'].sum()
        else:
            print(f"警告：板件 {board_code} 没有生产数据")
        
        denominators_list.append({
            'board_code': board_code,
            'stat_month': stat_month,
            'eri_den': eri_den,
            'yrr_den': yrr_den,
            'tlr_den': tlr_den
        })
    
    return pd.DataFrame(denominators_list)

def calculate_metrics(numerators, denominators):
    """合并分子分母，计算最终指标值"""
    # 合并分子和分母数据
    metrics = numerators.merge(denominators, on=['board_code', 'stat_month'], how='left')
    
    # 检查分母为0的情况
    zero_eri = (metrics['eri_den'] == 0).sum()
    zero_yrr = (metrics['yrr_den'] == 0).sum()
    zero_tlr = (metrics['tlr_den'] == 0).sum()
    
    print(f"分母为0的情况统计:")
    print(f"  ERI: {zero_eri} 条记录")
    print(f"  YRR: {zero_yrr} 条记录")
    print(f"  TLR: {zero_tlr} 条记录")
    
    # 打印前5条分母为0的记录
    zero_den_records = metrics[(metrics['eri_den'] == 0) | (metrics['yrr_den'] == 0) | (metrics['tlr_den'] == 0)]
    if not zero_den_records.empty:
        print("\n分母为0的记录示例:")
        print(zero_den_records[['board_code', 'stat_month', 'eri_den', 'yrr_den', 'tlr_den']].head())
    
    # 计算指标（处理分母为0的情况）
    metrics['ERI'] = np.where(
        metrics['eri_den'] > 0,
        (metrics['eri_num'] / metrics['eri_den']) * 100 * 12,
        0  # 分母为0时设为0
    )
    metrics['YRR'] = np.where(
        metrics['yrr_den'] > 0,
        (metrics['yrr_num'] / metrics['yrr_den']) * 100 * 12,
        0
    )
    metrics['TLR'] = np.where(
        metrics['tlr_den'] > 0,
        (metrics['tlr_num'] / metrics['tlr_den']) * 100 * 12,
        0
    )
    
    # 保留2位小数
    metrics[['ERI', 'YRR', 'TLR']] = metrics[['ERI', 'YRR', 'TLR']].round(2)
    
    # 转换为数据库所需的长格式
    metrics_long = metrics.melt(
        id_vars=['board_code', 'stat_month'],
        value_vars=['ERI', 'YRR', 'TLR'],
        var_name='category',
        value_name='metric_value'
    )
    # 调整月份格式为字符串（如2023-01）
    metrics_long['year_month'] = metrics_long['stat_month'].dt.strftime('%Y-%m')
    return metrics_long[['board_code', 'year_month', 'category', 'metric_value']]

def create_metrics_table(engine):
    """创建存储指标的表（如果不存在）"""
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS monthly_repair_metrics (
        id INT AUTO_INCREMENT PRIMARY KEY,
        board_code VARCHAR(50) NOT NULL,
        `year_month` CHAR(7) NOT NULL,
        metric_value DECIMAL(10,2) NOT NULL,
        category ENUM('ERI', 'YRR', 'TLR') NOT NULL,
        import_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY unique_metric (board_code, `year_month`, category)
    )
    """
    try:
        with engine.connect() as conn:
            conn.execute(text(create_table_sql))
            conn.commit()
        print("成功创建/确认 monthly_repair_metrics 表")
        return True
    except SQLAlchemyError as e:
        print(f"创建表失败: {str(e)}")
        return False

def save_to_database(df):
    """将计算结果保存到数据库"""
    if df.empty:
        print("无数据可保存")
        return False
        
    try:
        engine = create_engine(
            f"mysql+pymysql://{DB_CONFIG1['user']}:{DB_CONFIG1['password']}@{DB_CONFIG1['host']}"
            f"/{DB_CONFIG1['database']}?charset=utf8mb4"
        )
        
        # 创建表（如果不存在）
        if not create_metrics_table(engine):
            return False
        
        # 保存数据
        with engine.connect() as conn:
            # 更简单的删除重复数据方法
            delete_sql = """
            DELETE FROM monthly_repair_metrics 
            WHERE board_code = :board_code 
            AND `year_month` = :year_month 
            AND category = :category
            """
            
            # 使用事务批量处理
            with conn.begin():
                # 批量删除
                for _, row in df.iterrows():
                    conn.execute(
                        text(delete_sql), 
                        {
                            'board_code': row['board_code'], 
                            'year_month': row['year_month'], 
                            'category': row['category']
                        }
                    )
                
                # 插入新数据
                df.to_sql(
                    name='monthly_repair_metrics',
                    con=conn,
                    if_exists='append',
                    index=False,
                    method='multi',
                    chunksize=1000
                )
            
        print(f"成功保存 {len(df)} 条记录到数据库")
        return True
    except Exception as e:
        print(f"保存到数据库失败: {str(e)}")
        return False

def main():
    """主执行流程"""
    print(f"开始执行: {datetime.now()}")
    
    # 1. 加载返修数据并关联生产时间
    df = load_db_data()
    if df is None or df.empty:
        print("无有效返修数据，程序终止")
        return
    
    # 2. 计算时间差并划分分子范围
    df = process_time_diff(df)
    
    # 3. 计算各指标的分子
    numerators = calculate_numerators(df)
    print(f"计算得到 {len(numerators)} 组分子数据")
    
    # 4. 获取生产量数据并计算分母
    prod_df = get_period_production()
    denominators = calculate_denominators(numerators, prod_df)
    print(f"计算得到 {len(denominators)} 组分母数据")
    
    # 5. 计算最终指标
    metrics_df = calculate_metrics(numerators, denominators)
    
    # 6. 保存到数据库
    print("\n保存到数据库...")
    if save_to_database(metrics_df):
        print("操作成功完成")
    else:
        print("操作完成但存在错误")

if __name__ == "__main__":
    main()