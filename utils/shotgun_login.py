#!/usr/bin/env python3
"""ShotgunService를 하드코딩 자격증명으로 호출하는 예시"""

from src.services.shotgun_service import ShotgunCredentials, ShotgunService



def main():
    creds = ShotgunCredentials(
        site="https://m83.shotgunstudio.com",
        script_name="MayaSceneCheckup",
        script_key="yjwkzgjbspjuth5wg(iggVmym",
        proxy="192.168.10.15:3128",
    )

    service = ShotgunService(credentials=creds)
    shotgun = service.login()
    print(f"Shotgun 세션 확보됨: {shotgun}")


if __name__ == "__main__":
    main()
