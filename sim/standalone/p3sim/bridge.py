"""JSON messages between Isaac (internal rclpy) and the system-ROS adapter, on std_msgs/String.

Why: Isaac Sim 5.1 runs Python 3.11 with internal ROS libraries for common interfaces only; our
rokey_p3_interfaces (Dispense, Reset, BeltState, Event) build against system Jazzy (Python 3.12). The 5.1 ROS
install page offers a Python 3.11 custom-package build instead; we chose not to (install work on the masters).
On master02 (9/17) Isaac's internal rclpy published std_msgs and sensor_msgs fine. std_srvs was not checked, so
request/response are topic pairs, not services. An adapter node on system ROS maps these to the contract types
and names (/pharmacy/dispense, /sim/reset, /pharmacy/belt, /events). No Isaac imports here.
"""

import json
import math

SCHEMA_VERSION = 1

DISPENSE_REQUEST = "/isaac/pharmacy/dispense_request"
DISPENSE_RESPONSE = "/isaac/pharmacy/dispense_response"
RESET_REQUEST = "/isaac/sim/reset_request"
RESET_RESPONSE = "/isaac/sim/reset_response"
BELT = "/isaac/pharmacy/belt"
EVENTS = "/isaac/events"
PICK_NOTICE = "/isaac/pharmacy/pick_notice"  # adapter -> Isaac: the arm reported POUCH_PICKED (added 9/17, v stays 1)
PICK_SOURCES = ("POUCH_PICKED",)
# Isaac -> adapter: contract 11.6 BeltObservation, opt-in (--belt-observation). Field names and enum integers are
# those of BeltObservation.msg; header.stamp is "stamp" as on the other topics.
BELT_OBSERVATION = "/isaac/pharmacy/belt_observation"
# contract 11.6 GripperState (Isaac -> adapter) and GripperCommand (adapter -> Isaac), opt-in (--gripper-command-seq).
GRIPPER_STATE = "/isaac/amr_1/gripper/state"
GRIPPER_COMMAND_SEQ = "/isaac/amr_1/gripper/command_seq"
GRIPPER_ENUMS = {"state": 2, "mode": 2}
OBSERVATION_ENUMS = {"mode": 3, "occupancy": 2, "pouch_zone": 3, "pouch_motion": 2, "belt_motion": 2,
                     "belt_command_applied": 2}  # field -> largest value

# QoS per topic: (reliability, durability, depth). Belt mirrors contract H, events mirror the latched /events.
QOS = {
    DISPENSE_REQUEST: ("reliable", "volatile", 10),
    DISPENSE_RESPONSE: ("reliable", "volatile", 10),
    RESET_REQUEST: ("reliable", "volatile", 10),
    RESET_RESPONSE: ("reliable", "volatile", 10),
    BELT: ("reliable", "volatile", 1),
    EVENTS: ("reliable", "transient_local", 500),
    PICK_NOTICE: ("reliable", "volatile", 10),
    BELT_OBSERVATION: ("reliable", "volatile", 1),
    GRIPPER_STATE: ("reliable", "volatile", 1),
    GRIPPER_COMMAND_SEQ: ("reliable", "volatile", 10),
}

# Field name -> accepted Python types. "v" is the schema version on every message.
SCHEMAS = {
    DISPENSE_REQUEST: {"v": int, "request_id": str, "order_id": str},
    DISPENSE_RESPONSE: {"v": int, "request_id": str, "order_id": str, "accepted": bool, "message": str},
    RESET_REQUEST: {"v": int, "epoch": int},
    RESET_RESPONSE: {"v": int, "epoch": int, "ok": bool, "message": str},
    BELT: {"v": int, "stamp": dict, "occupied": bool, "at_end": bool, "order_id": str, "epoch": int},
    EVENTS: {"v": int, "stamp": dict, "name": str, "request_id": str, "order_id": str, "robot_id": str,
             "epoch": int, "detail": str},
    PICK_NOTICE: {"v": int, "stamp": dict, "epoch": int, "order_id": str, "source": str},
    BELT_OBSERVATION: {"v": int, "stamp": dict, "epoch": int, "seq": int, "request_id": str, "order_id": str,
                       "mode": int, "occupancy": int, "pouch_zone": int, "pouch_motion": int, "belt_motion": int,
                       "belt_command_applied": int},
    GRIPPER_STATE: {"v": int, "stamp": dict, "epoch": int, "seq": int, "last_applied_command_seq": int, "state": int,
                    "mode": int},
    GRIPPER_COMMAND_SEQ: {"v": int, "stamp": dict, "epoch": int, "command_seq": int, "close": bool},
}

