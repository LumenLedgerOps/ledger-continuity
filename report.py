"""Compatibility entry point for source checkouts."""

from stellar_ledger_continuity import (
    URL,
    analyze,
    fetch,
    fetch_pages,
    main,
    natural,
    records,
)

__all__ = ["URL", "analyze", "fetch", "fetch_pages", "main", "natural", "records"]
if __name__ == "__main__":
    raise SystemExit(main())
