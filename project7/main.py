"""
Read the links from an RSS xml file, download the pages in parallel,
and write their text to content/output.txt.

Usage:
    python main.py                  # reads content/rss.xml
    python main.py other.xml        # another file in the content folder
"""

import logging.config
import sys
import time
from pathlib import Path

from PageService import PageResult, PageService
from RssService import RssError, RssService

logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        # threadName shows which thread wrote each message
        "standard": {"format": "%(asctime)s %(levelname)s [%(threadName)s] %(name)s - %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"},
    },
    "root": {"level": "INFO", "handlers": ["console"]},
})
logger = logging.getLogger(__name__)

CONTENT_DIR = Path(__file__).resolve().parent / "content"
DEFAULT_RSS = "rss.xml"
OUTPUT_FILE = CONTENT_DIR / "output.txt"


def format_result(result: PageResult) -> str:
    body = f"ERROR: {result.error}" if result.error else result.text
    line = "=" * 80
    return f"{line}\n{result.item.title}\n{result.item.link}\n{line}\n{body}\n"


def main() -> int:
    rss_path = CONTENT_DIR / (sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RSS)

    # 1. Load the RSS file
    try:
        items = RssService().read_items(rss_path)
    except RssError as exc:
        logger.error("%s", exc)
        return 1

    # 2. Read all the links in parallel
    start = time.perf_counter()
    results = PageService().read_all(items)
    logger.info("read %s links in %.1f seconds", len(results), time.perf_counter() - start)

    # 3. Write the output. Only the main thread writes, so pages never get mixed together.
    try:
        OUTPUT_FILE.write_text("\n".join(format_result(r) for r in results), encoding="utf-8")
    except OSError as exc:
        logger.error("could not write %s: %s", OUTPUT_FILE, exc)
        return 2

    failed = sum(1 for r in results if r.error)
    logger.info("done, %s pages read and %s failed, output in %s", len(results) - failed, failed, OUTPUT_FILE)
    return 3 if failed == len(results) else 0


if __name__ == "__main__":
    sys.exit(main())
