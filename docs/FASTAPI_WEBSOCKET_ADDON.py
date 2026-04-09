"""
FastAPI 서버에 추가할 WebSocket 코드
/core/TD/shotgun_Webhook/webhooks/main.py 파일 끝에 추가

사용 방법:
1. 서버 중지: pkill -f "python.*main.py"
2. 백업: cp main.py main.py.backup_$(date +%Y%m%d_%H%M%S)
3. 이 파일 내용을 main.py 끝에 복사/붙여넣기
4. 서버 재시작: nohup python3 main.py > /tmp/webhook.log 2>&1 &
"""

# ============================================
# Import 추가 (main.py 상단 import 섹션에 추가)
# ============================================
# from fastapi import WebSocket  # 이미 있으면 생략
# from typing import List  # 이미 있으면 생략
# import json  # 이미 있으면 생략


# ============================================
# WebSocket 연결 관리 (main.py 끝에 추가)
# ============================================

from fastapi import WebSocket
from typing import List
import json


class ConnectionManager:
    """WebSocket 연결 관리"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Tool WebSocket 연결"""
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"✓ WebSocket 연결: 총 {len(self.active_connections)}개 클라이언트")

    def disconnect(self, websocket: WebSocket):
        """Tool WebSocket 연결 해제"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"✓ WebSocket 연결 해제: 남은 {len(self.active_connections)}개 클라이언트")

    async def broadcast(self, message: dict):
        """모든 연결된 Tool에 메시지 브로드캐스트"""
        print(f"📢 브로드캐스트: {len(self.active_connections)}개 클라이언트에게 전송")
        print(f"   메시지 타입: {message.get('type')}")

        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"⚠ 전송 실패: {e}")
                disconnected.append(connection)

        # 연결 끊긴 클라이언트 제거
        for conn in disconnected:
            self.disconnect(conn)


# ConnectionManager 인스턴스 생성
manager = ConnectionManager()


# ============================================
# WebSocket 엔드포인트
# ============================================

@app.websocket("/ws/tool")
async def websocket_tool_endpoint(websocket: WebSocket):
    """
    Tool WebSocket 연결 엔드포인트
    Tool에서 ws://61.72.250.232:8001/ws/tool 로 연결
    """
    await manager.connect(websocket)
    try:
        while True:
            # 클라이언트에서 메시지 수신 대기
            data = await websocket.receive_text()

            # Ping/Pong (연결 유지 확인)
            if data == "ping":
                await websocket.send_text("pong")
            else:
                print(f"WebSocket 메시지 수신: {data}")

    except Exception as e:
        print(f"WebSocket 오류: {e}")
    finally:
        manager.disconnect(websocket)


# ============================================
# Tractor Job 완료 Webhook
# ============================================

@app.post("/webhook/tractor")
async def tractor_job_webhook(request: Request):
    """
    Tractor Job 완료 시 호출되는 Webhook

    Request Body:
    {
        "job_id": "12345",
        "status": "completed",
        "assets": ["bg001", "bg002", "ch001"]
    }
    """
    try:
        data = await request.json()

        job_id = data.get("job_id", "unknown")
        status = data.get("status", "unknown")
        assets = data.get("assets", [])

        print("=" * 60)
        print(f"✓ Tractor Webhook 수신")
        print(f"  - Job ID: {job_id}")
        print(f"  - Status: {status}")
        print(f"  - Assets: {', '.join(assets) if assets else 'None'}")
        print("=" * 60)

        # TODO: Shotgun 데이터베이스 업데이트 (나중에 추가)
        # from shotgun_api3 import Shotgun
        # sg = Shotgun(...)
        # for asset_code in assets:
        #     asset = sg.find_one("Asset", [["code", "is", asset_code]])
        #     if asset:
        #         sg.update("Asset", asset["id"], {
        #             "sg_convert_status": "cmp",
        #             "sg_tractor_job_id": job_id,
        #             "sg_last_convert_date": datetime.now()
        #         })

        # 모든 연결된 Tool에 브로드캐스트
        await manager.broadcast({
            "type": "job_completed",
            "job_id": job_id,
            "status": status,
            "assets": assets
        })

        return {
            "status": "ok",
            "message": f"Job {job_id} notification sent",
            "broadcasted_to": len(manager.active_connections)
        }

    except Exception as e:
        print(f"✗ Tractor Webhook 오류: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": str(e)
        }


# ============================================
# FTP 폴더 업데이트 Webhook
# ============================================

@app.post("/webhook/ftp-update")
async def ftp_update_webhook(request: Request):
    """
    FTP 폴더에 새 파일 업데이트 시 호출되는 Webhook

    Request Body:
    {
        "type": "ftp_update",
        "files": [
            {
                "asset": "bg001",
                "type": "bg",
                "date": "251119",
                "path": "/show/TPM2/management/data/ftp/X/p46_tpmovie/251119/bg/bg001.mb",
                "mtime": "2025-11-19T10:00:00"
            }
        ],
        "timestamp": "2025-11-19T10:05:00"
    }
    """
    try:
        data = await request.json()

        files = data.get("files", [])
        timestamp = data.get("timestamp", "")

        print("=" * 60)
        print(f"✓ FTP 업데이트 Webhook 수신")
        print(f"  - 파일 수: {len(files)}")
        print(f"  - 시간: {timestamp}")

        # 처음 3개 파일만 로그 출력
        for f in files[:3]:
            print(f"    • {f.get('date')}/{f.get('type')}/{f.get('asset')}.mb")
        if len(files) > 3:
            print(f"    ... 외 {len(files)-3}개")
        print("=" * 60)

        # 모든 연결된 Tool에 브로드캐스트
        await manager.broadcast({
            "type": "ftp_update",
            "files": files,
            "timestamp": timestamp,
            "count": len(files)
        })

        return {
            "status": "ok",
            "message": f"{len(files)} files notification sent",
            "broadcasted_to": len(manager.active_connections)
        }

    except Exception as e:
        print(f"✗ FTP Webhook 오류: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": str(e)
        }


# ============================================
# 상태 확인 엔드포인트 (선택사항)
# ============================================

@app.get("/webhook/status")
async def webhook_status():
    """WebSocket 연결 상태 확인"""
    return {
        "status": "running",
        "active_connections": len(manager.active_connections),
        "endpoints": {
            "websocket": "/ws/tool",
            "tractor_webhook": "/webhook/tractor",
            "ftp_webhook": "/webhook/ftp-update"
        }
    }
