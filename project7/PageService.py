"""Downloads web pages and extracts their text, several at the same time."""

import logging
from concurrent.futures import ThreadPoolExecutor

import requests
from attrs import frozen
from bs4 import BeautifulSoup

from RssService import RssItem

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 15


@frozen
class PageResult:
    item: RssItem
    text: str = ""
    error: str = ""     # empty when the page was read successfully


class PageService:
    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers

    def read_all(self, items: list[RssItem]) -> list[PageResult]:
        """Read all pages in parallel. Results are in the same order as the items."""
        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="reader") as pool:
            # map() runs read_page for each item on a pool of threads
            return list(pool.map(self.read_page, items))

    def read_page(self, item: RssItem) -> PageResult:
        """Runs in a worker thread. One failed page must not stop the others."""
        logger.info("reading %s", item.link)
        try:
            response = requests.get(item.link, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()      # turns 404, 500, ... into an error
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type.lower():
                raise ValueError(f"not a web page (content type '{content_type}')")
            # Use the encoding the server states; otherwise BeautifulSoup works it out from the page
            encoding = response.encoding if "charset" in content_type.lower() else None
            text = self.extract_text(response.content, encoding)
            if not text:
                raise ValueError("page has no text")
        except (requests.RequestException, ValueError) as exc:
            logger.error("failed to read %s: %s", item.link, exc)
            return PageResult(item=item, error=str(exc))

        logger.info("finished %s (%s characters)", item.link, len(text))
        return PageResult(item=item, text=text)

    @staticmethod
    def extract_text(html: bytes, encoding: str | None = None) -> str:
        soup = BeautifulSoup(html, "html.parser", from_encoding=encoding)
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer"]):
            tag.decompose()                  # remove parts that are not page content

        main = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup
        lines = (" ".join(line.split()) for line in main.get_text().splitlines())
        return "\n".join(line for line in lines if line)
