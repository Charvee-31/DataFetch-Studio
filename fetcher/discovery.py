"""Auto-detect the records and columns in any JSON API response."""
import time

import pandas as pd
import requests


def fetch_sample(url: str, headers: dict | None = None, params: dict | None = None):
    """Fetch one response. Errors never include the URL, which may hold an API key."""
    for attempt in range(3):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=15)
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Request failed: {type(e).__name__}") from None
        if response.status_code != 429 and response.status_code < 500:
            break
        if attempt < 2:
            time.sleep(3 * (attempt + 1))
    if not response.ok:
        raise RuntimeError(f"API returned HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise RuntimeError("Response is not JSON") from None


def find_record_lists(data, path: tuple = ()) -> dict:
    """Return {path: records} for every list of dicts reachable through dicts."""
    found = {}
    if isinstance(data, list):
        records = [item for item in data if isinstance(item, dict)]
        if records:
            found[path] = records
    elif isinstance(data, dict):
        for key, value in data.items():
            found.update(find_record_lists(value, path + (key,)))
    return found


def to_table(data, path: tuple | None = None) -> tuple[pd.DataFrame, tuple]:
    """Flatten the records at `path` (default: the longest list) into a DataFrame."""
    lists = find_record_lists(data)
    if path is None:
        path = max(lists, key=lambda p: len(lists[p]), default=())
    if path in lists:
        records = lists[path]
    elif not lists and isinstance(data, dict) and data:
        records = [data]  # a single object, e.g. a weather lookup
    else:
        raise ValueError("No records found in the response")
    return pd.json_normalize(records), path


def describe_columns(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: name, type, how filled it is, and an example."""
    rows = []
    for col in df.columns:
        values = df[col].dropna()
        rows.append({
            "column": col,
            "type": type(values.iloc[0]).__name__ if len(values) else "empty",
            "filled_%": round(100 * len(values) / len(df)),
            "example": str(values.iloc[0])[:50] if len(values) else "",
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import sys
    table, found_at = to_table(fetch_sample(sys.argv[1]))
    print(f"Records found at: {'.'.join(found_at) or '(top level)'}\n")
    print(describe_columns(table).to_string(index=False))
