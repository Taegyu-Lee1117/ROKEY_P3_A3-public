#!/usr/bin/env python3
"""Send three real Refill goals; record feedback and joint telemetry externally.

Run in the system ROS shell after starting pharmacy_stage and m0609_arm.
The arm node owns random selection, planning and all motion. This is a client only.
"""
import argparse
import json
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--observe-only-seconds', type=float, default=0., help='Record only; send no goals')
    parser.add_argument('--arm-log', type=Path, required=False,
                        help='Current launch log: wait for the existing node to finish its plan cache')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    import rclpy
    from rclpy.action import ActionClient
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from rosidl_runtime_py.convert import message_to_ordereddict
    from rokey_p3_interfaces.action import Refill
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import JointState
    from std_msgs.msg import Bool, String

    rclpy.init()
    node = rclpy.create_node('hospital_practice_recorder')
    stream = (args.output/'events.jsonl').open('x')
    inventory = {}
    clock_samples = []
    home_samples = []

    def record(topic, message):
        payload = message_to_ordereddict(message)
        stream.write(json.dumps({'wall': time.time(), 'topic': topic, 'message': payload})+'\n')
        stream.flush()
        if topic == '/m0609/shelf/inventory':
            inventory.clear()
            inventory.update(json.loads(message.data))
        if topic == '/clock':
            clock_samples.append(message.clock.sec+message.clock.nanosec/1e9)
        if topic == '/m0609/arm/at_home':
            home_samples.append((time.monotonic(), message.data))

    qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.TRANSIENT_LOCAL)
    subscriptions = [node.create_subscription(String, '/m0609/shelf/inventory',
                     lambda msg: record('/m0609/shelf/inventory', msg), qos)]
    subscriptions.append(node.create_subscription(Clock, '/clock', lambda msg: record('/clock', msg), 100))
    for topic, msg_type in [('/m0609/rail/joint_states', JointState),
                            ('/m0609/rail/joint_command', JointState),
                            ('/m0609/joint_states', JointState),
                            ('/m0609/arm/at_home', Bool),
                            ('/m0609/gripper/holding', Bool)]:
        sensor_qos = QoSProfile(depth=100, reliability=ReliabilityPolicy.BEST_EFFORT)
        subscriptions.append(node.create_subscription(msg_type, topic, lambda msg, t=topic: record(t, msg), sensor_qos))
    client = ActionClient(node, Refill, '/m0609/refill')

    def wait(future, seconds):
        deadline = time.monotonic()+seconds
        while not future.done() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
        if not future.done():
            raise TimeoutError(f'ROS operation timed out after {seconds} wall seconds')
        return future.result()

    results = []
    try:
        if args.observe_only_seconds:
            deadline = time.monotonic()+args.observe_only_seconds
            while time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=.1)
            return
        if not client.wait_for_server(timeout_sec=20.):
            raise TimeoutError('Refill action server unavailable')
        if args.arm_log:
            deadline = time.monotonic()+1200.
            while 'v2 계획 캐시:' not in args.arm_log.read_text():
                if time.monotonic() >= deadline:
                    raise TimeoutError('Arm plan cache did not finish within 1200 wall seconds')
                rclpy.spin_once(node, timeout_sec=.1)
            print('PLAN_CACHE_READY', flush=True)
        deadline = time.monotonic()+3.
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
        if node.count_publishers('/clock') != 1 or len(clock_samples) < 2:
            raise RuntimeError('Practice requires exactly one live /clock publisher')
        if any(b < a for a, b in zip(clock_samples, clock_samples[1:], strict=False)):
            raise RuntimeError('Simulation clock moved backwards before the trial')
        for attempt in range(1, 4):
            goal = Refill.Goal(item_id='drug-amox', slot=0)
            print(f'TRIAL_BEGIN {attempt}', flush=True)
            handle = wait(client.send_goal_async(goal, feedback_callback=lambda msg: record('feedback', msg)), 15.)
            if not handle.accepted:
                raise RuntimeError('Refill goal rejected')
            try:
                response = wait(handle.get_result_async(), 240.)
            except TimeoutError:
                wait(handle.cancel_goal_async(), 10.)
                raise
            result_time = time.monotonic()
            while time.monotonic()-result_time < 5.:
                rclpy.spin_once(node, timeout_sec=.1)
                if home_samples and home_samples[-1][0] >= result_time and home_samples[-1][1]:
                    break
            home = bool(home_samples and home_samples[-1][0] >= result_time and home_samples[-1][1])
            row = {'attempt': attempt, 'status': response.status,
                   'result': message_to_ordereddict(response.result),
                   'last_release': inventory.get('last_release'), 'home_observed': home}
            results.append(row)
            print(json.dumps(row), flush=True)
            (args.output/'results.json').write_text(json.dumps(results, indent=2)+'\n')
            # Do not hide a failed motion by issuing another goal before inspection.
            if not response.result.success or not home:
                break
    finally:
        stream.close()
        client.destroy()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
