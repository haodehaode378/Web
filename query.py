import pymysql
import json
from config import DB_CONFIG

def get_all_materials():
    """获取所有物料信息"""
    conn = None
    try:
        # 连接到MySQL数据库（使用配置文件中的参数）
        conn = pymysql.connect(** DB_CONFIG)
        
        materials = []
        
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
            
            # 将结果转换为字典列表
            for row in results:
                materials.append({
                    "material_code": row["material_code"],
                    "material_desc": row["material_desc"]
                })
                
        return materials
        
    except pymysql.Error as e:
        print(f"数据库错误 (code {e.args[0]}): {e.args[1]}")
        return []
    except Exception as e:
        print(f"程序错误: {e}")
        return []
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    # 获取所有物料信息
    materials = get_all_materials()
    
    # 以JSON格式输出结果
    print(json.dumps(materials, indent=2, ensure_ascii=False))