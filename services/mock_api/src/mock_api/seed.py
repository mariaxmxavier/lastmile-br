"""Seed or reset every service store.

Run from the repository root with the venv Python and the package on the path::

    PYTHONPATH=services/mock_api/src services/.venv/Scripts/python -m mock_api.seed --reset
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SERVICES_DIR = Path(__file__).resolve().parents[3]
for _src in sorted(_SERVICES_DIR.glob("*/src")):
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from assistant import bootstrap as assistant_bootstrap  # noqa: E402
from delivery import bootstrap as delivery_bootstrap  # noqa: E402
from gamification import bootstrap as gamification_bootstrap  # noqa: E402
from lastmile_shared import stores as shared_stores  # noqa: E402
from users import bootstrap as users_bootstrap  # noqa: E402


def seed_all(data_dir: Path, reset: bool = False) -> dict[str, dict[str, int]]:
    """Seed the store of every service.

    Args:
        data_dir: Folder that holds the store files.
        reset: Delete the store files first and seed them again.

    Returns:
        Row counts keyed by service, then by table or collection.

    Raises:
        OSError: A store file cannot be written.
    """
    return {
        "users": users_bootstrap.seed(data_dir, reset=reset),
        "delivery": delivery_bootstrap.seed(data_dir, reset=reset),
        "assistant": assistant_bootstrap.seed(data_dir, reset=reset),
        "gamification": gamification_bootstrap.seed(data_dir, reset=reset),
    }


def main(argv: list[str] | None = None) -> int:
    """Command line entry point: seed the stores and print the counts.

    Args:
        argv: Arguments without the program name; ``None`` reads ``sys.argv``.

    Returns:
        Process exit code, 0 on success.
    """
    parser = argparse.ArgumentParser(description="Seed the simulated backend stores.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="delete the store files and seed them again",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="folder for the store files (default: LASTMILE_DATA_DIR or data/mock)",
    )
    args = parser.parse_args(argv)
    root = args.data_dir if args.data_dir is not None else shared_stores.data_dir()
    counts = seed_all(root, reset=args.reset)
    print(f"Stores in {root}")
    for service, tables in counts.items():
        for table, rows in tables.items():
            print(f"  {service}.{table}: {rows}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
