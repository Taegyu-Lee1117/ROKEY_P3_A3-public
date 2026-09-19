# Whether the arm, its tool and a held pouch are clear of a corridor. Contract v1 section 11.6.
# Judged from measured joint_states forward kinematics against a corridor box supplied by simulation.
# CLEAR is not trusted before FK has been checked against the real TCP in L3.
std_msgs/Header header       # stamp = sim time of the joint_states used
uint32 epoch                 # current orchestrator epoch (last RESET_DONE)
uint32 seq                   # judgement count within the epoch

uint8 clearance
uint8 CLEARANCE_UNKNOWN=0
uint8 CLEARANCE_CLEAR=1
uint8 CLEARANCE_INTRUDING=2

string region                # corridor name such as belt_corridor; for logs, not a decision key
