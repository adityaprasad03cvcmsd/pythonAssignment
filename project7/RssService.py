"""Reads the items (title and link) from an RSS xml file."""

import logging
import xml.etree.ElementTree as ET
from pathlib import Path

from attrs import frozen

logger = logging.getLogger(__name__)


class RssError(Exception):
    """The RSS file is missing, empty or not valid RSS."""


@frozen
class RssItem:
    title: str
    link: str


class RssService:

    def read_items(self, path: Path) -> list[RssItem]:
        logger.info("reading rss file %s", path)

        # Error case 1: no RSS file
        if not path.is_file():
            raise RssError(f"RSS file not found: {path}")

        try:
            data = path.read_bytes()
        except OSError as exc:
            raise RssError(f"RSS file could not be read: {exc}") from exc

        # Error case 2: the file is empty
        if not data.strip():
            raise RssError(f"RSS file is empty: {path}")

        try:
            root = ET.fromstring(data)
        except ET.ParseError as exc:
            raise RssError(f"RSS file is not valid XML: {exc}") from exc
        if root.tag != "rss":
            raise RssError(f"not an RSS file: expected <rss>, found <{root.tag}>")

        items = []
        seen = set()
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip() or "(no title)"
            link = (item.findtext("link") or "").strip()
            if not link.lower().startswith(("http://", "https://")):
                logger.warning("skipping '%s': missing or invalid link '%s'", title, link)
            elif link in seen:
                logger.warning("skipping '%s': link is already in the list", title)
            else:
                seen.add(link)
                items.append(RssItem(title=title, link=link))

        # Also "empty": valid XML, but nothing in it to read
        if not items:
            raise RssError(f"RSS file has no items with a usable link: {path}")

        logger.info("found %s links", len(items))
        return items
