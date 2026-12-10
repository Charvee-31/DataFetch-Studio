import pandas as pd
import streamlit as st

from fetcher.discovery import describe_columns, fetch_sample, find_record_lists, to_table
from fetcher.universal import fetch_all, split_url

st.set_page_config(page_title="DataFetch Studio", layout="wide")
st.title("DataFetch Studio")
st.write("Paste a JSON API endpoint, choose your columns, download a dataset.")

url = st.text_input("API endpoint URL", placeholder="https://jsonplaceholder.typicode.com/users")
auth = st.selectbox("Authentication", ["None", "Key in URL parameter", "Bearer token", "Key in header"])
name, key = "", ""
if auth != "None":
    if auth != "Bearer token":
        name = st.text_input("Parameter or header name", placeholder="apiKey")
    key = st.text_input("API key or token", type="password")

if st.button("Load columns", type="primary"):
    st.session_state.clear()
    headers, auth_params = {"Accept": "application/json"}, {}
    if auth == "Bearer token":
        headers["Authorization"] = f"Bearer {key}"
    elif auth == "Key in header" and name:
        headers[name] = key
    elif auth == "Key in URL parameter" and name:
        auth_params[name] = key
    try:
        base, query = split_url(url)
        data = fetch_sample(base, headers, {**query, **auth_params})
        to_table(data)  # fails early if there is nothing to tabulate
        st.session_state.request = (url, headers, auth_params, data)
    except (RuntimeError, ValueError) as e:
        st.error(f"{e}. Check the URL and authentication.")

if "request" in st.session_state:
    saved_url, headers, auth_params, data = st.session_state.request
    lists = find_record_lists(data)
    paths = sorted(lists, key=lambda p: len(lists[p]), reverse=True) or [()]
    path = st.selectbox("Records to use", paths, format_func=lambda p: ".".join(p) or "(top level)")
    sample, _ = to_table(data, path)

    st.dataframe(describe_columns(sample), hide_index=True)
    columns = st.multiselect("Columns", list(sample.columns), default=list(sample.columns),
                             key=f"cols_{path}")

    styles = {"Single response": "none", "Page number": "page",
              "Offset / skip": "offset", "Next-page link": "next"}
    style = styles[st.selectbox("Pagination", list(styles))]
    field, max_pages, start = "", 1, 1
    if style != "none":
        default = {"page": "page", "offset": "offset", "next": "next"}[style]
        label = "Response field holding the link" if style == "next" else "URL parameter name"
        field = st.text_input(label, default, key=f"field_{style}")
        max_pages = st.number_input("Maximum pages", 1, 500, 5)
        if style == "page":
            start = st.number_input("First page number", 0, 1000, 1)

    if st.button("Fetch dataset", disabled=not columns):
        try:
            with st.spinner("Fetching"):
                df, note = fetch_all(saved_url, path, headers, auth_params, style,
                                     field, int(max_pages), int(start))
            df = df.reindex(columns=columns)
            df = df[~df.astype(str).duplicated()]
            st.session_state.result = (df, note)
        except RuntimeError as e:
            st.error(str(e))

if "result" in st.session_state:
    df, note = st.session_state.result
    st.success(f"{len(df)} rows. {note}")
    st.dataframe(df.head(100), hide_index=True)
    st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8-sig"),
                       "dataset.csv", "text/csv")
    st.download_button("Download JSON", df.to_json(orient="records", indent=2),
                       "dataset.json", "application/json")
