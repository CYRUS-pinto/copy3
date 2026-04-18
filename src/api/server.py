# PURPOSE: Interacts with the React frontend to display state and perform HITL actions.
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import traceback
from src.utils.state import read_state, write_state, write_error

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _safe_read(name: str):
    try:
        return read_state(name)
    except Exception as e:
        return {"status": "ERROR", "reason": f"Failed reading {name}: {str(e)}"}

@app.get("/api/state/1_triage")
def get_ingress():
    return _safe_read("1_triage")

@app.get("/api/state/2_consensus")
def get_scan():
    return _safe_read("2_consensus")

@app.get("/api/hitl-payload")
def get_hitl_payload():
    return _safe_read("4_hitl_payload")

class DecisionRequest(BaseModel):
    decision: str

@app.post("/api/hitl-decision")
def post_hitl_decision(req: DecisionRequest):
    try:
        from src.utils.state import write_state
        payload = {"status": "SUCCESS", "decision": req.decision}
        write_state("5_decision", payload)
        return {"status": "SUCCESS"}
    except Exception as e:
        return {"status": "ERROR", "reason": str(e)}

class Approvals(BaseModel):
    patch_approvals: dict

@app.post("/api/hitl/approve")
def approve_patches(data: Approvals):
    try:
        write_state("hitl_final", {"status": "SUCCESS", "approvals": data.patch_approvals})
        return {"status": "SUCCESS"}
    except Exception as e:
        write_error("hitl", str(e))
        raise HTTPException(status_code=500, detail=str(e))
