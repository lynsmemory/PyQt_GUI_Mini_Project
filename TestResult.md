# Trillion Turtlebot3 PyQt GUI TestCase

## 1. 연결 및 초기 설정 (Connection & Setup)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-1.1** | ROS 2 연결 성공 | 앱 실행 상태 | 1. Domain ID, Namespace 입력<br>2. [Connect] 버튼 클릭 | Log 창에 'ROS 2 connected' 출력, Robot Status가 파란색 'Robot Connected'로 변경됨. | Pass |
| **TC-1.2** | ROS 2 중복 연결 방지 | 이미 Connect 된 상태 | 1. [Connect] 버튼 다시 클릭 | Log 창에 'ROS 2 is already connected' 출력되며 중복 실행되지 않음. | Pass |
| **TC-1.3** | ROS 2 연결 해제 | Connect 된 상태 | 1. [Disconnect] 버튼 클릭 | Log 창에 'ROS 2 disconnected' 출력, 상태창이 'Connecting...' 또는 초기화됨. | Pass |
| **TC-1.4** | 앱 종료(Exit) 및 클린업 | 임의의 상태 | 1. [Exit] 버튼 클릭 | 주행 명령(0.0) 전송, ROS 통신 종료, 원격 SSH 프로세스(kill) 명령 전송 후 앱 정상 종료. | Pass |

---

## 2. 원격 프로세스 제어 (Remote Bringup & Navigation)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-2.1** | 원격 Bringup 실행 | Turtlebot ID, IP 입력됨 | 1. [Run Bringup] 버튼 클릭 | SSH를 통해 원격 로봇에 접속하여 기존 프로세스(lds 등) kill 후 `turtlebot3_bringup` 및 `audio_output_node` 실행. Log 출력. | Pass |
| **TC-2.2** | 원격 Nav2 실행 | 접속 정보 입력됨 | 1. [Run Nav2] 버튼 클릭 | 로컬 PC에서 `turtlebot3_navigation2` 런치 파일이 지정된 맵(`classroom.yaml`)과 함께 실행됨. | Pass |
| **TC-2.3** | 원격 Teleop 실행 | 접속 정보 입력됨 | 1. [Run Teleop] 버튼 클릭 | `turtlebot3_teleop_keyboard` 노드가 실행됨. | Pass |
| **TC-2.4** | 프로세스 강제 종료 | Bringup 등 실행 중 | 1. [Stop Bringup] 버튼 클릭 | 서브프로세스 종료 및 원격 SSH를 통해 `pkill` 스크립트가 실행되어 구동 중인 로봇 노드가 모두 종료됨. | Pass |

---

## 3. 수동 주행 제어 (Teleop Velocity Control)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-3.1** | 전진 / 후진 이동 | ROS 2 연결됨 | 1. Linear m/s 값 설정<br>2. [Forward] / [Backward] 클릭 | `/cmd_vel` 토픽으로 설정된 Linear 값(+/-)과 Angular(0.0) 값이 Publish 됨. | Pass |
| **TC-3.2** | 좌회전 / 우회전 | ROS 2 연결됨 | 1. Angular rad/s 값 설정<br>2. [Left] / [Right] 클릭 | `/cmd_vel` 토픽으로 Linear(0.0)과 설정된 Angular 값(+/-)이 Publish 됨. | Pass |
| **TC-3.3** | 정지(Stop) 명령 | 주행 중 | 1. [Stop] 버튼 클릭 | `/cmd_vel` 토픽으로 Linear(0.0), Angular(0.0) 값이 Publish 되어 로봇이 정지함. | Pass |

---

