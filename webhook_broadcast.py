from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from typing import Dict, List, Set, Optional
import json
import logging
import uvicorn

logger = logging.getLogger("webhook_broadcast")
logging.basicConfig(level=logging.INFO)

app = FastAPI()

# WebSocket 연결 관리
active_connections: Set[WebSocket] = set()


async def _disconnect(connection: WebSocket) -> None:
    """연결을 정리하고 로그 출력"""
    if connection in active_connections:
        active_connections.remove(connection)
        logger.debug(f"WebSocket connection removed: {id(connection)}")


@app.websocket("/ws/tool")
async def websocket_endpoint(websocket: WebSocket):
    """브로드캐스트 전용 WebSocket 엔드포인트"""
    await websocket.accept()
    active_connections.add(websocket)
    logger.info(f"WebSocket connected: {id(websocket)}")

    try:
        while True:
            event = await websocket.receive()
            if event["type"] == "websocket.disconnect":
                break
            # 메시지는 처리하지 않고 연결만 유지
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.warning(f"WebSocket error: {exc}")
    finally:
        await _disconnect(websocket)
        logger.info(f"WebSocket disconnected: {id(websocket)}")


async def broadcast_message(message: Dict) -> None:
    """모든 클라이언트에 브로드캐스트"""
    disconnected = []
    for connection in list(active_connections):
        try:
            await connection.send_text(json.dumps(message))
        except Exception as exc:
            logger.warning(f"브로드캐스트 실패 ({id(connection)}): {exc}")
            disconnected.append(connection)

    for connection in disconnected:
        await _disconnect(connection)


@app.post("/tractor-message")
async def job_completed_webhook(request: Request):
    """Tractor Job 완료 알림 WebSocket 브로드캐스트"""
    try:
        body = await request.json()

        message = {
            "type": "job_completed",
            "job_id": body.get("job_id"),
            "status": body.get("status"),
            "assets": body.get("assets", []),
            "submitted_by": body.get("submitted_by"),
            "tool_name": body.get("tool_name"),
        }

        logger.info(f"Tractor message received: {message}")
        await broadcast_message(message)
        return {"status": "broadcasted"}
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/webhook/ftp-update")
async def ftp_update_webhook(request: Request):
    """FTP 업데이트 알림을 브로드캐스트"""
    try:
        body = await request.json()

        message = {
            "type": "ftp_update",
            "files": body.get("files", []),
            "timestamp": body.get("timestamp"),
            "tool_name": body.get("tool_name"),
            "submitted_by": body.get("submitted_by"),
        }

        logger.info(f"FTP update received: {message}")
        await broadcast_message(message)
        return {"status": "broadcasted"}
    except Exception as e:
        logger.error(f"Error processing FTP update: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/webhook/shotgun-status")
async def shotgun_status_webhook(request: Request):
    """ShotGrid Asset 상태 변경 알림을 브로드캐스트 (크론에서 FTP 복사 완료 시 호출)"""
    try:
        body = await request.json()

        message = {
            "type": "shotgun_status",
            "entity_type": body.get("entity_type", "Asset"),
            "entity_id": body.get("entity_id"),
            "entity_name": body.get("entity_name"),
            "field_name": body.get("field_name", "sg_status_list"),
            "old_value": body.get("old_value"),
            "new_value": body.get("new_value"),
            "user": body.get("user"),
            "timestamp": body.get("timestamp"),
            "project": body.get("project"),
            "assets": body.get("assets", []),      # 크론에서 복사된 에셋 목록
            "ftp_date": body.get("ftp_date"),      # FTP 날짜 (예: 251127)
        }

        logger.info(f"ShotGrid status update: {len(message.get('assets', []))}개 에셋 → {message.get('new_value')}")
        await broadcast_message(message)
        return {"status": "broadcasted", "asset_count": len(message.get("assets", []))}
    except Exception as e:
        logger.error(f"Error processing ShotGrid webhook: {e}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
