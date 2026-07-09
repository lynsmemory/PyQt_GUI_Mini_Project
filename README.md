# Trillion Turtlebot3 PyQt GUI Project

## 1. 프로젝트 이름
### Trillion Turtlebot3 PyQt GUI Project

## 2. 프로젝트 소개
 - Ubuntu Humble에서 PyQt 기반 ROS 2 GUI 프로그램 작성
 - TurtleBot3 배터리 잔량 및 전압 표시
 - `/cmd_vel` 값 모니터링 및 수동 조종
 - TurtleBot3 주요 토픽 상태 표시 (Odom, Scan 등)
 - 경유점(Waypoint) 등록 및 선택 이동 기능 구현 (`waypoints.yaml`)
 - 2개 이상의 경유점을 이은 궤적(Trajectory) 선택 주행 기능 구현 (`trajectories.yaml`)
 - **[추가]** 궤적(Trajectory) 주행 중 각 웨이포인트 도달 시 설정된 TTS 문장 자동 음성 출력 기능
 - gTTS 기반 음성 출력(TTS) 및 효과음 재생 기능 구현 (`robot_audio_interfaces` 커스텀 메시지 사용)
 - bringup, nav2, teleop 실행 버튼 추가 (SSH 원격 실행 지원)
 - 프로그램 상태 및 이벤트 로그 출력

## 3. 팀명 및 팀원
### Team Trillion
| 이름 | 역할 | 담당 작업 |
|---|---|---|
| 이영노 | ROS 2 | ROS2 연동, README 정리 |
| 박봉현 | PyQt | PyQt GUI, QA, PPT 작성 |

## 4. 개발 환경
 - Turtlebot3 : ROS 2 Humble / Raspberry Pi 4
 - Control PC : Linux Ubuntu 22.04.05 LTS

## 5. 테스트 환경
 - Turtlebot3 : ROS 2 Humble / Raspberry Pi 4
 - Control PC1 : Linux Ubuntu 22.04.05 LTS
 - Control PC2 : VM Linux Ubuntu 22.04.05 LTS (Windows11)

## 6. 설치해야 하는 패키지
### [제어 PC (Python GUI 구동용)]
```bash
sudo apt install python3-pyqt5
pip install pyyaml
```
#### [requirements.txt 파일을 사용 할 경우]
```bash
pip install -r requirements.txt
```

### [TurtleBot3 (오디오 출력 노드용)]
```bash
sudo apt install mpg123
pip install gTTS
```

## 7. 패키지 빌드 방법
### 1. ROS 2 워크스페이스로 이동
```bash
cd ~/trillion_turtlebot3_pyqt_gui
```

### 2. 패키지 빌드
```bash
colcon build --packages-up-to robot_audio_interfaces
colcon build --packages-select trillion_turtlebot3_pyqt_gui robot_audio_output
colcon build --packages-select trillion_turtlebot3_pyqt_gui trillion_turtlebot3_pyqt_gui
```

### 3. 환경 변수 적용
```bash
source install/setup.bash
```

## 8. 배포 및 설치 가이드 (터틀봇 세팅)
### 1. 제어 PC에서 터틀봇으로 프로젝트 전송
```bash
scp -r ~/trillion_turtlebot3_pyqt_gui 사용자명@터틀봇IP:~/
```

### 2. 터틀봇에서 의존성 설치
```bash
sudo apt update && sudo apt install mpg123
pip install gTTS
```

### 3. 터틀봇에서 빌드
```bash
cd ~/trillion_turtlebot3_pyqt_gui
colcon build --packages-up-to robot_audio_interfaces
colcon build
source install/setup.bash
```

## 9. 실행 방법
### 환경 변수 설정
```bash
source ~/trillion_turtlebot3_pyqt_gui/install/setup.bash
```

### [제어 PC] GUI 노드 실행
```bash
ros2 run trillion_turtlebot3_pyqt_gui trillion_turtlebot3_pyqt_gui
```

### [터틀봇] 오디오 노드 실행
```bash
ros2 run robot_audio_output audio_output_node
```


## 10. GUI 사용 방법
| 항목 | 내용 |
|---|---|
| Connect Box | 터틀봇과 연결할 Domain ID, Namespace, 터틀봇 IP 및 ID 입력 후 Connect |
| Bringup GUI | Turtlebot의 Bringup, Nav2, Teleop 노드를 원격 실행/종료 |
| Battery | 배터리 잔량(%) 및 전압(V) 실시간 확인 |
| Velocity Control | 속도 설정 및 방향 조종(Forward, Left, Right, Backward, Stop) |
| Audio Command GUI | TTS 텍스트 입력 및 효과음 선택 후 재생 |
| NAV2 Waypoint | 단일 경유점(waypoints.yaml) 또는 연속 궤적(trajectories.yaml) 주행 명령 |