## 4. 네비게이션 및 웨이포인트 (Navigation 2 & Waypoints)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-4.1** | 초기 위치(Initial Pose) | ROS 2 연결됨 | 1. X, Y, Yaw 설정<br>2. [Set Initial Pose] 클릭 | `/initialpose` 토픽으로 Pose 데이터가 정상 Publish 됨. | Pass |
| **TC-4.2** | 단일 목표 지점 전송 | ROS 2 연결됨 | 1. X, Y, Yaw 설정<br>2. [Send Goal] 클릭 | Action Client를 통해 `MapsToPose` 목표 전달, 상태창에 "Moving to Waypoint" 표시. | Pass |
| **TC-4.3** | 프리셋(Preset) 로드 | - | 1. Preset 콤보박스 선택<br>2. [Load Preset] 클릭 | X, Y, Yaw Spinbox 값이 선택한 프리셋(Home, Point1, Point2) 값으로 자동 갱신됨. | Pass |
| **TC-4.4** | 주행 중단 (Cancel Goal) | 목적지로 이동 중 | 1. [Cancel_goal] 또는 [Moving Cancel] 클릭 | Action Client에 cancel 요청 전송, 상태창에 "Waitng" 표시. | Pass |
| **TC-4.5** | YAML 파일 로드 확인 | `waypoints.yaml`, `trajectories.yaml` 존재 | 1. 앱 실행 | YAML 파일이 정상 파싱되어 Waypoint 콤보박스와 Trajectory 콤보박스에 목록이 추가됨. YAML 라벨에 파일명 표기. | Pass |
| **TC-4.6** | 단일 웨이포인트 이동 | YAML 로드 완료 | 1. 웨이포인트 선택<br>2. [Moving Waypoint] 클릭 | 설정된 위치 정보로 `MapsToPose` 수행, 지정된 TTS 텍스트가 있을 경우 자동 음성 출력. | Pass |
| **TC-4.7** | 다중 웨이포인트(Trajectory) | YAML 로드 완료 | 1. Trajectory 선택<br>2. [Moving Trajectory] 클릭 | `FollowWaypoints` Action 요청. 진행 상태에 따라 각 웨이포인트 도달 시 매핑된 TTS 음성 자동 출력. | Pass |

---

## 5. 상태 모니터링 (Robot Status & Sensors)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-5.1** | 배터리 상태 업데이트 | 배터리 토픽 수신 중 | 1. 배터리 상태(80%, 50%, 20%) 변경 수신 | - >= 80%: "Good" (초록색)<br>- 50~79%: "Not Bad" (주황색)<br>- < 50%: "Charging Now" (빨간색) 및 전압/프로그레스바 갱신. | Pass |
| **TC-5.2** | 장애물 감지(LiDAR) | 스캔 토픽 수신 중 | 1. 라이다 최소 거리 0.3m 미만 감지<br>2. 0.3m 이상 감지 | - 0.3m 미만: "ObS within 0.3M" (빨간색 텍스트)<br>- 0.3m 이상: "Safe" (초록색 텍스트) | Pass |
| **TC-5.3** | 오도메트리(Odometry) 표시 | 오돔 토픽 수신 중 | 1. 로봇 이동 | Odometry View 그룹박스의 X, Y, Yaw LCD Number 패널 수치가 로봇 이동에 따라 실시간으로 변동됨. | Pass |
| **TC-5.4** | 오도메트리 리셋 | - | 1. [Reset View] 클릭 | X, Y, Yaw LCD Number 패널 수치가 0.00으로 초기화됨. (실제 로봇 odom 토픽이 리셋되는 것은 아님 주의) | Pass |

---

## 6. 오디오 및 음성 명령 (Audio Commands)

| Test ID | 테스트 항목 | 사전 조건 | 테스트 단계 | 예상 결과 | 확인 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-6.1** | TTS 텍스트 출력 | 문장 입력됨 | 1. 텍스트 입력 후 [TTS Output] 클릭 | `AudioCommand` 토픽에 `TYPE_TTS`로 입력한 텍스트와 설정된 볼륨이 Publish 됨. | Pass |
| **TC-6.2** | 빈 TTS 텍스트 예외 처리 | 텍스트 미입력 | 1. 텍스트 없이 [TTS Output] 클릭 | 'Write TTS Text.' 경고(QMessageBox) 팝업 발생. | Pass |
| **TC-6.3** | 효과음(Effect) 출력 | - | 1. Sound Type 선택 후 [E.F Output] 클릭 | `AudioCommand` 토픽에 `TYPE_EFFECT`로 선택한 Sound ID(start, goal 등)가 Publish 됨. | Pass |
| **TC-6.4** | 복합 명령(E.F + TTS) 전송 | 문장 입력됨 | 1. 텍스트 및 효과음 설정 후 [E.F + TTS O.P] 클릭 | `AudioCommand` 토픽에 `TYPE_TTS_AND_EFFECT`로 텍스트와 Sound ID가 동시에 Publish 됨. | Pass |