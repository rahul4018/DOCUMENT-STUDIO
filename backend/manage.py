#!/usr/bin/env python
import os
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    repo = root.parent
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(repo))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
