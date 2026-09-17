"""M0609 팔 노드. `Refill` 서버, 관절·그리퍼 명령, `arm/at_home`. manipulation 담당(부 재범).

계약 [배송 한 바퀴 v1](../../../docs/architecture/delivery-contract-v1.md) 2.1·2.3·4·6·7절.
토픽 이름은 amr_1 팔과 같은 꼴이고 네임스페이스만 `m0609` 다.

- 내는 것: `/m0609/arm/joint_command` (6개, position), `/m0609/gripper/command`,
  `/m0609/arm/at_home` (5 Hz), `/events` (`REFILL_DONE`)
- 받는 것: `/m0609/joint_states`, `/m0609/gripper/holding`, `/events`
- 서버: `/m0609/refill` (`Refill`, 90 s sim)
- 인터락은 없다. M0609 는 조제실 고정이라 베이스가 없다(계약 5절은 amr_1 팔 것).
  활성 goal 도 홈 복귀도 없으면 관절 명령을 내지 않는다.
- 보충이 성공·실패로 끝나면 **홈에 돌아온 뒤에** 결과를 낸다. 결과를 받은 orchestrator 가 다음 goal 을 보낼 때
  팔은 홈이고 at_home 은 true 다(마클2 관측: 결과 뒤 slot_a_approach 에 멈춰 at_home=false). 취소는 결과를
  곧바로 내고 그 뒤 홈으로 간다. orchestrator 의 drain·대체 goal 이 종결을 cancel_wait_s(10 s wall)까지만 기다린다.
- 계약 6절 2 가 M0609 홈·그리퍼·캐니스터를 isaac 리셋 범위에 넣는다. 이 노드는 그와 별개로 취소된 뒤에도,
  `RESET_DONE` 뒤에도 스스로 홈으로 간다. 리셋 중 끊긴 복귀를 되살리고, 취소 뒤 리셋 전까지 홈 밖에
  머물지 않으려고다. 이미 홈이면 명령을 내지 않으므로 isaac 리셋과 겹치지 않는다.
- 결과 `lot_id` 는 지어내지 않는다. 물리에 로트가 없고 로트 데이터는 orchestrator 선반 값이다(계약 2.1절 끝).
  goal 에 lot 이 있으면 그대로, 없으면(지금 `Refill` goal) 빈 값이다.
- `RESET_BEGIN`(새 epoch)부터 같은 epoch 의 `RESET_DONE` 까지 관절·그리퍼 명령을 내지 않는다(계약 6절 0).
  실행 중 goal·홈 복귀·finally 의 복귀가 모두 멈추고 새 goal 은 거부한다. `RESET_DONE` 뒤 새 joint_states 로
  at_home 을 다시 보고, goal 로 홈을 떠났으면 기존대로 스스로 복귀한다.

v0 는 관절 공간 waypoint 티칭이다. 선반 1자리, 슬롯 a·b 의 접근·삽입 자세, 홈 자세를
파라미터로 받는다. 실행 중 FK·IK 솔버는 호출하지 않는다. USD 조인트 이름·관절 한계와
teach 값은 **마스터에서 확인**한다. Isaac `selfdemo` 의 Lula IK 는 별도 실행 경로다.
`open_loop` 이면 joint_states·holding 없이 시퀀스를 낸다(브릿지가 M0609 를 아직 안 낼 때).
"""

import contextlib
import threading
import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rokey_p3_interfaces.action import Refill
from rokey_p3_interfaces.msg import Event
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool

from rokey_p3_manipulation import refill_sequence as seq
from rokey_p3_manipulation.reset_fence import ResetFence
from rokey_p3_manipulation.arm_node import (
    QOS_HEARTBEAT,
    QOS_LATCHED_EVENTS,
    QOS_RELIABLE,
    QOS_SENSOR,
    STALE_JOINTS_S,
    STALE_STATUS_S,
    Freshness,
)

