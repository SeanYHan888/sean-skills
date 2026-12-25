"""Check one offline-v1 receipt against independent plan inputs. Read only."""
import argparse
import json
import re
import time
from pathlib import Path


def verify(data, packet, run, now):
    if not isinstance(data, dict) or data.get("pipeline") != "offline-v1" or data.get("status") != "PASS":
        raise ValueError("no offline-v1 PASS")
    if data.get("packet_sha256") != packet or data.get("run") != run or not run:
        raise ValueError("wrong approval or attempt")
    for key in ("packet_sha256", "content", "fingerprint"):
        if not isinstance(data.get(key), str) or not re.fullmatch("[0-9a-f]{64}", data[key]):
            raise ValueError("invalid " + key)
    stamp = data.get("checked_at")
    if type(stamp) is not int or not 0 <= now - stamp <= 300:
        raise ValueError("stale or future-dated preflight")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--packet", required=True)
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    try:
        verify(json.loads(args.receipt.read_text()), args.packet, args.run, int(time.time()))
    except (ValueError, OSError) as error:
        parser.exit(2, f"BLOCKED: {error}\n")
    print("READY (technical checks only)")
