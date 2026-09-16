# One QR read by the hand camera: patient tag, station tag, or pouch QR.
std_msgs/Header header       # frame_id = camera frame
uint8 kind
uint8 KIND_PATIENT=0
uint8 KIND_STATION=1
uint8 KIND_POUCH=2
string tag_id                # patient id, station id, or order id
uint8 status
uint8 STATUS_OK=0
uint8 STATUS_UNREADABLE=1
