"""FastAPI backend for the Machine-Down Responder."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import handle_alarm, plant_board, reset_plant

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Alarm(BaseModel):
    machine_id: str
    code: str


# A machine raises an alarm: the agent handles it and returns its report and steps.
@app.post("/alarm")
def alarm(a: Alarm) -> dict:
    return handle_alarm(a.machine_id, a.code)


# Current plant state: machine statuses, work orders, messages, quarantine, reservations.
@app.get("/board")
def board() -> dict:
    return plant_board()


# Clear everything the agent did.
@app.post("/reset")
def reset() -> dict:
    reset_plant()
    return {"ok": True}
