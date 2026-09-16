"""UR5 팔 노드. 관절 명령, 그리퍼 명령, `arm/at_home`. manipulation 담당.

계약 [배송 한 바퀴 v1](../../../docs/architecture/delivery-contract-v1.md) 2.1·2.3·5절.

- 내는 것: `/<robot>/arm/joint_command` (UR5 6개만, position), `/<robot>/gripper/command`,
  `/<robot>/arm/at_home` (5 Hz), `/events`
- 받는 것: `/<robot>/joint_states`, `/<robot>/gripper/holding`, `/<robot>/base/stopped`, `/events`
- stale 판정은 수신 노드의 steady clock(wall), 이벤트 stamp 는 sim time (계약 4절).
- 활성 goal 이 없으면 관절 명령을 내지 않는다 (계약 5절 "정지 보장").

DH·관절 이름·관절 한계·홈 자세·속도는 전부 파라미터다. 기본값은 UR5 제원의 표준값이고
실제 USD 자산 값은 **마스터에서 확인**한다.
"""

import threading
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from rokey_p3_interfaces.msg import Event
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool

from rokey_p3_manipulation import ur5_kinematics as kin

# 계약 10절 v1.1 에서 Event.msg 상수로 들어온다. 머지 후 Event.PICK_ATTEMPT 로 교체.
EVENT_PICK_ATTEMPT = 'PICK_ATTEMPT'
EVENT_ARM_HOME = 'ARM_HOME'
EVENT_RESET_DONE = 'RESET_DONE'

# 계약 4절: 상태 토픽(H) 1.0 s, joint_command 0.5 s. 전부 wall 로 잰다.
STALE_STATUS_S = 1.0
STALE_JOINTS_S = 1.0

# QoS (계약 2절 약어)
QOS_RELIABLE = QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
                          durability=DurabilityPolicy.VOLATILE,
                          history=HistoryPolicy.KEEP_LAST, depth=10)
QOS_HEARTBEAT = QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
                           durability=DurabilityPolicy.VOLATILE,
                           history=HistoryPolicy.KEEP_LAST, depth=1)
QOS_SENSOR = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT,
                        durability=DurabilityPolicy.VOLATILE,
                        history=HistoryPolicy.KEEP_LAST, depth=5)
QOS_LATCHED_EVENTS = QoSProfile(reliability=ReliabilityPolicy.RELIABLE,
                                durability=DurabilityPolicy.TRANSIENT_LOCAL,
                                history=HistoryPolicy.KEEP_LAST, depth=500)


class Freshness:
    """마지막 수신 값과 그 시각(wall). 계약 4절의 stale 판정 하나를 담는다."""

    def __init__(self, stale_after_s):
        self._stale_after_s = stale_after_s
        self._value = None
        self._received_at = None

    def update(self, value):
        self._value = value
        self._received_at = time.monotonic()

    def clear(self):
        self._value = None
        self._received_at = None

    def get(self):
        """살아 있으면 값, 한 번도 못 받았거나 오래됐으면 None(unknown)."""
        if self._received_at is None:
            return None
        if time.monotonic() - self._received_at > self._stale_after_s:
            return None
        return self._value


