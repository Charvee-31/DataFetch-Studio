import pandas as pd
from fetcher.auth import build_auth, get_api_key
from fetcher.parser import process_page
from fetcher.requester import fetch_page,rate_limit

def run_pipeline(config :dict, extra_params: dict={})->pd.DataFrame:
    """
    Runs the full fetch pipeline for a given config.
    Fetches all pages, parses each one, stacks them into one final DataFrame.
    """
    # 1. get the api key from .env using the api name
    api_key=get_api_key(config["name"])
    # if not found it raises a clear error immediately before any requests are made

    # 2. build auth once — reused for every page request
    auth=build_auth(config,api_key)
    # returns {"headers": {...}, "params": {...}}
    # built once here so we dont rebuild it on every page loop iteration

    max_pages=config["pagination"]["max_pages"]
    # this is the safety limit we set in the yaml

    print(f"\nStarting pipeline for: {config['name'].upper()}")
    print(f"Max pages set to: {max_pages}\n")

    #create empty list to collect DataFrames from each page
    all_pages=[]
    # we collect into a list first then concat once at the end

    for page in range(1,max_pages+1):
        print(f"Fetching page {page} of {max_pages}...")

        #fetch raw json for this page
        json_data=fetch_page(config,auth,page,extra_params)
        # calls requester.py
        # handles retries and rate limiting internally
        # returns a dict or {} if all attempts failed

        total_pages=json_data.get("total_pages",max_pages)

        if page>total_pages:
            print(f"Reached last available page ({total_pages}). Stopping.")
            break

        #parse the raw json into a clean DataFrame
        df_page=process_page(json_data,config)
        # extract_data → filter_columns → to_dataframe → clean_dataframe

        #skip empty pages
        if df_page.empty:
            print(f"  Page {page} returned no data, skipping.")
            continue

        all_pages.append(df_page)
        print(f"  Got {len(df_page)} records.")

        rate_limit(requests_per_sec=5)

        if page == max_pages or page == total_pages:
            break

    if not all_pages:
        print("Pipeline finished but no data was collected.")
        return pd.DataFrame()
        
    final_df = pd.concat(all_pages, ignore_index=True)
    # all_pages = [df_page1, df_page2, df_page3, ...]
    # pd.concat stacks them vertically (row wise)

    print(f"\nPipeline complete.")
    print(f"Total records fetched: {len(final_df)}")
    print(f"Columns: {list(final_df.columns)}\n")

    return final_df


def save_output(df:pd.DataFrame , config: dict , format:str="csv")-> bool:
    """
    Saves the final DataFrame to the output folder.
    Supports csv, json and parquet formats.
    """ 
    import os
    if df.empty:
        print("Nothing to save — DataFrame is empty.")
        return False
    
    filename=f"output/{config['name']}_data.{format}"

    os.makedirs("output",exist_ok=True)

    if format=="csv":
        df.to_csv(filename,index=False,encoding="utf-8-sig")
    
    elif format=="json":
        df.to_json(filename,orient="records",indent=2)
    
    elif format=="parquet":
        df.to_parquet(filename,index=False)

    else:
        print(f"Unknown format '{format}'. Use csv, json or parquet.")
        return False
    
    print(f"Data saved to: {filename}")
    return True





