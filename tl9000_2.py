import pymysql

# 连接数据库
conn = pymysql.connect(
    host='localhost',
    user='root',
    password='123456',  # 替换为实际密码
    database='三江',  # 替换为实际数据库名
    charset='utf8mb4'
)

try:
    with conn.cursor() as cursor:
        # 查询语句，获取material_info表的所有数据
        sql = """
        SELECT  
        material_code,
        material_desc
        FROM material_info"""
        cursor.execute(sql)
        
        # 获取所有查询结果
        results = cursor.fetchall()
        # 输出数据
        for row in results:
            print("\t".join(str(value) for value in row))
            
finally:
    # 关闭数据库连接
    conn.close()