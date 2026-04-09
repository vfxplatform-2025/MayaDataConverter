Maya Texture Converter 툴 UI 디자인 요약
📋 프로젝트 개요

목적: Maya 파일의 텍스처 경로를 Windows → Linux로 변환하고 Tractor 렌더팜으로 전송
기술: Python 3.9, PySide2, Rocky Linux 8
파일: /mnt/user-data/outputs/maya_converter_final.jsx (React 프리뷰)

🎨 최종 UI 구조
1. 헤더

왼쪽: 아이콘 + "Maya Texture Converter" 타이틀
오른쪽: Settings 버튼 + 사용자 프로필 (이름, 역할, 아바타)
탭: [컨버팅] [데이터 펍] (두 가지 모드)

2. 설정 카드

프로젝트 카드 (왼쪽): TPM2 표시
설정 (오른쪽, 세로 정렬):

컨버팅 모드: Maya 버전 / 소스 디렉토리 / 목적지 디렉토리(/show/TPM2)
데이터 펍 모드: 소스 디렉토리 / 목적지 디렉토리(/show/TPM2/X)



3. 파일 리스트 영역

탭 필터: [전체] [대기] [처리중] [완료] [실패] [History]
액션 버튼 (탭 옆):

컨버팅: [파일 스캔] [Tractor 변환] [Priority: 100]
데이터 펍: [파일 스캔] [데이터 복사]



4. 테이블 (컴팩트)
컬럼: SELECT | ASSET | SCENE PATH | STATUS | LAST CONVERT | SCENE MTIME | LATEST | JOB ID

상태: RUNNING(노랑) / DONE(초록) / FAILED(빨강) / QUEUED(파랑)
LATEST: ✓(초록) / ✗(빨강)
간격 좁게 (py-1.5)

5. History 탭

날짜별 그룹핑 (최신 먼저)
컬럼: Asset | Scene Path | Status | Start Time | End Time | Job ID | User
테이블 형태 (카드 아님)

6. 오른쪽 사이드바

선택된 파일의 상세 정보 표시

🔑 핵심 기능

두 가지 모드: 컨버팅(경로 변환) / 데이터 펍(파일 복사)
Tractor 통합: 렌더팜으로 작업 제출 및 모니터링
상태 관리: 탭으로 파일 상태별 필터링
History: 과거 작업 이력 추적
최신 여부: LATEST 컬럼으로 변환 필요 파일 식별

📁 다음 단계

PySide2로 실제 구현
Tractor API 연동
Maya batch 스크립트 작성
파일 스캔 로직 구현