class ArmNode(Node):
    """arm 노드."""

    def __init__(self):
        super().__init__('arm')

        self.declare_parameter('robot_id', 'amr_1')
        self.declare_parameter('joint_names', list(kin.UR5_JOINT_NAMES))
        # 홈 자세: USD 영점을 기본값으로 둔다. 실제 홈 자세는 도킹 자세에서
        # 벨트 끝에 닿는 자세로 마스터에서 측정해 이 파라미터에 넣는다.
        self.declare_parameter('home_joint_positions', [0.0] * 6)
        self.declare_parameter('home_tolerance_rad', 0.05)
        self.declare_parameter('joint_limits_low', [low for low, _ in kin.UR5_JOINT_LIMITS])
        self.declare_parameter('joint_limits_high', [high for _, high in kin.UR5_JOINT_LIMITS])
        self.declare_parameter('command_rate_hz', 20.0)
        self.declare_parameter('max_joint_speed', 0.5)
        self.declare_parameter('arm_base_frame', '')

        self._robot_id = self.get_parameter('robot_id').value
        self._joint_names = list(self.get_parameter('joint_names').value)
        self._home = np.asarray(self.get_parameter('home_joint_positions').value, dtype=float)
        self._home_tolerance = float(self.get_parameter('home_tolerance_rad').value)
        self._limits = tuple(zip(self.get_parameter('joint_limits_low').value,
                                 self.get_parameter('joint_limits_high').value))
        self._command_rate_hz = float(self.get_parameter('command_rate_hz').value)
        self._max_joint_speed = float(self.get_parameter('max_joint_speed').value)
        self._arm_base_frame = (self.get_parameter('arm_base_frame').value
                                or f'{self._robot_id}/base_link')

        if len(self._joint_names) != 6 or len(self._home) != 6 or len(self._limits) != 6:
            raise ValueError('joint_names, home_joint_positions, joint_limits 는 6개여야 한다')
        if not self.get_parameter('use_sim_time').value:
            self.get_logger().warn('use_sim_time 이 false 다. 계약 4절은 모든 노드가 sim time 이다.')

        self._lock = threading.Lock()
        self._joints = Freshness(STALE_JOINTS_S)
        self._holding = Freshness(STALE_STATUS_S)
        self._base_stopped = Freshness(STALE_STATUS_S)
        self._epoch = 0
        self._goal_active = False
        self._gripper_closed = False

        namespace = f'/{self._robot_id}'
        self._joint_command_pub = self.create_publisher(
            JointState, f'{namespace}/arm/joint_command', QOS_RELIABLE)
        self._gripper_pub = self.create_publisher(
            Bool, f'{namespace}/gripper/command', QOS_RELIABLE)
        self._at_home_pub = self.create_publisher(
            Bool, f'{namespace}/arm/at_home', QOS_HEARTBEAT)
        self._event_pub = self.create_publisher(Event, '/events', QOS_LATCHED_EVENTS)

        self.create_subscription(JointState, f'{namespace}/joint_states',
                                 self._on_joint_states, QOS_SENSOR)
        self.create_subscription(Bool, f'{namespace}/gripper/holding',
                                 self._on_holding, QOS_HEARTBEAT)
        self.create_subscription(Bool, f'{namespace}/base/stopped',
                                 self._on_base_stopped, QOS_HEARTBEAT)
        self.create_subscription(Event, '/events', self._on_event, QOS_LATCHED_EVENTS)

        # `arm/at_home` 는 5 Hz heartbeat 다 (계약 2.3절).
        self.create_timer(0.2, self._publish_at_home)

        self.get_logger().info(
            f'arm up. robot={self._robot_id} base_frame={self._arm_base_frame} '
            f'joints={self._joint_names}')

    # ---- 수신 ----------------------------------------------------------

    def _on_joint_states(self, msg):
        """UR5 6개만 뽑는다. 이름이 없으면 무시한다(dummy 조인트가 섞여 온다)."""
        index = {name: position for name, position in zip(msg.name, msg.position)}
        try:
            values = np.array([index[name] for name in self._joint_names], dtype=float)
        except KeyError:
            self.get_logger().warn(
                f'joint_states 에 UR5 관절이 없다. 기대: {self._joint_names}, 받음: {list(msg.name)}',
                throttle_duration_sec=5.0)
            return
        with self._lock:
            self._joints.update(values)

    def _on_holding(self, msg):
        with self._lock:
            self._holding.update(bool(msg.data))

    def _on_base_stopped(self, msg):
        with self._lock:
            self._base_stopped.update(bool(msg.data))

    def _on_event(self, msg):
        """epoch 는 orchestrator 만 발급한다. arm 은 본 것 중 가장 큰 값을 따른다(계약 4절)."""
        with self._lock:
            if msg.epoch > self._epoch:
                self._epoch = msg.epoch
        if msg.name == EVENT_RESET_DONE:
            self.on_reset(msg.epoch)

    def on_reset(self, epoch):
        """리셋 barrier 4단계: 캐시를 버리고 at_home 을 다시 계산한다(계약 6절)."""
        with self._lock:
            self._joints.clear()
            self._holding.clear()
            self._base_stopped.clear()
        self.get_logger().info(f'RESET_DONE epoch={epoch}. 캐시를 버리고 at_home 을 다시 낸다.')

    # ---- 상태 ----------------------------------------------------------

    def joint_positions(self):
        """살아 있는 UR5 관절값 6개. 1.0 s 안 오면 None."""
        with self._lock:
            return self._joints.get()

    def base_stopped(self):
        """`base/stopped` 의 현재 값. unknown 이면 None."""
        with self._lock:
            return self._base_stopped.get()

    def gripper_holding(self):
        """`gripper/holding` 의 현재 값. unknown 이면 None."""
        with self._lock:
            return self._holding.get()

    def epoch(self):
        with self._lock:
            return self._epoch

    def set_goal_active(self, active):
        """활성 goal 표시. false 면 관절 명령을 내지 않는다(계약 5절)."""
        with self._lock:
            self._goal_active = bool(active)

    def goal_active(self):
        with self._lock:
            return self._goal_active

    def at_home(self):
        """홈 자세 0.05 rad 이내 + 활성 goal 없음. 관절값이 unknown 이면 None."""
        joints = self.joint_positions()
        if joints is None:
            return None
        return kin.at_pose(joints, self._home, self._home_tolerance) and not self.goal_active()

    def _publish_at_home(self):
        """unknown 이면 아무것도 내지 않는다. 오래된 true 로 출발하지 않게 한다(계약 4절)."""
        value = self.at_home()
        if value is None:
            return
        self._at_home_pub.publish(Bool(data=value))

    # ---- 송신 ----------------------------------------------------------

    def send_joint_command(self, joints):
        """UR5 6개만 position 으로 낸다. 활성 goal 이 없거나 관절값이 stale 이면 내지 않는다."""
        if not self.goal_active():
            return False
        if self.joint_positions() is None:
            self.get_logger().warn('joint_states 가 1.0 s 없다. 관절 명령을 멈춘다.',
                                   throttle_duration_sec=1.0)
            return False
        message = JointState()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = list(self._joint_names)
        message.position = [float(value) for value in kin.clamp_to_limits(joints, self._limits)]
        self._joint_command_pub.publish(message)
        return True

    def set_gripper(self, closed):
        """Surface Gripper 명령. true = 닫기(흡착). Isaac 쪽 구현은 simulation 레인이다."""
        self._gripper_closed = bool(closed)
        self._gripper_pub.publish(Bool(data=self._gripper_closed))

    def gripper_closed(self):
        """arm 이 마지막으로 낸 그리퍼 명령. holding 이 이것과 어긋나면 낙하다."""
        return self._gripper_closed

    def publish_event(self, name, request_id='', order_id='', detail=''):
        """`/events`. stamp 는 sim time, epoch 는 필수다(계약 2.5절)."""
        message = Event()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = name
        message.request_id = request_id
        message.order_id = order_id
        message.robot_id = self._robot_id
        message.epoch = self.epoch()
        message.detail = detail
        self._event_pub.publish(message)

    # ---- 동작 ----------------------------------------------------------

    def home_joints(self):
        return np.array(self._home, dtype=float)

    def joint_limits(self):
        return self._limits

    def arm_base_frame(self):
        return self._arm_base_frame

    def sim_now(self):
        """sim time (초). 액션 타임아웃은 sim time 이다(계약 4절)."""
        return self.get_clock().now().nanoseconds * 1e-9

    def wait(self, sim_seconds, cancelled=None):
        """sim time 으로 기다린다. 취소되면 즉시 빠져나온다.

        `/clock` 이 멈추면 sim time 도 멈추므로 wall 상한(계약 4절 2.0 s 의 두 배)을 함께 둔다.
        """
        start_sim = self.sim_now()
        start_wall = time.monotonic()
        wall_limit = sim_seconds + 4.0
        while rclpy.ok():
            if cancelled is not None and cancelled():
                return False
            if self.sim_now() - start_sim >= sim_seconds:
                return True
            if time.monotonic() - start_wall > wall_limit:
                self.get_logger().warn('/clock 이 멈춘 것 같다. wall 상한에서 빠져나온다.')
                return False
            time.sleep(0.005)
        return False

    def move_to(self, target_joints, cancelled=None):
        """관절 공간 직선 경로를 궤적 점마다 낸다. 계약 2.1절 "궤적 점마다"."""
        current = self.joint_positions()
        if current is None:
            return False
        step = max(1e-3, self._max_joint_speed / max(1.0, self._command_rate_hz))
        period = 1.0 / max(1.0, self._command_rate_hz)
        for point in kin.interpolate_joint_path(current, target_joints, step):
            if cancelled is not None and cancelled():
                return False
            if not self.send_joint_command(point):
                return False
            if not self.wait(period, cancelled):
                return False
        return True

    def move_home(self, cancelled=None):
        """홈으로. 도착하면 ARM_HOME 이벤트를 낸다."""
        if not self.move_to(self.home_joints(), cancelled):
            return False
        self.publish_event(EVENT_ARM_HOME)
        return True


def main(args=None):
    """콘솔 진입점."""
    rclpy.init(args=args)
    node = ArmNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
