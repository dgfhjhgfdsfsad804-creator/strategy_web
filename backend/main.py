from __future__ import annotations

import os
import uuid
from typing import Dict, Optional, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from simulator import SimParams, create_sim_state

APP_TITLE = "Strategy Web Simulator"
DEFAULT_DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "data.duckdb"))

app = FastAPI(title=APP_TITLE)

# CORS (dev friendly)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SIMS: Dict[str, any] = {}


class InitSimRequest(BaseModel):
    startDate: str = Field(..., description="YYYY-MM-DD")
    endDate: str = Field(..., description="YYYY-MM-DD")
    initialCash: float = 1_000_000.0
    numStocks: int = 10
    holdDays: int = 20
    rankBoost: int = 50
    lotSize: int = 100
    blacklist: List[str] = Field(default_factory=list)

    # ✅ 新增：风控模式
    # none | microcap_ma | jan_apr
    riskMode: str = "none"


@app.get("/api/health")
def api_health():
    return {"ok": True, "service": APP_TITLE}


@app.post("/api/sim/init")
def api_sim_init(req: InitSimRequest):
    sim_id = uuid.uuid4().hex

    # 允许通过环境变量或默认路径读取数据库
    db_path = os.environ.get("DB_PATH", DEFAULT_DB_PATH)
    if not os.path.exists(db_path):
        raise HTTPException(status_code=400, detail=f"数据库文件不存在：{db_path}（可设置环境变量 DB_PATH）")

    try:
        params = SimParams(
            startDate=req.startDate,
            endDate=req.endDate,
            initialCash=req.initialCash,
            numStocks=req.numStocks,
            holdDays=req.holdDays,
            rankBoost=req.rankBoost,
            lotSize=req.lotSize,
            blacklist=req.blacklist,
            riskMode=req.riskMode,
        )
        sim = create_sim_state(sim_id, db_path, params)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    SIMS[sim_id] = sim
    return {"simId": sim_id, "params": req.model_dump()}


@app.post("/api/sim/step")
def api_sim_step(simId: str = Query(...)):
    sim = SIMS.get(simId)
    if sim is None:
        raise HTTPException(status_code=404, detail="simId 不存在或已过期，请重新开始历史模拟")
    return sim.step()


@app.post("/api/sim/auto")
def api_sim_auto(simId: str = Query(...), maxSteps: int = Query(999999)):
    sim = SIMS.get(simId)
    if sim is None:
        raise HTTPException(status_code=404, detail="simId 不存在或已过期，请重新开始历史模拟")

    steps = 0
    last = None
    while steps < maxSteps and not sim.done:
        last = sim.step()
        steps += 1
    return last or sim.step()


@app.get("/api/sim/export")
def api_sim_export(simId: str = Query(...)):
    sim = SIMS.get(simId)
    if sim is None:
        raise HTTPException(status_code=404, detail="simId 不存在或已过期")

    # 输出 CSV（交易流水）
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "action", "code", "name", "shares", "price", "reason", "pnl"])
    for t in sim.trades:
        writer.writerow([t.date, t.action, t.code, t.name, t.shares, t.price, t.reason, t.pnl])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="trades_{simId}.csv"'},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
