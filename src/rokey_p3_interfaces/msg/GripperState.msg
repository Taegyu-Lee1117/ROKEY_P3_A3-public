# Suction gripper observation. Contract v1 section 11.6, published next to <robot>/gripper/holding (Bool).
# A grasp counts only when state is HELD and last_applied_command_seq has reached the close command.
std_msgs/Header header       # stamp = sim time the observation was made
uint32 epoch                 # current orchestrator epoch (last RESET_DONE)
uint32 seq                   # physics-step count within the epoch
uint32 last_applied_command_seq  # last GripperCommand.command_seq applied; 0 = none yet in this epoch

uint8 state
uint8 STATE_UNKNOWN=0
uint8 STATE_RELEASED=1
uint8 STATE_HELD=2

uint8 mode
uint8 MODE_UNKNOWN=0
uint8 MODE_VIRTUAL=1         # attach by distance and teleport; not a physical grasp
uint8 MODE_PHYSICAL=2        # contact or surface-gripper physics
