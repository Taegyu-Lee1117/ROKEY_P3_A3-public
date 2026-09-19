# Whether the base is inside the docking tolerance of a zone. Contract v1 section 11.6.
# The meaning of <robot>/base/stopped does not change. With a zero or unset tolerance the state stays UNKNOWN.
std_msgs/Header header       # stamp = sim time of the pose used
uint32 epoch                 # epoch of the last RESET_DONE seen (1 before any reset), not RESET_BEGIN
uint32 seq                   # judgement count within the epoch

uint8 docking
uint8 DOCKING_UNKNOWN=0
uint8 DOCKING_DOCKED=1       # within tol_xy and tol_yaw of zone_id
uint8 DOCKING_NOT_DOCKED=2

string zone_id               # zone whose tolerance was checked; empty when no docking target is active