UINT32_MAX = 2**32 - 1


def stamp(sim_time):
    """Sim time seconds -> builtin_interfaces/Time fields."""
    sec = int(math.floor(sim_time))
    nanosec = int(round((sim_time - sec) * 1e9))
    if nanosec >= 1_000_000_000:
        sec, nanosec = sec + 1, nanosec - 1_000_000_000
    return {"sec": sec, "nanosec": nanosec}


def validate(topic, message):
    """Return a list of problems for a decoded message on `topic`; empty means valid."""
    schema = SCHEMAS.get(topic)
    if schema is None:
        return [f"unknown topic {topic}"]
    if not isinstance(message, dict):
        return ["message is not a JSON object"]
    problems = []
    for field, kind in schema.items():
        if field not in message:
            problems.append(f"missing {field}")
            continue
        value = message[field]
        if kind is int and (isinstance(value, bool) or not isinstance(value, int)):
            problems.append(f"{field} must be an integer")
        elif kind is not int and not isinstance(value, kind):
            problems.append(f"{field} must be {kind.__name__}")
    extra = sorted(set(message) - set(schema))
    if extra:
        problems.append(f"unexpected fields {extra}")
    if not problems:
        if message["v"] != SCHEMA_VERSION:
            problems.append(f"schema version {message['v']} is not {SCHEMA_VERSION}")
        if "epoch" in message and not 0 <= message["epoch"] <= UINT32_MAX:
            problems.append("epoch out of uint32 range")
        if "stamp" in message:
            st = message["stamp"]
            if set(st) != {"sec", "nanosec"} or not all(isinstance(st[k], int) and not isinstance(st[k], bool)
                                                          for k in ("sec", "nanosec")):
                problems.append("stamp must be {sec: int, nanosec: int}")
            elif not 0 <= st["nanosec"] < 1_000_000_000:
                problems.append("stamp.nanosec out of range")
        if topic == BELT_OBSERVATION:
            if not 0 <= message["seq"] <= UINT32_MAX:
                problems.append("seq out of uint32 range")
            for field, largest in OBSERVATION_ENUMS.items():
                if not 0 <= message[field] <= largest:
                    problems.append(f"{field} must be 0..{largest}")
        for field in ("seq", "last_applied_command_seq", "command_seq"):
            if topic in (GRIPPER_STATE, GRIPPER_COMMAND_SEQ) and field in message \
                    and not 0 <= message[field] <= UINT32_MAX:
                problems.append(f"{field} out of uint32 range")
        if topic == GRIPPER_STATE:
            for field, largest in GRIPPER_ENUMS.items():
                if not 0 <= message[field] <= largest:
                    problems.append(f"{field} must be 0..{largest}")
        if topic == DISPENSE_REQUEST and not message["request_id"]:
            problems.append("request_id is empty")
        if topic == PICK_NOTICE:
            if message["source"] not in PICK_SOURCES:
                problems.append(f"source must be one of {list(PICK_SOURCES)}")
            if not message["order_id"]:
                problems.append("order_id is empty")
    return problems


def encode(topic, **fields):
    """Build, validate and serialize a message. Raises ValueError on a schema problem."""
    message = {"v": SCHEMA_VERSION, **fields}
    problems = validate(topic, message)
    if problems:
        raise ValueError(f"{topic}: {problems}")
    return json.dumps(message, sort_keys=True, separators=(",", ":"))


def decode(topic, text):
    """Parse and validate. Returns (message, problems)."""
    try:
        message = json.loads(text)
    except (TypeError, ValueError) as error:
        return None, [f"not JSON: {error}"]
    problems = validate(topic, message)
    return (message if not problems else None), problems


def pick_notice_applies(message, current_epoch, belt_order_id, belt_at_end):
    """Whether a valid pick_notice should park the pouch at the belt end. Returns (applies, reason)."""
    if message["epoch"] != current_epoch:
        return False, f"epoch {message['epoch']} is not current {current_epoch}"
    if not belt_at_end:
        return False, "no pouch stopped at the belt end"
    if message["order_id"] != belt_order_id:
        return False, f"order_id {message['order_id']} is not the pouch at the end ({belt_order_id or '-'})"
    return True, ""