## 11. 주요 기능 설명
- 실시간 모니터링: /odom 좌표 표시, /scan 기반 장애물 경고 (0.3m 이내 감지 시 텍스트 경고)
- 원격 제어: SSH 기반 프로세스 관리 및 원격 런치 파일 실행
- 오디오 출력: 커스텀 메시지(AudioCommand.msg)를 통한 TTS 음성 및 효과음 재생 노드 연동
- 피드백 연동 주행: 궤적(Trajectory) 액션 피드백을 수신하여, 각 경유점에 도착할 때마다 파일에 설정된 고유 TTS 자동 재생

## 12. 경유점 등록 방법
### config/waypoints.yaml 파일 수정:
1. waypoints 리스트에 이름(name) 추가
2. 좌표(x, y)와 방향(yaw) 입력
3. tts 항목에 출력할 문장 작성

## 13. trajectory 실행 방법
### config/trajectories.yaml 파일 수정 및 GUI 조작:

1. trajectories.yaml 파일 내 waypoints 리스트에 waypoints.yaml에 등록된 경유점 이름들을 순서대로 나열
2. GUI의 NAV2 Waypoint 그룹박스에서 원하는 궤적(Trajectory) 콤보박스 선택
3. Moving Trajectory 버튼을 클릭하여 연속 주행 시작

## 14. gTTS 사용 방법
1. 터틀봇 측 audio_output_node 실행 확인
2. GUI 오디오 입력창에 문장 작성 (TTS) 및 효과음(mp3) 선택
3. TTS Output, Sound Output 또는 All Output 버튼으로 재생 (볼륨 조절 지원)

## 15. bringup/nav2/teleop 버튼 사용 방법
- Run 버튼: SSH 접속 후 원격 런치 파일 실행
- Stop 버튼: 관련 프로세스 안전 종료

## 16. 로그 확인 방법
- GUI 하단 Log 리스트에서 시스템 이벤트 실시간 확인

## 17. 주의 사항
- 동일 네트워크(Wi-Fi) 연결 필수
- 비밀번호 없는 SSH 키 인증(keygen) 설정 권장
- 경로 및 궤적 구성을 위해 config/waypoints.yaml 및 config/trajectories.yaml 파일 필수

## 18. 실행 화면 예시
![GUI 실행 화면](./GUI_Image/screenshot.png)

## 19. 패키지 구조
```bash
src/
├── robot_audio_interfaces/             # 오디오 통신용 커스텀 메시지 패키지
│   ├── CMakeLists.txt
│   ├── include/
│   │   └── robot_audio_interfaces/
│   ├── msg/
│   │   └── AudioCommand.msg            # AudioCommand 메시지 정의
│   └── package.xml
├── robot_audio_output/                 # 오디오 출력 및 재생 노드 패키지
│   ├── package.xml
│   ├── resource/
│   ├── robot_audio_output/
│   │   ├── audio_output_node.py
│   │   └── __init__.py
│   ├── setup.py
│   └── sounds/                         # 효과음 파일 폴더
│       ├── error.mp3
│       ├── goal.mp3
│       ├── start.mp3
│       ├── warning.mp3
│       └── waypoint.mp3
└── trillion_turtlebot3_pyqt_gui/       # 메인 GUI 컨트롤 패키지
    ├── package.xml
    ├── resource/
    ├── setup.py
    └── trillion_turtlebot3_pyqt_gui/
        ├── __init__.py
        ├── trillion_turtlebot3_pyqt_gui.py
        └── trillion_turtlebot3_pyqt_gui.ui
```

## 20. 전체 폴더 구조
```bash
trillion_turtlebot3_pyqt_gui/
├── config/
│   ├── trajectories.yaml               # 다중 웨이포인트 궤적 묶음 설정 파일
│   └── waypoints.yaml                  # 단일 주행 웨이포인트 좌표 및 TTS 설정 파일
├── docs/
│   ├── gui_design.pdf
├── GUI_Image/                          # GUI 인터페이스용 이미지 자산
│   └── screenshot.png
├── maps/                               # 로봇 주행용 맵 파일
│   ├── classroom.pgm
│   └── classroom.yaml
├── README.md                           # 프로젝트 설명서
├── requirements.txt                    # python 외부 라이브러리
├── TestResult.md                         # Software TestResult
└── src/                                # ROS 2 패키지 소스
    ├── robot_audio_interfaces/         # 커스텀 메시지 패키지
    ├── robot_audio_output/             # 오디오(TTS/Sound) 출력 패키지
    └── trillion_turtlebot3_pyqt_gui/   # PyQt 기반 제어 GUI 패키지
```
