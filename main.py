from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from tl9000 import calculate_repair_rate_history
from query_2 import get_all_materials

app = FastAPI()

@app.get("/api/{board_id}")
async def read_item(board_id: str, date: str = "", months: int = 12):
    return calculate_repair_rate_history (board_id, date, months)


@app.get("/board/materials")
async def materials():
    materials=get_all_materials()
    return materials


app.mount("/", StaticFiles(directory="html", html=True), name="static")










