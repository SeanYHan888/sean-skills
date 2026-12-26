"""Read an approved JSON packet once per observation, expanding its immutable checklist."""
import argparse
import hashlib
import json
from pathlib import Path


def expand(packet, approved, field):
    raw = Path(packet).read_bytes()
    if hashlib.sha256(raw).hexdigest() != approved:
        raise ValueError("packet changed")
    checks = json.loads(raw)
    for key in field.split("."):
        if not isinstance(checks, dict) or key not in checks:
            raise ValueError("missing check field")
        checks = checks[key]
    if not isinstance(checks, list) or not checks or not all(isinstance(c, str) and c.strip() for c in checks):
        raise ValueError("expected a nonempty list of checks, use inline checks for other formats")
    return {str(i): c for i, c in enumerate(checks, 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("approved")
    parser.add_argument("--field", default="packet_body.exit_checks_per_run")
    args = parser.parse_args()
    try:
        print(json.dumps(expand(args.packet, args.approved, args.field), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f"unverified checks: {error}\n")
