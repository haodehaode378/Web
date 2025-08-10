from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from tl9000 import calculate_repair_rate, subtract_months
import pymysql
import json

app = FastAPI()




@app.get("/api/{board_id}")
async def read_item(board_id, date = "", months :int= 12):
    if date == "":
        date = datetime.now().strftime("%Y-%m-%d")

    end_date = datetime.strptime(date,"%Y-%m-%d")

    results = {
        "board_id": board_id,
        "ERI": {
            "numerator": [],
            "denominator": [],
            "rate": []
        },
        "YRR": {
            "numerator": [],
            "denominator": [],
            "rate": []
        },
        "LTR": {
            "numerator": [],
            "denominator": [],
            "rate": []
        }
    }

    for i in range(months-1,-1,-1):
        date = subtract_months(end_date, i)
        rates = calculate_repair_rate(board_id, date.strftime('%Y-%m-%d'))
        results["ERI"]["numerator"].append(rates["ERI"]["numerator"])
        results["ERI"]["denominator"].append(rates["ERI"]["denominator"])
        results["ERI"]["rate"].append(rates["ERI"]["rate"])
        results["YRR"]["numerator"].append(rates["YRR"]["numerator"])
        results["YRR"]["denominator"].append(rates["YRR"]["denominator"])
        results["YRR"]["rate"].append(rates["YRR"]["rate"])
        results["LTR"]["numerator"].append(rates["LTR"]["numerator"])
        results["LTR"]["denominator"].append(rates["LTR"]["denominator"])
        results["LTR"]["rate"].append(rates["LTR"]["rate"])
    return results


@app.get("/board/materials")
async def get_all_materials():
    conn = None
    try:
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='123456',
            database='三江',
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        materials = []
        
        with conn.cursor() as cursor:
            sql = """
            SELECT  
            material_code,
            material_desc
            FROM material_info"""
            cursor.execute(sql)
            results = cursor.fetchall()
            for row in results:
                materials.append({
                    "material_code": row["material_code"],
                    "material_desc": row["material_desc"]
                })
                
        return materials
        
    except pymysql.Error as e:
        return {"error": f"数据库错误 (code {e.args[0]}): {e.args[1]}"}
    except Exception as e:
        return {"error": f"程序错误: {e}"}
    finally:
        if conn:
            conn.close()

app.mount("/", StaticFiles(directory="html", html=True), name="static")










