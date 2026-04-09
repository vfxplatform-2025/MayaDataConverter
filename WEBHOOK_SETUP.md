# Webhook Broadcast Server 설치 가이드

## 📦 서버에 복사할 파일 목록

```
/core/TD/shotgun_Webhook/webhooks/
├── event_broadcaster.py          (기존 파일 - 포트 8002)
└── venv/
    └── webhook_broadcast/        (신규 추가)
        ├── .webhook_broadcast_env/   (가상환경)
        │   ├── bin/
        │   │   └── python
        │   └── lib/
        └── requirements.txt
```

또는 MayaConverter 프로젝트 자체를 서버에 복사:

```
/core/TD/users/chulho/project/TPM2/MayaDataConverter/
├── webhook_broadcast.py          (메인 스크립트)
├── start_webhook.sh              (실행 스크립트)
├── test_webhook.sh               (테스트 스크립트)
└── venv/
    └── webhook_broadcast/
        ├── .webhook_broadcast_env/
        └── requirements.txt
```

---

## 🚀 로컬에서 실행 (테스트용)

### 1. 서버 시작
```bash
cd /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter

# 포그라운드 실행 (로그 확인)
./start_webhook.sh

# 백그라운드 실행
nohup ./start_webhook.sh > webhook.log 2>&1 &
```

### 2. 서버 테스트
```bash
./test_webhook.sh
```

### 3. 수동 테스트
```bash
# Health Check
curl http://localhost:8002/

# Job 완료 알림 전송
curl -X POST "http://localhost:8002/tractor-message" \
  -d "job_id=12345" \
  -d "status=completed" \
  -d "assets[]=bg001" \
  -d "submitted_by=chulho" \
  -d "tool_name=MayaConverter"
```

---

## 🖥️ 서버(192.168.10.7)에 설치

### 방법 1: 전체 프로젝트 복사

```bash
# 로컬에서 서버로 복사
scp -r /storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter \
  user@192.168.10.7:/core/TD/users/chulho/project/TPM2/

# 서버에서 실행
ssh user@192.168.10.7
cd /core/TD/users/chulho/project/TPM2/MayaDataConverter
nohup ./start_webhook.sh > webhook.log 2>&1 &
```

### 방법 2: 기존 webhooks 폴더에 통합

```bash
# webhook_broadcast.py 복사
scp webhook_broadcast.py \
  user@192.168.10.7:/core/TD/shotgun_Webhook/webhooks/

# venv 복사
scp -r venv/webhook_broadcast \
  user@192.168.10.7:/core/TD/shotgun_Webhook/webhooks/venv/

# 서버에서 실행
ssh user@192.168.10.7
cd /core/TD/shotgun_Webhook/webhooks
venv/webhook_broadcast/.webhook_broadcast_env/bin/python webhook_broadcast.py
```

---

## 🔧 서비스로 등록 (옵션)

systemd 서비스로 등록하여 자동 시작:

```bash
# /etc/systemd/system/webhook-broadcast.service
[Unit]
Description=Webhook Broadcast Server (Port 8002)
After=network.target

[Service]
Type=simple
User=m83
WorkingDirectory=/core/TD/users/chulho/project/TPM2/MayaDataConverter
ExecStart=/core/TD/users/chulho/project/TPM2/MayaDataConverter/start_webhook.sh
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# 서비스 등록
sudo systemctl daemon-reload
sudo systemctl enable webhook-broadcast
sudo systemctl start webhook-broadcast

# 상태 확인
sudo systemctl status webhook-broadcast
```

---

## 📝 참고사항

- **포트**: 8002 (event_broadcaster.py와 동일)
- **WebSocket 엔드포인트**: `ws://192.168.10.7:8002/ws/tool`
- **HTTP 엔드포인트**:
  - POST `/tractor-message` - Tractor Job 완료 알림
  - POST `/webhook/ftp-update` - FTP 업데이트 알림

---

## 🔍 문제 해결

### 포트 충돌 시
```bash
# 포트 8002 사용 중인 프로세스 확인
netstat -tuln | grep 8002
lsof -i :8002

# 프로세스 종료
kill -9 <PID>
```

### 로그 확인
```bash
# 실시간 로그
tail -f webhook.log

# 또는 직접 실행으로 로그 확인
./start_webhook.sh
```
