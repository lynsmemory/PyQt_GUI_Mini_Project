import sys
import os
import math
import subprocess
import signal
import yaml
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from geometry_msgs.msg import Twist, PoseWithCovarianceStamped, PoseStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, BatteryState
from nav2_msgs.action import NavigateToPose, FollowWaypoints

from robot_audio_interfaces.msg import AudioCommand

from PyQt5.QtCore import QTimer
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox


def quaternion_to_yaw(q):
    siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
    cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    return math.atan2(siny_cosp, cosy_cosp)


def yaw_to_quaternion(yaw):
    half = yaw * 0.5
    return 0.0, 0.0, math.sin(half), math.cos(half)


class TrillionTurtleBot3GuiNode(Node):
    def __init__(self, namespace=''):
        super().__init__('trillion_turtlebot3_pyqt_gui')

        namespace = namespace.strip()
        if namespace.lower() in ['', 'empty', 'none', '/']:
            namespace = ''
        namespace = namespace.strip('/')

        prefix = f'/{namespace}/' if namespace else '/'
        cmd_topic = f'{prefix}cmd_vel'
        odom_topic = f'{prefix}odom'
        initpos_topic = f'{prefix}initialpose'
        navpos_topic = f'{prefix}navigate_to_pose'
        scan_topic = f'{prefix}scan'
        battery_topic = f'{prefix}battery_state'
        follow_waypoints_topic = f'{prefix}follow_waypoints'

        # Publishers
        self.cmd_pub = self.create_publisher(Twist, cmd_topic, 10)
        self.initial_pose_pub = self.create_publisher(PoseWithCovarianceStamped, initpos_topic, 10)
        self.audio_pub = self.create_publisher(AudioCommand, '/audio/command', 10)

        # Subscribers
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        self.odom_sub = self.create_subscription(Odometry, odom_topic, self.odom_callback, 10)
        self.scan_sub = self.create_subscription(LaserScan, scan_topic, self.scan_callback, qos_profile)
        self.battery_sub = self.create_subscription(BatteryState, battery_topic, self.battery_callback, 10)

        # Action Clients
        self.nav_client = ActionClient(self, NavigateToPose, navpos_topic)
        self.waypoint_client = ActionClient(self, FollowWaypoints, follow_waypoints_topic)

        # State Variables
        self.last_odom = None
        self.goal_handle = None
        self.last_battery_percentage = 0.0
        self.last_battery_voltage = 0.0
        self.last_scan_min = None

    def battery_callback(self, msg):
        self.last_battery_percentage = msg.percentage
        self.last_battery_voltage = msg.voltage

    def odom_callback(self, msg):
        self.last_odom = msg

    def scan_callback(self, msg):
        values = [v for v in msg.ranges if math.isfinite(v) and v > 0.0]
        self.last_scan_min = min(values) if values else None

    def publish_cmd(self, linear, angular):
        msg = Twist()
        msg.linear.x = float(linear)
        msg.angular.z = float(angular)
        self.cmd_pub.publish(msg)

    def publish_initial_pose(self, x, y, yaw):
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = 'map'
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.pose.position.x = float(x)
        msg.pose.pose.position.y = float(y)
        qx, qy, qz, qw = yaw_to_quaternion(yaw)
        msg.pose.pose.orientation.x = qx
        msg.pose.pose.orientation.y = qy
        msg.pose.pose.orientation.z = qz
        msg.pose.pose.orientation.w = qw
        msg.pose.covariance[0] = 0.25
        msg.pose.covariance[7] = 0.25
        msg.pose.covariance[35] = 0.0685
        self.initial_pose_pub.publish(msg)

    def send_goal(self, x, y, yaw, callback):
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = PoseStamped()
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        goal_msg.pose.pose.position.x = float(x)
        goal_msg.pose.pose.position.y = float(y)
        qx, qy, qz, qw = yaw_to_quaternion(yaw)
        goal_msg.pose.pose.orientation.x = qx
        goal_msg.pose.pose.orientation.y = qy
        goal_msg.pose.pose.orientation.z = qz
        goal_msg.pose.pose.orientation.w = qw

        if not self.nav_client.wait_for_server(timeout_sec=1.0):
            return False, 'Nav2 action server is not available'

        future = self.nav_client.send_goal_async(goal_msg)
        future.add_done_callback(callback)
        return True, f'Goal sent: x={x:.2f}, y={y:.2f}, yaw={yaw:.2f}'

    def send_waypoints(self, poses, callback, feedback_callback=None):
        goal_msg = FollowWaypoints.Goal()
        goal_msg.poses = poses
        if not self.waypoint_client.wait_for_server(timeout_sec=1.0):
            return False, 'FollowWaypoints action server is not available'
        
        send_kwargs = {}
        if feedback_callback:
            send_kwargs['feedback_callback'] = feedback_callback
            
        future = self.waypoint_client.send_goal_async(goal_msg, **send_kwargs)
        future.add_done_callback(callback)
        return True, f'Trajectory sent: {len(poses)} waypoints.'

    def cancel_goal(self):
        if self.goal_handle:
            self.goal_handle.cancel_goal_async()
            return True
        return False

    def publish_audio_command(self, cmd_type, text='', sound_id='', volume=1.0, repeat=1):
        msg = AudioCommand()
        msg.type = cmd_type
        msg.text = text
        msg.sound_id = sound_id
        msg.volume = float(volume)
        msg.repeat = int(repeat)
        self.audio_pub.publish(msg)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        
        ui_path = os.path.join(os.path.dirname(__file__), 'trillion_turtlebot3_pyqt_gui.ui')
        if not os.path.exists(ui_path):
            print(f"[UI Error] File is not Found: {ui_path}")
            sys.exit(1)
        uic.loadUi(ui_path, self)

        self.node = None
        self.processes = []
        self.waypoints = {}
        self.trajectories = {}

        self.nav_status = ""

        local_home = os.path.expanduser('~')

        self.waypoints_file = f"{local_home}/trillion_turtlebot3_pyqt_gui/config/waypoints.yaml"
        self.trajectories_file = f"{local_home}/trillion_turtlebot3_pyqt_gui/config/trajectories.yaml"
        self.load_yaml()

        self.connect_signals()

        self.ros_timer = QTimer(self)
        self.ros_timer.timeout.connect(self.spin_ros_once)

        self.ui_timer = QTimer(self)
        self.ui_timer.timeout.connect(self.refresh_robot_status)
        self.ui_timer.start(200)

        self.log('GUI started. Waiting for connection...')
        if hasattr(self, 'robot_state_lineedit'):
            self.robot_state_lineedit.setText("Waiting..")

    def load_yaml(self):
        print(f"\n[YAML Load] Waypoints Directory: {self.waypoints_file}")
        print(f"\n[YAML Load] Trajectories Directory: {self.trajectories_file}")

        if hasattr(self, 'yaml_label') and self.yaml_label:
            self.yaml_label.setText(os.path.basename(self.waypoints_file)
                                    + ' & '
                                    + os.path.basename(self.trajectories_file))

        if not os.path.exists(self.waypoints_file):
            print("[Error] Waypoints YAML File Not Found.")
            self.log("Waypoints YAML file not found, waypoint features disabled.")
            return

        try:
            with open(self.waypoints_file, 'r', encoding='utf-8') as f:
                wp_data = yaml.safe_load(f)
        except Exception as e:
            print(f"[Error] Waypoints YAML Parcing fail: {e}")
            self.log(f"Waypoints YAML parsing error: {e}")
            return

        if not os.path.exists(self.trajectories_file):
            print("[Error] Trajectories YAML File Not Found.")
            self.log("Trajectories YAML file not found, trajectory features disabled.")
            return

        try:
            with open(self.trajectories_file, 'r', encoding='utf-8') as f:
                traj_data = yaml.safe_load(f)
        except Exception as e:
            print(f"[Error] Trajectories YAML Parcing fail: {e}")
            self.log(f"Trajectories YAML parsing error: {e}")
            return

        waypoint_list = wp_data.get('waypoints') or []
        trajectory_list = traj_data.get('trajectories') or []

        if not waypoint_list and not trajectory_list:
            self.log("YAML file is empty.")
            return

        self.waypoint_single_box_combobox.clear()
        self.trajectory_box_combobox.clear()

        for wp in waypoint_list:
            name = wp.get('name')
            if name:
                self.waypoints[name] = wp
                self.waypoint_single_box_combobox.addItem(name)

        for traj in trajectory_list:
            name = traj.get('name')
            if name:
                self.trajectories[name] = traj.get('waypoints', [])
                self.trajectory_box_combobox.addItem(name)

        try:
            self.trajectory_box_combobox.currentIndexChanged.disconnect()
        except TypeError:
            pass

        self.trajectory_box_combobox.currentIndexChanged.connect(self.show_trajectory_info)
        self.show_trajectory_info()
        print(f"[Complete] Waypoints: {len(waypoint_list)}, Trajectories {len(trajectory_list)} Loaded")

    def show_trajectory_info(self):
        traj_name = self.trajectory_box_combobox.currentText()
        if traj_name in self.trajectories:
            wp_names = self.trajectories[traj_name]
            if hasattr(self, 'trajectory_box_label') and self.trajectory_box_label:
                self.trajectory_box_label.setText(' -> '.join(wp_names))

    def make_pose(self, waypoint_name):
        wp = self.waypoints[waypoint_name]
        
        frame_id = wp.get('frame_id', 'map') 

        pose = PoseStamped()
        pose.header.frame_id = frame_id
        if self.node:
            pose.header.stamp = self.node.get_clock().now().to_msg()

        pose.pose.position.x = float(wp['x'])
        pose.pose.position.y = float(wp['y'])

        yaw_rad = float(wp['yaw']) 

        qx, qy, qz, qw = yaw_to_quaternion(yaw_rad)
        pose.pose.orientation.x = qx
        pose.pose.orientation.y = qy
        pose.pose.orientation.z = qz
        pose.pose.orientation.w = qw

        return pose

    def connect_signals(self):
        self.connect.clicked.connect(self.connect_ros)
        self.disconnect.clicked.connect(self.disconnect_ros)
        self.exit.clicked.connect(self.close)

        self.runbringup.clicked.connect(self.launch_bringup_and_audio)

        local_home = os.path.expanduser('~')
        map_path = f"{local_home}/trillion_turtlebot3_pyqt_gui/maps/classroom.yaml"
        self.runnav2.clicked.connect(
            lambda: self.run_command(
                'nav2',
                ['ros2', 'launch', 'turtlebot3_navigation2', 'navigation2.launch.py', 'use_sim_time:=false',
                 f'map:={map_path}']
            )
        )
        self.runteleop.clicked.connect(
            lambda: self.run_command('teleop', ['ros2', 'run', 'turtlebot3_teleop', 'teleop_keyboard'])
        )
        self.stopbringup.clicked.connect(self.stop_processes)
        self.stopnav2.clicked.connect(self.navtel_stop_processes)
        self.stopteleop.clicked.connect(self.navtel_stop_processes)

        self.forward.clicked.connect(lambda: self.send_velocity(self.linear_spinBox.value(), 0.0))
        self.backward.clicked.connect(lambda: self.send_velocity(-self.linear_spinBox.value(), 0.0))
        self.left.clicked.connect(lambda: self.send_velocity(0.0, self.angular_spinBox.value()))
        self.right.clicked.connect(lambda: self.send_velocity(0.0, -self.angular_spinBox.value()))
        self.stop.clicked.connect(lambda: self.send_velocity(0.0, 0.0))

        self.load_preset.clicked.connect(self.load_preset_goal)
        self.reset_odom.clicked.connect(self.reset_odom_display)
        self.initial_pose.clicked.connect(self.set_initial_pose)
        self.send_goal.clicked.connect(self.send_nav_goal)
        self.cancel_goal.clicked.connect(self.cancel_nav_goal)
        self.moving_cancel.clicked.connect(self.cancel_nav_goal)

        self.tts_button.clicked.connect(self.send_tts_audio)
        self.sound_button.clicked.connect(self.send_effect_audio)
        self.all_button.clicked.connect(self.send_all_audio)

        self.waypoint_single_box_button.clicked.connect(self.go_to_waypoint)
        self.trajectory_box_button.clicked.connect(self.go_to_trajectory)

    def launch_bringup_and_audio(self):
        t_id = self.turtlebotid.text().strip() or 'trillion'
        t_ip = self.ip_address.text().strip() or '192.168.210.100'
        domain_id = self.domain_id_Box.text().strip() or '10'

        self.run_command(
            'bringup',
            ['ssh', '-tt', f"{t_id}@{t_ip}",
             'sleep 2 && '
             'source /opt/ros/humble/setup.bash && '
             'source ~/turtlebot3_ws/install/setup.bash && '
             'export TURTLEBOT3_MODEL=burger && '
             'export LDS_MODEL=LDS-03 && '
             f'export ROS_DOMAIN_ID={domain_id} && '
             'ros2 launch turtlebot3_bringup robot.launch.py']
        )

        self.run_command(
            'audio_node',
            ['ssh', '-tt', f"{t_id}@{t_ip}",
             'sleep 3 && ' 
             'source /opt/ros/humble/setup.bash && '
             'source ~/turtlebot3_ws/install/setup.bash && '
             f'export ROS_DOMAIN_ID={domain_id} && '
             'ros2 run robot_audio_output audio_output_node']
        )

    def spin_ros_once(self):
        if self.node:
            rclpy.spin_once(self.node, timeout_sec=0.0)

    def refresh_robot_status(self):
        if not self.node:
            self.robot_state_lineedit.setText("Connecting...")
            self.software_status_lineedit.setText("")
            self.detective_obstacle_lineedit.setText("")
            return

        self.robot_state_lineedit.setText("Robot Connected")
        color = "blue"
        self.robot_state_lineedit.setStyleSheet(f"color: {color};")

        odom = self.node.last_odom
        if odom:
            p = odom.pose.pose.position
            yaw = quaternion_to_yaw(odom.pose.pose.orientation)
            self.odom_x_lcd.display(f'{p.x:.2f}')
            self.odom_y_lcd.display(f'{p.y:.2f}')
            self.odom_yaw_lcd.display(f'{yaw:.2f}')

        battery_val = int(self.node.last_battery_percentage)
        self.battery_bar.setValue(battery_val)

        if battery_val >= 80:
            status = "Good"
            color = "green"
        elif battery_val >= 50:
            status = "Not Bad"
            color = "orange"
        else:
            status = "Charging Now"
            color = "red"

        self.battery_status_lineedit.setText(status)
        self.battery_voltage_lineEdit.setText(f"{self.node.last_battery_voltage:.2f} V")
        self.battery_bar.setToolTip(f"Battery Status: {status} ({battery_val}%)")
        self.battery_status_lineedit.setStyleSheet(f"color: {color};")

        if self.node.last_scan_min is not None:
            if self.node.last_scan_min < 0.3:
                self.detective_obstacle_lineedit.setText("ObS within 0.3M")
                color = "red"
            else:
                self.detective_obstacle_lineedit.setText("Safe")
                color = "green"
        else:
            self.detective_obstacle_lineedit.setText("")

        self.detective_obstacle_lineedit.setStyleSheet(f"color: {color};")

        active_processes = [name for name, proc in self.processes if proc.poll() is None]

        if self.nav_status:
            self.software_status_lineedit.setText(self.nav_status)
        elif 'teleop' in active_processes:
            self.software_status_lineedit.setText("teleop Run")
        elif 'nav2' in active_processes:
            self.software_status_lineedit.setText("nav2 Run")
        elif 'bringup' in active_processes:
            self.software_status_lineedit.setText("bringup Run")
        else:
            self.software_status_lineedit.setText("Waiting..")

    def connect_ros(self):
        if self.node:
            self.log('ROS 2 is already connected')
            return

        domain_id = self.domain_id_Box.text().strip()
        os.environ['ROS_DOMAIN_ID'] = domain_id if domain_id else '10'

        if not rclpy.ok():
            rclpy.init(args=None)

        self.node = TrillionTurtleBot3GuiNode(self.namespace_box.text())
        self.ros_timer.start(20)
        self.log('ROS 2 connected')

    def disconnect_ros(self):
        if self.node:
            self.node.destroy_node()
            self.node = None
        self.ros_timer.stop()
        self.log('ROS 2 disconnected')

    def run_command(self, name, cmd):
        if name == 'bringup':
            t_id = self.turtlebotid.text().strip() or 'trillion'
            t_ip = self.ip_address.text().strip() or '192.168.210.100'
            subprocess.run(['ssh', f"{t_id}@{t_ip}", "pkill -9 -f 'lds' && pkill -9 -f 'hlds' && pkill -9 -f 'ld08'"], capture_output=True)

        env = os.environ.copy()
        env['TURTLEBOT3_MODEL'] = env.get('TURTLEBOT3_MODEL', 'burger')
        try:
            proc = subprocess.Popen(cmd, env=env, preexec_fn=os.setsid)
            self.processes.append((name, proc))
            self.log(f'{name} launched.')
        except Exception as exc:
            self.log(f'Launch failed: {exc}')

    def navtel_stop_processes(self):
        for name, proc in self.processes:
            if proc.poll() is None:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                self.log(f'{name} stopped.')

    def stop_processes(self):
        for name, proc in self.processes:
            if proc.poll() is None:
                proc.terminate()
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except:
                    pass
        self.processes.clear()

        t_id = self.turtlebotid.text().strip() or 'trillion'
        t_ip = self.ip_address.text().strip() or '192.168.210.100'
        self.log("Sending kill signal...")

        kill_script = """
        pkill -SIGINT -f 'ros2'
        pkill -SIGINT -f 'turtlebot3'
        pkill -SIGINT -f 'lds'
        sleep 3 
        pkill -9 -f 'ros2'
        pkill -9 -f 'turtlebot3'
        pkill -9 -f 'lds'
        pkill -9 -f 'ld08'
        pkill -9 -f 'hlds'
        pkill -9 -f 'micro_ros'
        """
        try:
            subprocess.run(['ssh', f"{t_id}@{t_ip}", 'bash', '-s'], input=kill_script, capture_output=True, text=True, timeout=5)
            self.log("Remote kill finished.")
        except Exception as e:
            self.log(f"Kill signal failed: {e}")

    def closeEvent(self, event):
        self.log("Closing application and cleaning up...")
        if self.node:
            self.send_velocity(0.0, 0.0)
            self.disconnect_ros()

        self.stop_processes()

        t_id = self.turtlebotid.text().strip() or 'trillion'
        t_ip = self.ip_address.text().strip() or '192.168.210.100'
        subprocess.run(['ssh', f"{t_id}@{t_ip}", "pkill -9 -f 'lds' && pkill -9 -f 'hlds' && pkill -9 -f 'ld08'"], capture_output=True)

        if rclpy.ok():
            rclpy.shutdown()
        event.accept()

    def send_velocity(self, linear, angular):
        if not self.node:
            self.log('Connect ROS 2 first')
            return
        self.node.publish_cmd(linear, angular)
        self.log(f'Publish /cmd_vel: lin={linear:.2f}, ang={angular:.2f}')

    def set_initial_pose(self):
        if not self.node: return
        self.node.publish_initial_pose(self.x_spinbox.value(), self.y_spinbox.value(), self.yaw_spinbox.value())
        self.log('Initial pose published')

    def send_nav_goal(self):
        if not self.node: return
        ok, text = self.node.send_goal(self.x_spinbox.value(), self.y_spinbox.value(), self.yaw_spinbox.value(), self._goal_response_callback)
        self.log(text)

    def _goal_response_callback(self, future):
        self.node.goal_handle = future.result()
        if self.node.goal_handle and self.node.goal_handle.accepted:
            self.log('Goal accepted')
            self.nav_status = "Moving to Waypoint"
            self.node.goal_handle.get_result_async().add_done_callback(self._goal_result_callback)
        else:
            self.log('Goal rejected')
            self.nav_status = "Rejected"

    def _goal_result_callback(self, future):
        self.nav_status = "Arrived at goal"
        self.log('Arrived at goal')

    def _trajectory_goal_response(self, future):
        self.node.goal_handle = future.result()
        if self.node.goal_handle.accepted:
            self.log('Trajectory accepted')
            self.nav_status = "Moving to Trajectory"
            self.node.goal_handle.get_result_async().add_done_callback(self._trajectory_result_callback)
        else:
            self.log('Trajectory rejected')
            self.nav_status = "Rejected"

    def _trajectory_result_callback(self, future):
        self.nav_status = "Trajectory finished"
        self.log('Trajectory finished')

    def _trajectory_feedback_callback(self, feedback_msg):
        current_idx = feedback_msg.feedback.current_waypoint
        
        if current_idx != self.last_processed_wp_idx and current_idx < len(self.current_trajectory_wp_names):
            self.last_processed_wp_idx = current_idx
            
            wp_name = self.current_trajectory_wp_names[current_idx]
            wp = self.waypoints.get(wp_name, {})
            tts_text = wp.get('tts', '')
            
            if tts_text:
                self.node.publish_audio_command(
                    AudioCommand.TYPE_TTS, 
                    text=tts_text, 
                    volume=self.get_audio_volume()
                )
                self.log(f"[Moving to {wp_name}] TTS Send: {tts_text}")

    def cancel_nav_goal(self):
        if not self.node: return
        if self.node.cancel_goal():
            self.nav_status = "Waitng"
            self.log('Goal cancel requested')

    def load_preset_goal(self):
        idx = self.preset_goal_CB.currentIndex()
        presets = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 1.57)]
        x, y, yaw = presets[idx]
        self.x_spinbox.setValue(x)
        self.y_spinbox.setValue(y)
        self.yaw_spinbox.setValue(yaw)
        self.log(f'Preset loaded: x={x}, y={y}, yaw={yaw}')

    def reset_odom_display(self):
        self.odom_x_lcd.display('0.00')
        self.odom_y_lcd.display('0.00')
        self.odom_yaw_lcd.display('0.00')

    def get_audio_volume(self):
        return float(self.spinBox.value()) / 10.0

    def send_tts_audio(self):
        if not self.node: return
        text = self.audio_text_box.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, 'Warning', 'Write TTS Text.')
            return
        self.node.publish_audio_command(AudioCommand.TYPE_TTS, text=text, volume=self.get_audio_volume())
        self.log('Sent TTS audio command')

    def send_effect_audio(self):
        if not self.node: return
        sound_id = self.sound_combo_box.currentText().lower()
        self.node.publish_audio_command(AudioCommand.TYPE_EFFECT, sound_id=sound_id, volume=self.get_audio_volume())
        self.log(f'Sent sound effect command: {sound_id}')

    def send_all_audio(self):
        if not self.node: return
        text = self.audio_text_box.toPlainText().strip()
        sound_id = self.sound_combo_box.currentText().lower()
        self.node.publish_audio_command(AudioCommand.TYPE_TTS_AND_EFFECT, text=text, sound_id=sound_id, volume=self.get_audio_volume())
        self.log('Sent Effect + TTS command')

    def go_to_waypoint(self):
        if not self.node: return
        wp_name = self.waypoint_single_box_combobox.currentText()
        if not wp_name: return
        
        wp = self.waypoints.get(wp_name, {})
        tts_text = wp.get('tts', '')
        
        if tts_text:
            self.node.publish_audio_command(
                AudioCommand.TYPE_TTS, 
                text=tts_text, 
                volume=self.get_audio_volume()
            )
            self.log(f"TTS Send: {tts_text}")

        pose = self.make_pose(wp_name)
        ok, text = self.node.send_goal(pose.pose.position.x, pose.pose.position.y, 
                                       quaternion_to_yaw(pose.pose.orientation), 
                                       self._goal_response_callback)
        self.log(f"Waypoint Goal: {wp_name} - {text}")

    def go_to_trajectory(self):
        if not self.node: return
        traj_name = self.trajectory_box_combobox.currentText()
        if not traj_name: return

        self.current_trajectory_wp_names = self.trajectories.get(traj_name, [])
        poses = [self.make_pose(name) for name in self.current_trajectory_wp_names if name in self.waypoints]
        
        self.last_processed_wp_idx = -1
        
        if poses:
            self.node.send_waypoints(poses, self._trajectory_goal_response, self._trajectory_feedback_callback)
            self.log(f"Trajectory sent: {traj_name}")

    def log(self, text):
        self.LogText.addItem(text)
        self.LogText.scrollToBottom()
        print(text)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()