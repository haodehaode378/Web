from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from tl9000 import calculate_repair_rate_history
from query import get_all_materials
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("main")

app = FastAPI()

# 解决跨域问题
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有源，生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/{board_id}")
async def read_item(board_id: str, date: str = "", months: int = 24):
    # 确保月份在有效范围内 (1-24)
    months = max(1, min(24, months))
    return calculate_repair_rate_history(board_id, date, months)


@app.get("/board/materials")
async def materials():
    materials=get_all_materials()
    return materials


app.mount("/", StaticFiles(directory="html", html=True), name="static")










