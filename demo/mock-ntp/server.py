#!/usr/bin/env python3
"""
Minimal NTPv4 (RFC 5905) server for lab demos on non-privileged UDP ports.

This is not a full NTP implementation: it returns plausible reply packets so clients
such as ntplib can measure offset/delay. Stratum and delay are driven by environment
variables for healthy vs degraded scenarios.
"""

from __future__ import annotations

import os
import socket
import struct
import time

# Seconds between UNIX (1970) and NTP (1900) epochs
NTP_DELTA = 2208988800


def _read_u32(data: bytes, off: int) -> int:
    return struct.unpack_from("!I", data, off)[0]


def _ntp_ts(t: float) -> tuple[int, int]:
    """Convert UNIX time to NTP fraction (integer part, fraction part)."""
    int_part = int(t + NTP_DELTA)
    frac = int((t - int(t)) * 2**32) & 0xFFFFFFFF
    return int_part, frac


def _pack_ts(off: int, t: float) -> bytes:
    hi, lo = _ntp_ts(t)
    return struct.pack("!II", hi, lo)


def build_reply(
    recv_time: float,
    client_tx: bytes,
    *,
    stratum: int,
    root_delay: float,
    root_dispersion: float,
    offset_fudge_s: float,
) -> bytes:
    """Build a 48-byte mode-4 (server) response."""
    # Copy transmit timestamp from client request (bytes 40-47) as origin when present
    li_vn_mode = (0 << 6) | (4 << 3) | 4  # server
    poll = 4
    precision = -9
    ref_id = b"LOCL"

    recv_ntp = recv_time + offset_fudge_s + NTP_DELTA
    recv_int = int(recv_ntp)
    recv_frac = int((recv_ntp - int(recv_ntp)) * 2**32) & 0xFFFFFFFF

    root_delay_f = root_delay
    root_disp_f = root_dispersion

    # Pack header
    pkt = bytearray(48)
    pkt[0] = li_vn_mode
    pkt[1] = stratum & 0xFF
    pkt[2] = poll & 0xFF
    pkt[3] = precision & 0xFF

    struct.pack_into("!I", pkt, 4, int(root_delay_f * 2**16))
    struct.pack_into("!I", pkt, 8, int(root_disp_f * 2**16))
    struct.pack_into("!I", pkt, 12, _read_u32(ref_id.ljust(4, b"\0"), 0))

    # Reference timestamp (now)
    ref_ts = _pack_ts(0, recv_time + offset_fudge_s)
    pkt[16:24] = ref_ts

    # Origin = client's transmit from request
    if len(client_tx) >= 48:
        pkt[24:32] = client_tx[40:48]
    else:
        pkt[24:32] = _pack_ts(0, recv_time)

    # Receive
    pkt[32:40] = struct.pack("!II", recv_int, recv_frac)

    # Transmit
    tx_time = time.time() + offset_fudge_s
    pkt[40:48] = _pack_ts(0, tx_time)

    return bytes(pkt)


def main() -> None:
    port = int(os.environ.get("LISTEN_PORT", "10123"))
    stratum = int(os.environ.get("NTP_STRATUM", "2"))
    root_delay = float(os.environ.get("ROOT_DELAY_S", "0.002"))
    root_dispersion = float(os.environ.get("ROOT_DISPERSION_S", "0.0001"))
    offset_fudge_s = float(os.environ.get("OFFSET_FUDGE_S", "0.0"))
    drop_rate = float(os.environ.get("PACKET_DROP_RATE", "0.0"))

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))
    print(f"mock NTP listening on UDP/{port} stratum={stratum} (lab demo only)", flush=True)

    rng = __import__("random").Random()

    while True:
        data, addr = sock.recvfrom(2048)
        recv_time = time.time()
        if len(data) < 48:
            continue
        if rng.random() < drop_rate:
            continue
        reply = build_reply(
            recv_time,
            data,
            stratum=stratum,
            root_delay=root_delay,
            root_dispersion=root_dispersion,
            offset_fudge_s=offset_fudge_s,
        )
        sock.sendto(reply, addr)


if __name__ == "__main__":
    main()
