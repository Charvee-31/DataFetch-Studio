"""Fetch every page from any JSON API."""
import time
from urllib.parse import parse_qsl, urljoin, urlsplit, urlunsplit

import pandas as pd

from fetcher.discovery import fetch_sample, find_record_lists


def split_url(url: str) -> tuple[str, dict]:
    """Move the URL's query string into a dict so paging can override it."""
    parts = urlsplit(url.strip())
    query = {}
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        query.setdefault(key, []).append(value)
    return urlunsplit(parts._replace(query="")), query


def _lookup(data, dotted: str):
    for key in dotted.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    return data


def fetch_all(url, path, headers=None, auth_params=None, style="none",
              page_field="page", max_pages=5, start=1) -> tuple[pd.DataFrame, str]:
    """style: none | page | offset | next. Returns (table, why it stopped)."""
    base, query = split_url(url)
    params = {**query, **(auth_params or {})}
    records, previous, next_url = [], None, base
    note = f"Reached the limit of {max_pages} pages."

    for n in range(1 if style == "none" else max_pages):
        if style == "page":
            params[page_field] = start + n
        elif style == "offset":
            params[page_field] = len(records)
        try:
            data = fetch_sample(next_url, headers, params)
        except RuntimeError as e:
            if not records:
                raise
            note = f"Stopped early, partial data: {e}"
            break

        lists = find_record_lists(data)
        page = lists.get(path)
        if not page and n == 0 and not lists and isinstance(data, dict):
            page = [data]
        if not page:
            note = "No more records."
            break
        if page == previous:
            note = "The API repeated a page, so check the pagination setting."
            break
        records += page
        previous = page

        if style == "none":
            note = "Fetched a single response."
        elif style == "next":
            link = _lookup(data, page_field)
            if not isinstance(link, str) or not link:
                note = "No next link, so this was the last page."
                break
            link = urljoin(next_url, link)
            if urlsplit(link).netloc != urlsplit(base).netloc:
                note = "Next link points to another site, so it was not followed."
                break
            next_url, params = link, dict(auth_params or {})
        time.sleep(0.2)

    return pd.json_normalize(records), note
