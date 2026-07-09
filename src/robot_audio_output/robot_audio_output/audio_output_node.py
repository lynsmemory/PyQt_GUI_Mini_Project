#!/usr/bin/env python3

import os
import queue
import shutil
import subprocess
import threading
import tempfile

import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

from gtts import gTTS

from robot_audio_interfaces.msg import AudioCommand

class AudioOutputNode(Node):
    def __init__(self):
        super().__init__('audio_output_node')

        self.declare_parameter('topic_name', '/audio/command')
        self.declare_parameter('sound_dir', '')
        self.declare_parameter('tts_language', 'ko')
        self.declare_parameter('tts_slow', False)
        self.declare_parameter('enable_tts', True)
        self.declare_parameter('enable_effect', True)

        self.topic_name = self.get_parameter('topic_name').value
        self.tts_language = self.get_parameter('tts_language').value
        self.tts_slow = bool(self.get_parameter('tts_slow').value)
        self.enable_tts = bool(self.get_parameter('enable_tts').value)
        self.enable_effect = bool(self.get_parameter('enable_effect').value)

        sound_dir_param = self.get_parameter('sound_dir').value

        if sound_dir_param:
            self.sound_dir = sound_dir_param
        else :
            self.sound_dir = os.path.join(
                get_package_share_directory('robot_audio_output'),
                'sounds'
            )

        self.sound_map = {
            'start': 'start.mp3',
            'waypoint': 'waypoint.mp3',
            'goal': 'goal.mp3',
            'warning': 'warning.mp3',
            'error': 'error.mp3',
        }

        self.current_process = None
        self.process_lock = threading.Lock()

        self.audio_queue = queue.Queue()

        self.worker_thread = threading.Thread(
            target=self.audio_worker,
            daemon=True
        )
        self.worker_thread.start()

        self.subscription = self.create_subscription(
            AudioCommand,
            self.topic_name,
            self.audio_command_callback,
            10
        )

        self.get_logger().info('Audio output node started')
        self.get_logger().info(f'Subscribe topic: {self.topic_name}')
        self.get_logger().info(f'Sound directory: {self.sound_dir}')
        self.get_logger().info('TTS engine: gTTS')
        self.get_logger().info('Audio player: mpg123')

    def audio_command_callback(self, msg: AudioCommand):
        if msg.type == AudioCommand.TYPE_STOP:
            self.clear_queue()
            self.stop_audio()
            return
        
        self.audio_queue.put(msg)

    def clear_queue(self):
        try:
            while True:
                self.audio_queue.get_nowait()
        except queue.Empty:
            pass

    def audio_worker(self):
        while rclpy.ok():
            try:
                msg = self.audio_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                self.process_audio_command(msg)
            except Exception as e:
                self.get_logger().error(f'Audio processing error: {e}')

    def process_audio_command(self, msg: AudioCommand):
        repeat = msg.repeat

        if repeat <= 0:
            repeat = 1

        volume = max(0.0, min(1.0, float(msg.volume)))

        for _ in range(repeat):
            if msg.type == AudioCommand.TYPE_TTS:
                self.play_tts(msg.text, volume)

            elif msg.type == AudioCommand.TYPE_EFFECT:
                self.play_effect(msg.sound_id, volume)

            elif msg.type == AudioCommand.TYPE_TTS_AND_EFFECT:
                self.play_effect(msg.sound_id, volume)
                self.play_tts(msg.text, volume)

            elif msg.type == AudioCommand.TYPE_STOP:
                self.stop_audio()

            else:
                self.get_logger().warn(f'Unknown audio command type: {msg.type}')

    def play_tts(self, text: str, volume: float = 1.0):
        if not self.enable_tts:
            return
        
        if not text:
            return
        if shutil.which('mpg123') is None:
            self.get_logger().error('mpg123 is not installed')
            return
        
        self.get_logger().info(f'TTS: {text} (Volume: {volume*100:.0f}%)')

        mp3_path = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix='.mp3'
            ) as temp_mp3:
                mp3_path = temp_mp3.name

            tts = gTTS(
                text=text,
                lang=self.tts_language,
                slow=self.tts_slow
            )

            tts.save(mp3_path)

            self.play_mp3_file(mp3_path, volume)

        except Exception as e:
            self.get_logger().error(f'gTTS error: {e}')

        finally:
            if mp3_path and os.path.exists(mp3_path):
                try:
                    os.remove(mp3_path)
                except Exception as e:
                    self.get_logger().warn(f'Failed to remove temp mp3 file: {e}')

    def play_effect(self, sound_id: str, volume: float = 1.0):
        if not self.enable_effect:
            return
        
        if not sound_id:
            return
        
        filename = self.sound_map.get(sound_id)

        if filename is None:
            self.get_logger().warn(f'Unknown sound_id: {sound_id}')
            return
        
        sound_path = os.path.join(self.sound_dir, filename)

        if not os.path.exists(sound_path):
            self.get_logger().warn(f'Sound file not found: {sound_path}')
            return
        
        self.get_logger().info(f'Play effect: {sound_id} (Volume: {volume*100:.0f}%)')

        self.play_mp3_file(sound_path, volume)

    def play_mp3_file(self, mp3_path: str, volume: float = 1.0):
        if shutil.which('mpg123') is None:
            self.get_logger().error('mpg123 is not installed')
            return
        
        scale_factor = int(volume * 32768)

        with self.process_lock:
            self.current_process = subprocess.Popen(
                ['mpg123', '-q', '-f', str(scale_factor), mp3_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

        try:
            self.current_process.wait()
        finally:
            with self.process_lock:
                self.current_process = None

    def stop_audio(self):
        with self.process_lock:
            if self.current_process is not None:
                try:
                    self.current_process.terminate()
                    self.current_process.wait(timeout=1.0)

                except Exception:
                    try:
                        self.current_process.kill()
                    except Exception:
                        pass

                self.current_process = None

        subprocess.run(
            ['pkill', '-f', 'mpg123'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

def main(args=None):
    rclpy.init(args=args)

    node = AudioOutputNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_audio()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()