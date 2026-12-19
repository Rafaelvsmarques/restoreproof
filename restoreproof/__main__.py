"""Command-line interface. JSON results go to stdout; errors to stderr."""

import argparse
import json
import sys

from .core import BackupError, create_backup, restore_backup, verify_backup


def main() -> int:
    parser = argparse.ArgumentParser(description="Create, verify and restore isolated file backups.")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("backup", "verify", "restore"):
        p = sub.add_parser(command)
        p.add_argument("source", help="Source directory (backup dir for verify/restore)")
        if command != "verify":
            p.add_argument("destination", help="New directory, outside the source")
    args = parser.parse_args()
    try:
        if args.command == "backup":
            report = create_backup(args.source, args.destination)
        elif args.command == "restore":
            report = restore_backup(args.source, args.destination)
        else:
            report = verify_backup(args.source)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 1
    except (BackupError, OSError) as error:
        print(f"RestoreProof: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
