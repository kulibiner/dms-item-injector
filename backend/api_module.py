from iec61850_module_3 import IEDViewer
from fastapi import FastAPI
from pydantic import BaseModel
from file_module import open_template
import time

class GetVal_Body(BaseModel):
    host: str
    port: int
    ld: str
    ln: str
    do: str | list[str]

app = FastAPI()
ied = IEDViewer()

@app.get("/")
def root():
    return {"message": "Service running normally!"}

@app.get("/ld")
def getldn():
    """
    Get all logical device and logical node

    Returns:
        logical devices and polling time
    """
    startTime = time.perf_counter()

    ied.init("127.0.0.1", 102)
    
    elapsedTime = time.perf_counter() - startTime
    return {"logical_devices":ied.logicalMatrix, "polling": elapsedTime}

@app.post("/getVal")
def getVal(body:GetVal_Body):
    """
    Get value from single or multiple DO

    Args:
        body: getVal_Body (host, port, ld, ln, do)

    Returns:
        values and polling time
    """
    startTime = time.perf_counter()

    ied.init(body.host, body.port)
    val = ied.read_any(body.ld, body.ln, body.do)

    elapsedTime = time.perf_counter() - startTime
    return {"message": val, "polling": elapsedTime}

@app.get("/template")
def getTemplate():
    ope