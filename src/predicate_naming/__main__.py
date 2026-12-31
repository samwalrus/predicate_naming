"""Allow running the CLI directly via `python -m predicate_naming`."""

from predicate_naming.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
