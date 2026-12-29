"""Message format shared by device and servers."""
import struct

REQ = struct.Struct("<BxxxII")        # type, request id, payload bytes
REP = struct.Struct("<BxhIfII")       # type, predicted class, request id, max softmax, server queue time (us), server service time (us)
DATA, HEARTBEAT, PRIME = 0, 1, 2      # PRIME: payload-sized message sent before the run to open and warm each connection
PORT = {1: 7001, 2: 7002}             # tier 1 = edge, tier 2 = cloud
