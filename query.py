from tl9000 import calculate_repair_rate, subtract_months
import json
from datetime import datetime

board_code = "2005511"
end_date = datetime(2024,6,1).date()
month_count = 24

results = {
    "board_code": board_code,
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

for i in range(month_count-1,-1,-1):
    date = subtract_months(end_date, i)
    rates = calculate_repair_rate(board_code, date.strftime('%Y-%m-%d'))
    results["ERI"]["numerator"].append(rates["ERI"]["numerator"])
    results["ERI"]["denominator"].append(rates["ERI"]["denominator"])
    results["ERI"]["rate"].append(rates["ERI"]["rate"])
    results["YRR"]["numerator"].append(rates["YRR"]["numerator"])
    results["YRR"]["denominator"].append(rates["YRR"]["denominator"])
    results["YRR"]["rate"].append(rates["YRR"]["rate"])
    results["LTR"]["numerator"].append(rates["LTR"]["numerator"])
    results["LTR"]["denominator"].append(rates["LTR"]["denominator"])
    results["LTR"]["rate"].append(rates["LTR"]["rate"])
print(json.dumps(results, indent=2, ensure_ascii=False))