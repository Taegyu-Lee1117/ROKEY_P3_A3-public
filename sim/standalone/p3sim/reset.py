"""/sim/reset on the Isaac side: step order and fault injection. No Isaac imports.

Contract v1 6 step 2 (isaac part): remove pouch prims, stop the belt, open grippers, M0609 home, restore canisters
refilled before the reset, then ok. The timeline is NOT stopped: /clock stays monotonic (contract 4). The received
epoch is carried on later events.
"""

STEPS = ("stop_belt", "remove_pouches", "open_grippers", "m0609_home", "restore_canisters", "clear_timers",
         "set_epoch")


class ResetInjection:
    """Fault injection like the bringup L2 tests: --reset-fail answers ok=false, --reset-delay-s answers late."""

    def __init__(self, fail=False, delay_s=0.0, message="injected_failure"):
        self.fail = fail
        self.delay_s = max(0.0, delay_s)
        self.message = message

    def outcome(self):
        """(ok, message) for a completed reset."""
        return (False, self.message) if self.fail else (True, "")


def epoch_note(current, requested):
    """Log note when the requested epoch does not move forward (the orchestrator owns epochs; we still accept)."""
    if requested <= current:
        return f"epoch {requested} is not greater than current {current}"
    return None