#: Doosan M0609 의 ROS 관절 이름 관례. USD 자산 이름은 마스터에서 확인해 파라미터로 덮는다.
DEFAULT_JOINT_NAMES = ('joint_1', 'joint_2', 'joint_3', 'joint_4', 'joint_5', 'joint_6')

STATUS_OK = 'ok'
STATUS_FAILED = 'failed'
STATUS_CANCELLED = 'cancelled'


class M0609ArmNode(Node):
    """m0609_arm 노드."""

    def __init__(self):
        super().__init__('m0609_arm')

        self.declare_parameter('robot_id', 'm0609')
        self.declare_parameter('joint_names', list(DEFAULT_JOINT_NAMES))
        self.declare_parameter('home_joint_positions', [0.0] * seq.DOF)
        for key in seq.POSE_KEYS:
            # 마스터에서 티칭한 관절값. 기본값 0 은 "아직 안 쟀다" 다.
            self.declare_parameter(f'{key}_joints', [0.0] * seq.DOF)
        self.declare_parameter('home_tolerance_rad', 0.05)
        self.declare_parameter('waypoint_tolerance_rad', 0.05)
        self.declare_parameter('waypoint_timeout_s', 10.0)
        # 기본값은 M0609 자산 한계(joint_3 ±150°, 나머지 ±360°). 다른 자산이면 파라미터로 덮는다.
        self.declare_parameter('joint_limits_low', [low for low, _ in seq.M0609_JOINT_LIMITS])
        self.declare_parameter('joint_limits_high', [high for _, high in seq.M0609_JOINT_LIMITS])
        self.declare_parameter('command_rate_hz', 20.0)
        self.declare_parameter('max_joint_speed', 0.5)
        self.declare_parameter('refill_timeout_s', 90.0)      # 계약 7절
        self.declare_parameter('grasp_settle_s', 0.5)
        self.declare_parameter('release_settle_s', 0.3)
        self.declare_parameter('hold_timeout_s', 2.0)
        # true 면 joint_states·holding 이 없어도 시퀀스를 낸다. 도착 확인·낙하 판정을 건너뛴다.
        self.declare_parameter('open_loop', False)

        self._robot_id = self.get_parameter('robot_id').value
        self._joint_names = list(self.get_parameter('joint_names').value)
        self._home = seq.check_joints('home_joint_positions',
                                      self.get_parameter('home_joint_positions').value)
        self._poses = {key: seq.check_joints(f'{key}_joints', self.get_parameter(f'{key}_joints').value)
                       for key in seq.POSE_KEYS}
        self._home_tolerance = float(self.get_parameter('home_tolerance_rad').value)
        self._waypoint_tolerance = float(self.get_parameter('waypoint_tolerance_rad').value)
        self._waypoint_timeout = float(self.get_parameter('waypoint_timeout_s').value)
        self._limits = tuple(zip(self.get_parameter('joint_limits_low').value,
                                 self.get_parameter('joint_limits_high').value, strict=True))
        self._command_rate_hz = float(self.get_parameter('command_rate_hz').value)
        self._max_joint_speed = float(self.get_parameter('max_joint_speed').value)
        self._refill_timeout = float(self.get_parameter('refill_timeout_s').value)
        self._grasp_settle = float(self.get_parameter('grasp_settle_s').value)
        self._release_settle = float(self.get_parameter('release_settle_s').value)
        self._hold_timeout = float(self.get_parameter('hold_timeout_s').value)
        self._open_loop = bool(self.get_parameter('open_loop').value)

        if len(self._joint_names) != seq.DOF or len(self._limits) != seq.DOF:
            raise ValueError(f'joint_names, joint_limits 는 {seq.DOF}개여야 한다')
        if not self.get_parameter('use_sim_time').value:
            self.get_logger().warn('use_sim_time 이 false 다. 계약 4절은 모든 노드가 sim time 이다.')

        self._lock = threading.Lock()
        self._joints = Freshness(STALE_JOINTS_S)
        self._holding = Freshness(STALE_STATUS_S)
        self._commanded = tuple(self._home)
        self._epoch = 0
        self._goal_active = False
        self._homing = False
        self._homing_cancelled = False
        self._homing_thread = None
        # goal 을 받은 뒤 홈 복귀를 끝내기 전까지 true. 리셋 뒤 다시 복귀할지 정한다.
        self._left_home = False
        self._gripper_closed = False
        self._holding_seen = False       # 기동 뒤 holding 을 한 번이라도 받았나(쥔 채 시작 경고 한 번)
        self._fence = ResetFence()
        # 노드를 내리는 중. 보충·홈 복귀가 멈추고 관절·그리퍼 명령·이벤트를 더 내지 않는다.
        self._closing = threading.Event()

        self._callbacks = ReentrantCallbackGroup()
        namespace = f'/{self._robot_id}'
        self._joint_command_pub = self.create_publisher(
            JointState, f'{namespace}/arm/joint_command', QOS_RELIABLE)
        self._gripper_pub = self.create_publisher(Bool, f'{namespace}/gripper/command', QOS_RELIABLE)
        self._at_home_pub = self.create_publisher(Bool, f'{namespace}/arm/at_home', QOS_HEARTBEAT)
        self._event_pub = self.create_publisher(Event, '/events', QOS_LATCHED_EVENTS)

        self.create_subscription(JointState, f'{namespace}/joint_states', self._on_joint_states,
                                 QOS_SENSOR, callback_group=self._callbacks)
        self.create_subscription(Bool, f'{namespace}/gripper/holding', self._on_holding,
                                 QOS_HEARTBEAT, callback_group=self._callbacks)
        self.create_subscription(Event, '/events', self._on_event, QOS_LATCHED_EVENTS,
                                 callback_group=self._callbacks)
        # `arm/at_home` 는 5 Hz heartbeat 다 (계약 2.3절).
        self.create_timer(0.2, self._publish_at_home, callback_group=self._callbacks)

        self._refill_server = ActionServer(
            self, Refill, f'{namespace}/refill',
            execute_callback=self._execute_refill,
            goal_callback=self._accept_refill,
            cancel_callback=self._accept_cancel,
            callback_group=self._callbacks)

        self.get_logger().info(
            f'm0609_arm up. robot={self._robot_id} joints={self._joint_names} '
            f'open_loop={self._open_loop}')

    # ---- 수신 ----------------------------------------------------------

    def _on_joint_states(self, msg):
        """M0609 6개만 뽑는다. 이름이 없으면 무시한다."""
        index = dict(zip(msg.name, msg.position, strict=False))
        try:
            values = tuple(float(index[name]) for name in self._joint_names)
        except KeyError:
            self.get_logger().warn(
                f'joint_states 에 M0609 관절이 없다. 기대: {self._joint_names}, 받음: {list(msg.name)}',
                throttle_duration_sec=5.0)
            return
        with self._lock:
            self._joints.update(values)

    def _on_holding(self, msg):
        with self._lock:
            self._holding.update(bool(msg.data))
            first, self._holding_seen = not self._holding_seen, True
        if first and msg.data:
            # 쥔 채 종료(#113) 뒤 재기동일 수 있다. 자동으로 열면 쥔 물체를 떨어뜨리므로 열지 않는다.
            self.get_logger().warn('쥔 채 시작했다(gripper/holding=true). 다음 보충은 그리퍼를 열고 시작한다.')

    def _on_event(self, msg):
        """epoch 는 orchestrator 만 발급한다. 본 것 중 가장 큰 값을 따른다(계약 4절)."""
        with self._lock:
            if msg.epoch > self._epoch:
                self._epoch = msg.epoch
        if msg.name == Event.RESET_BEGIN:
            self.on_reset_begin(msg.epoch)
        elif msg.name == Event.RESET_DONE:
            self.on_reset(msg.epoch)

    def on_reset_begin(self, epoch):
        """계약 6절 0: 같은 epoch 의 RESET_DONE 까지 관절·그리퍼 명령을 멈추고 isaac 에 양보한다."""
        with self._lock:
            if not self._fence.begin(epoch):
                return
        self.stop_homing()
        self.get_logger().info(f'RESET_BEGIN epoch={epoch}. RESET_DONE 까지 관절·그리퍼 명령을 내지 않는다.')

    def on_reset(self, epoch):
        """리셋 barrier 4단계: 캐시를 버리고 at_home 을 다시 계산한다(계약 6절).

        isaac 리셋(계약 6절 2)과 별개로, 1단계 cancel 뒤 시작한 복귀가 리셋 중에 끊겼을 수 있으니
        (sim time 되감기) 새 관절값으로 복귀를 다시 시작한다. 이미 홈이면 아무것도 안 내서 isaac 리셋과 겹치지 않는다.
        이 노드가 goal 로 홈을 떠난 적이 없으면(시작 직후 래치된 `RESET_DONE`) 움직이지 않는다.
        같은 RESET_DONE 은 한 번만 처리한다. 이전 goal 이 끝나기를(wall 2 s) 기다린 뒤 울타리를 연다.
        """
        with self._lock:
            if not self._fence.accepts_done(epoch):
                return
        self.stop_homing()
        self._wait_goal_idle()
        with self._lock:
            self._fence.done(epoch)
            self._joints.clear()
            self._holding.clear()
            self._commanded = tuple(self._home)
            left_home = self._left_home
        self.get_logger().info(f'RESET_DONE epoch={epoch}. 캐시를 버리고 at_home 을 다시 낸다.')
        if left_home and not self.goal_active():
            self.start_homing()

    # ---- 상태 ----------------------------------------------------------

    def joint_positions(self):
        """살아 있는 관절값 6개. 1.0 s 안 오면 None. open_loop 면 마지막 명령값."""
        with self._lock:
            value = self._joints.get()
            if value is None and self._open_loop:
                return self._commanded
            return value

    def gripper_holding(self):
        with self._lock:
            return self._holding.get()

    def epoch(self):
        with self._lock:
            return self._epoch

    def set_goal_active(self, active):
        with self._lock:
            self._goal_active = bool(active)

    def goal_active(self):
        with self._lock:
            return self._goal_active

    def fenced(self):
        """리셋 barrier 중인가(RESET_BEGIN 뒤, 같은 epoch 의 RESET_DONE 전)."""
        with self._lock:
            return self._fence.fenced

    def generation(self):
        with self._lock:
            return self._fence.generation

    def fence_moved(self, generation):
        """작업을 시작한 뒤 barrier 경계를 지났나. 지났으면 그 작업은 명령을 더 내지 않는다."""
        with self._lock:
            return self._fence.generation != generation

    def _wait_goal_idle(self, limit_s=2.0):
        """RESET_DONE 에서 울타리를 열기 전에 이전 goal 이 끝나기를 기다린다(wall 상한)."""
        deadline = time.monotonic() + limit_s
        while self.goal_active() and time.monotonic() < deadline:
            time.sleep(0.01)

    def moving(self):
        """관절 명령을 내도 되는 상태. 활성 goal 이거나 그 goal 의 홈 복귀 중."""
        with self._lock:
            return self._goal_active or self._homing

    def at_home(self):
        """홈 자세 이내 + 움직이는 중이 아님. 관절값이 unknown 이면 None."""
        joints = self.joint_positions()
        if joints is None:
            return None
        return seq.at_pose(joints, self._home, self._home_tolerance) and not self.moving()

    def _publish_at_home(self):
        value = self.at_home()
        if value is None:
            return
        self._at_home_pub.publish(Bool(data=value))

    # ---- 송신 ----------------------------------------------------------

    def send_joint_command(self, joints):
        """6개만 position 으로 낸다. 움직일 이유가 없거나 관절값이 stale 이거나 리셋 barrier 중이면 내지 않는다."""
        if self._closing.is_set() or self.fenced() or not self.moving():
            return False
        if self.joint_positions() is None:
            self.get_logger().warn('joint_states 가 1.0 s 없다. 관절 명령을 멈춘다.',
                                   throttle_duration_sec=1.0)
            return False
        clamped = seq.clamp(joints, self._limits)
        message = JointState()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = list(self._joint_names)
        message.position = list(clamped)
        self._joint_command_pub.publish(message)
        with self._lock:
            self._commanded = clamped
        return True

    def set_gripper(self, closed):
        """그리퍼 명령. true = 닫기. Isaac 쪽 구현은 simulation 레인이다. barrier·종료 중이면 안 낸다."""
        if self._closing.is_set() or self.fenced():
            return
        self._gripper_closed = bool(closed)
        self._gripper_pub.publish(Bool(data=self._gripper_closed))

    def dropped(self):
        """쥔 채로 holding 이 false 가 됐는가. unknown(None) 은 낙하로 보지 않는다."""
        return self._gripper_closed and self.gripper_holding() is False

    def publish_event(self, name, detail=''):
        """`/events`. stamp 는 sim time, epoch 는 필수다(계약 2.5절). 종료 중이면 내지 않는다."""
        if self._closing.is_set():
            return
        message = Event()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = name
        message.robot_id = self._robot_id
        message.epoch = self.epoch()
        message.detail = detail
        self._event_pub.publish(message)

    # ---- 동작 ----------------------------------------------------------

    def sim_now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def wait(self, sim_seconds, cancelled=None):
        """sim time 으로 기다린다. `/clock` 이 멈추면 wall 상한(계약 4절 2.0 s 의 두 배)에서 나온다."""
        start_sim = self.sim_now()
        start_wall = time.monotonic()
        wall_limit = sim_seconds + 4.0
        while rclpy.ok():
            if self._closing.is_set() or (cancelled is not None and cancelled()):
                return False
            if self.sim_now() - start_sim >= sim_seconds:
                return True
            if time.monotonic() - start_wall > wall_limit:
                self.get_logger().warn('/clock 이 멈춘 것 같다. wall 상한에서 빠져나온다.')
                return False
            time.sleep(0.005)
        return False

    def _limit_text(self, name, index, value, low, high):
        joint = self._joint_names[index] if index < len(self._joint_names) else f'#{index}'
        return f'{name} {joint}={value:.4f} 가 한계 [{low:.4f}, {high:.4f}] 밖이다'

    def move_to(self, target, cancelled=None):
        """관절 공간 직선 경로를 궤적 점마다 낸다. 닫힌 루프면 도착까지 기다린다. 목표가 한계 밖이면 보내지 않는다."""
        violation = seq.limit_violation(target, self._limits)
        if violation is not None:
            self.get_logger().error(f'관절 한계 밖 목표라 보내지 않는다. {self._limit_text("target", *violation)}')
            return False
        current = self.joint_positions()
        if current is None:
            return False
        step = max(1e-3, self._max_joint_speed / max(1.0, self._command_rate_hz))
        period = 1.0 / max(1.0, self._command_rate_hz)
        for point in seq.interpolate(current, target, step):
            if cancelled is not None and cancelled():
                return False
            if not self.send_joint_command(point):
                return False
            if not self.wait(period, cancelled):
                return False
        if self._open_loop:
            return True
        return self._wait_until_reached(target, cancelled)

    def _wait_until_reached(self, target, cancelled):
        deadline = self.sim_now() + self._waypoint_timeout
        while self.sim_now() < deadline:
            if cancelled is not None and cancelled():
                return False
            if seq.at_pose(self.joint_positions(), target, self._waypoint_tolerance):
                return True
            if not self.wait(0.05, cancelled):
                return False
        self.get_logger().warn(f'waypoint 도착 못 함 ({self._waypoint_timeout} s sim).')
        return False

    def start_homing(self):
        """결과를 돌려준 뒤에 홈으로 간다. 그동안 at_home 은 false 다."""
        self.stop_homing()
        with self._lock:
            if self._fence.fenced or self._closing.is_set():
                return               # 리셋 barrier·종료 중에는 홈으로 가지 않는다. RESET_DONE 뒤 on_reset 이 다시 본다
            self._homing = True
            self._homing_cancelled = False
            generation = self._fence.generation
        self._homing_thread = threading.Thread(target=self._home_worker, args=(generation,), daemon=True)
        self._homing_thread.start()

    def _home_worker(self, generation=None):
        generation = self.generation() if generation is None else generation

        def stopped():
            return self._homing_stopped() or self.fence_moved(generation)

        try:
            joints = self._wait_for_joints(stopped)
            if joints is None:
                return
            if (seq.at_pose(joints, self._home, self._home_tolerance)
                    or self.move_to(self._home, cancelled=stopped)):
                with self._lock:
                    self._left_home = False
        finally:
            with self._lock:
                self._homing = False

    def _wait_for_joints(self, cancelled):
        """리셋 직후엔 캐시가 비어 있다. joint_states 한 주기를 wall 1.0 s 까지 기다린다(계약 2.1절)."""
        deadline = time.monotonic() + STALE_JOINTS_S
        while rclpy.ok() and not cancelled() and not self._closing.is_set():
            joints = self.joint_positions()
            if joints is not None or time.monotonic() > deadline:
                return joints
            time.sleep(0.01)
        return None

    def _homing_stopped(self):
        with self._lock:
            return self._homing_cancelled or self._closing.is_set()

    def stop_homing(self, limit_s=2.0):
        with self._lock:
            self._homing_cancelled = True
            thread = self._homing_thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(limit_s)

    # ---- Refill 서버 ---------------------------------------------------

    def _accept_refill(self, goal):
        """goal 형식 검사. 슬롯 값과 item_id 만 본다."""
        if not goal.item_id:
            self.get_logger().warn('Refill goal 에 item_id 가 없다. 거부한다.')
            return GoalResponse.REJECT
        try:
            seq.slot_letter(goal.slot)
        except seq.RefillPlanError as error:
            self.get_logger().warn(f'Refill goal 거부: {error}')
            return GoalResponse.REJECT
        if self.goal_active():
            self.get_logger().warn('이미 활성 goal 이 있다. 거부한다.')
            return GoalResponse.REJECT
        if self.fenced():
            self.get_logger().warn('리셋 barrier 중이다. 거부한다.')
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def _accept_cancel(self, goal_handle):
        """리셋 barrier 1단계가 cancel 을 쓴다(계약 6절)."""
        return CancelResponse.ACCEPT

    def _execute_refill(self, goal_handle):
        """`Refill` 실행. 성공·실패는 홈에 돌아온 뒤 결과를 내고, 취소는 결과를 낸 뒤 홈으로 간다."""
        self.stop_homing()
        self.set_goal_active(True)
        with self._lock:
            self._left_home = True
            generation = self._fence.generation
        result = Refill.Result()
        try:
            status, detail, lot_id = self._run_refill(goal_handle, generation)
            if status != STATUS_CANCELLED:
                self._return_home(generation)
            result.success = status == STATUS_OK
            result.lot_id = lot_id
            item = goal_handle.request.item_id
            if status == STATUS_CANCELLED:
                self.get_logger().info(f'Refill {item}: 취소됨. {detail}')
                self._end_goal(goal_handle, 'canceled')
            elif status == STATUS_OK:
                self._end_goal(goal_handle, 'succeed')
            else:
                if not (self._closing.is_set() or not rclpy.ok()):
                    self.get_logger().warn(f'Refill {item}: 실패. {detail}')
                self._end_goal(goal_handle, 'abort')
            return result
        finally:
            self.set_goal_active(False)
            # 아직 홈이 아니면(취소, 결과 전 복귀 실패, 예외) 결과를 낸 뒤 홈으로 간다. 취소 뒤 리셋 전까지
            # 홈 밖에서 at_home=false 로 머물지 않으려고다. isaac 리셋(계약 6절 2)과는 별개다.
            # 리셋 barrier 를 지난 goal 은 여기서 복귀하지 않는다. RESET_DONE 뒤 on_reset 이 복귀한다.
            with self._lock:
                left_home = self._left_home
            if left_home and not self.fence_moved(generation):
                self.start_homing()

    def _return_home(self, generation):
        """결과를 내기 전에 홈으로 간다. 도착했으면 True. goal 이 활성인 채라 그동안 at_home 은 false 다.

        리셋 barrier 를 지났으면 가지 않는다(RESET_DONE 뒤 on_reset 이 간다). 도착하지 못해도 보충 결과는 바꾸지 않는다
        (장착은 이미 끝났다). 로그를 남기고 결과 뒤 finally 가 한 번 더 복귀를 시도한다.
        """
        def stopped():
            return self.fence_moved(generation) or self._closing.is_set() or not rclpy.ok()

        if stopped() or self.fenced():
            return False
        joints = self._wait_for_joints(stopped)
        if joints is not None and (seq.at_pose(joints, self._home, self._home_tolerance)
                                   or self.move_to(self._home, cancelled=stopped)):
            with self._lock:
                self._left_home = False
            return True
        if not stopped():
            self.get_logger().warn('결과 전 홈 복귀를 못 했다. 결과를 낸 뒤 다시 복귀한다.')
        return False

    def _publish_feedback(self, goal_handle, phase):
        feedback = Refill.Feedback()
        feedback.phase = phase
        goal_handle.publish_feedback(feedback)

    def _run_refill(self, goal_handle, generation=None):
        """한 번의 보충. 반환은 (status, detail, lot_id)."""
        goal = goal_handle.request
        deadline = self.sim_now() + self._refill_timeout
        generation = self.generation() if generation is None else generation
        if self.fence_moved(generation) or self.fenced():
            return STATUS_FAILED, '리셋 barrier', ''

        def cancelled():
            return (goal_handle.is_cancel_requested or self.fence_moved(generation) or self._closing.is_set()
                    or self.sim_now() > deadline)

        letter = seq.slot_letter(goal.slot)
        steps = seq.plan_refill(goal.slot, self._poses)
        violation = seq.plan_limit_violation(goal.slot, self._poses, self._home, self._limits)
        if violation is not None:
            # 한계 밖 waypoint 는 자르지 않고 보내기 전에 거부한다. 한 관절도 움직이지 않는다.
            detail = self._limit_text(*violation)
            self.get_logger().error(f'Refill {goal.item_id}: 관절 한계 밖이라 보내지 않는다. {detail}')
            return STATUS_FAILED, detail, ''
        # 시작에 그리퍼를 한 번 연다. 쥔 채 종료·재기동 뒤일 수 있다. 이미 열려 있으면 무해하다.
        self.set_gripper(False)
        for step in steps:
            self._publish_feedback(goal_handle, step.phase)
            if not self.move_to(step.joints, cancelled):
                return self._stopped(goal_handle, deadline, f'{step.phase}: 이동 실패')
            # 여는 단계(insert)도 이송이다. 열기 전에 봐야 떨어뜨린 채 REFILL_DONE 을 내지 않는다.
            if step.phase in seq.CARRYING_PHASES and self.dropped():
                return STATUS_FAILED, f'{step.phase}: 이송 중 holding false (낙하)', ''
            if step.gripper == seq.GRIP_CLOSE:
                self.set_gripper(True)
                if not self.wait(self._grasp_settle, cancelled):
                    return self._stopped(goal_handle, deadline, 'grasp: settle 중단')
                if not self._wait_for_hold(cancelled):
                    return self._stopped(goal_handle, deadline,
                                         f'grasp: holding 이 {self._hold_timeout} s 안에 true 가 되지 않았다')
            elif step.gripper == seq.GRIP_OPEN:
                self.set_gripper(False)
                if not self.wait(self._release_settle, cancelled):
                    return self._stopped(goal_handle, deadline, 'insert: settle 중단')

        # lot 은 지어내지 않는다. goal 에 lot 이 있으면 그대로 되돌리고 없으면 빈 값이다(계약 2.1절 끝).
        lot_id = str(getattr(goal, 'lot_id', '') or '')
        detail = f'{goal.item_id} slot {letter}' + (f' lot {lot_id}' if lot_id else '')
        self.publish_event(Event.REFILL_DONE, detail=detail)
        return STATUS_OK, '', lot_id

    def _wait_for_hold(self, cancelled):
        """닫은 뒤 holding 이 true 가 될 때까지. open_loop 면 묻지 않는다."""
        if self._open_loop:
            return True
        deadline = self.sim_now() + self._hold_timeout
        while self.sim_now() < deadline:
            if cancelled():
                return False
            if self.gripper_holding() is True:
                return True
            if not self.wait(0.05, cancelled):
                return False
        return False

    def _stopped(self, goal_handle, deadline, detail):
        """이동·대기가 중단된 이유를 status 로 나눈다."""
        if self._closing.is_set() or not rclpy.ok():
            # 종료는 리셋이 아니다(#111). 이벤트 없이 abort 한다. 캐니스터를 쥔 채일 수 있지만 그리퍼를 열지 않는다.
            self.get_logger().info(f'Refill {goal_handle.request.item_id}: 노드 종료(shutdown). abort 한다. '
                                   f'그리퍼는 그대로 둔다(closed={self._gripper_closed}).')
            return STATUS_FAILED, f'shutdown. {detail}', ''
        if goal_handle.is_cancel_requested:
            return STATUS_CANCELLED, detail, ''
        if self.fenced():
            return STATUS_FAILED, f'리셋 barrier. {detail}', ''
        if self.sim_now() > deadline:
            return STATUS_FAILED, f'timeout {self._refill_timeout} s sim. {detail}', ''
        return STATUS_FAILED, detail, ''

    def _end_goal(self, goal_handle, how):
        """goal 을 succeed·abort·canceled 로 닫는다. 종료 중 발행이 실패하면 debug 한 줄로 넘긴다.

        종료 중 = close 가 불렸거나 context 가 내려갔다. SIGINT 에서는 rclpy 신호 처리기가 context 를 먼저 내려
        액션 서버 publisher 가 무효다. 그때 나는 RCLError("feedback publisher is invalid")는 고장이 아니라
        ERROR·traceback 을 남기지 않는다. 종료가 아니면 그대로 올린다.
        상태 전이를 아예 건너뛰지는 않는다. 실행 콜백이 종결 상태 없이 끝나면 rclpy 가 콜백 밖에서 다시
        abort 해서 거기서 예외가 나기 때문이다(정비 변형 시험으로 확인, 9/17).
        """
        try:
            getattr(goal_handle, how)()
        except Exception as error:
            if not (self._closing.is_set() or not rclpy.ok()):
                raise
            self.get_logger().debug(f'종료 중이라 goal {how} 를 보내지 못했다: {error}')

    def close(self):
        """종료 경로. 보충·홈 복귀가 멈추고 관절·그리퍼 명령·이벤트를 더 내지 않는다. 여러 번 불러도 된다."""
        self._closing.set()
        # 이중 SIGINT 로 대기 중 KeyboardInterrupt 가 나도 플래그는 이미 켜져 루프가 곧 멈춘다. traceback 없이 넘긴다.
        with contextlib.suppress(KeyboardInterrupt):
            self.stop_homing()

    def destroy_node(self):
        self.close()
        return super().destroy_node()


def main(args=None):
    """콘솔 진입점. 액션 실행이 상태 수신을 막지 않게 멀티스레드로 돈다."""
    rclpy.init(args=args)
    node = M0609ArmNode()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
