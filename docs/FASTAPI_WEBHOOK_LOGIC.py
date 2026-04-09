"""
FastAPI 서버에 추가할 코드
/storage/.NAS5/core/TD/shotgun_Webhook/webhooks_CC/main.py 에 추가
"""

from fastapi import FastAPI, WebSocket, Request
from typing import List
import json

app = FastAPI()

# 연결된 Tool 관리
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """모든 Tool에 메시지 전송"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()


# WebSocket 엔드포인트 (Tool이 연결)
@app.websocket("/ws/tool")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except:
        manager.disconnect(websocket)


# Tractor Webhook (Job 완료 시 호출됨)
@app.post("/webhook/tractor")
async def tractor_webhook(request: Request):
    data = await request.json()

    job_id = data.get("job_id")
    status = data.get("status")
    assets = data.get("assets", [])

    # 1. Shotgun 업데이트
    # TODO: sg.update("Asset", ...) 나중에 추가

    # 2. 모든 Tool에 브로드캐스트
    await manager.broadcast({
        "type": "job_completed",
        "job_id": job_id,
        "status": status,
        "assets": assets
    })

    return {"status": "ok"}


# FTP 폴더 업데이트 Webhook (모니터링 스크립트가 호출)
@app.post("/webhook/ftp-update")
async def ftp_update_webhook(request: Request):
    data = await request.json()

    files = data.get("files", [])  # 새로 추가된 파일 목록
    timestamp = data.get("timestamp")

    # 모든 Tool에 브로드캐스트
    await manager.broadcast({
        "type": "ftp_update",
        "files": files,
        "timestamp": timestamp,
        "count": len(files)
    })

    return {"status": "ok", "broadcasted": len(manager.active_connections)}
