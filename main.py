from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from tl9000 import calculate_repair_rate, subtract_months
from query_2 import get_all_materials
from date import get_12_months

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
async def materials():
    materials=get_all_materials()
    return materials


app.mount("/", StaticFiles(directory="html", html=True), name="static")










