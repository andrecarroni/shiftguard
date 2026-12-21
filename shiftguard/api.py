from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .models import PlanRequest
from .solver import solve

ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title="ShiftGuard",version="0.1.0",description="Synthetic-data workforce coverage planner")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
@app.get("/",include_in_schema=False)
def index():
    return FileResponse(ROOT/"static/index.html")
@app.get("/health")
def health():
    return {"status":"ok"}
@app.get("/example")
def example():
    return FileResponse(ROOT/"examples/plan.json",media_type="application/json")
@app.post("/api/v1/plan")
def plan(body:PlanRequest):
    return solve(body)
