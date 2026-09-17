"""Pouch spawn sampling and order ids. No Isaac imports.

Scenario 4 step 1: position and yaw on the belt are random within configured ranges, and the ranges are recorded.
The protocol seed is --seed: each spawn draws from random.Random(f"{seed}:{epoch}:{index}"), so the n-th pouch of an
epoch lands in the same place regardless of what happened before (string seeds are deterministic in Python 3).
"""

import math
import random
import re

ORDER_ID = re.compile(r"^ord-[0-9]{4}$")  # contract 7, same as rokey_p3_perception/qr_payload.py
POOL_LINE = re.compile(r"order_id:\s*['\"]?(ord-[0-9]{4})")


def is_order_id(text):
    return bool(ORDER_ID.match(text or ""))


def order_ids_from_pool_text(text):
    """Order ids from an order_pool.yaml body without a YAML dependency (Isaac's python may not ship PyYAML)."""
    return {match.group(1) for match in POOL_LINE.finditer(text)}


def spawn_rng(seed, epoch, index):
    return random.Random(f"{seed}:{epoch}:{index}")


def sample_spawn(rng, along_range, lateral_range, yaw_range):
    """(along, lateral, yaw) in the belt frame, uniform within the ranges (yaw in rad, relative to the belt)."""
    return (rng.uniform(*along_range), rng.uniform(*lateral_range), rng.uniform(*yaw_range))


def belt_to_world(start_xyz, belt_yaw, along, lateral, up):
    cos_yaw, sin_yaw = math.cos(belt_yaw), math.sin(belt_yaw)
    return (start_xyz[0] + cos_yaw * along - sin_yaw * lateral,
            start_xyz[1] + sin_yaw * along + cos_yaw * lateral,
            start_xyz[2] + up)


def pouch_prim_name(order_id, index):
    safe = re.sub(r"[^A-Za-z0-9_]", "_", order_id or "unknown")
    return f"Pouch_{safe}_{index:04d}"
