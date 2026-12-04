"""UUIDv7 (RFC 9562): terurut waktu sehingga ramah indeks B-tree. Python 3.11 belum menyediakannya."""

import os
import time
import uuid


def uuid7() -> uuid.UUID:
    ms = time.time_ns() // 1_000_000
    rand = int.from_bytes(os.urandom(10), "big")
    value = (ms & ((1 << 48) - 1)) << 80
    value |= 0x7 << 76                              # versi 7
    value |= ((rand >> 62) & 0xFFF) << 64          # rand_a (12 bit)
    value |= 0b10 << 62                             # varian RFC 4122
    value |= rand & ((1 << 62) - 1)                 # rand_b (62 bit)
    return uuid.UUID(int=value)
