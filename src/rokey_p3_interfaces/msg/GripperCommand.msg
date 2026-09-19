# Suction gripper command with a sequence number. Contract v1 section 11.6.
# The arm publishes the same close value on <robot>/gripper/command (Bool) and here. A simulator that
# receives this topic applies it and ignores the Bool.
std_msgs/Header header       # stamp = sim time of the command
uint32 epoch                 # current orchestrator epoch (last RESET_DONE)
uint32 command_seq           # +1 per command, starting at 1 in each epoch
bool close                   # true = suction on, same meaning as the Bool command
