
print("main.py is running")
import argparse
from dotenv import load_dotenv
import pandas as pd
from fetcher.config_loader import load_config
from fetcher.pipeline import run_pipeline,save_output
load_dotenv()
# loads .env file so all os.getenv() calls work anywhere in the project
# called once here at the top level so you dont have to call it in every file

def parse_args():
    """
    Defines and parses all command line arguments.
    Separates this into its own function to keep main() clean.
    """

    parser=argparse.ArgumentParser(
        description="Generic API Fetcher — fetch and save data from any configured API"
    )

    parser.add_argument(
        "--source",
        required=True,
        help="Name of the API to fetch from. Must match a config file in configs/ folder. e.g. tmdb, newsapi"
        # --source is required — pipeline cant run without knowing which API
    )

    parser.add_argument(
        "--format",
        default="csv",
        choices=["csv","json","parquet"],
        help="Output format for saved data. Default is csv."
    )

    parser.add_argument(
        "--pages",
        type=int,
        default=None,
        help="Number of pages to fetch. Overrides max_pages in config if provided."
        # --pages is optional — if not provided we use max_pages from yaml
    )

    parser.add_argument(
        "--params",
        nargs="*",
        default=[],
        help="Optional extra params as key=value pairs. e.g. --params country=us category=technology"
        # nargs="*" means zero or more values accepted
    )

    parser.add_argument(
        "--multi",
        default=None,
        nargs="*",
        help="Loop through multiple values for a param or many params. e.g. --multi category=technology,business,sports"
    )

    return parser.parse_args()

def parse_extra_params(param_list:list)->dict:
    """
    Converts ["country=us", "category=technology"]
    into     {"country": "us", "category": "technology"}
    """
    extra_params={}

    for item in param_list:
        if "=" not in item:
            print(f"Warning: skipping '{item}' — params must be in key=value format.")
            continue

        key, value=item.split("=",1)
        # split on = but only once (maxsplit=1)

        extra_params[key.strip()]=value.strip()

    return extra_params

def run_multi(config:dict,multi_list:list,format="csv")->pd.DataFrame:
    """
    Loops through multiple values for a param and appends results.
    e.g. multi_list = ["category=technology,business,sports"]
    """
    from itertools import product
    # product() generates all combinations of multiple lists

    #parse all items in multi_list
    multi_params={}

    for raw in multi_list:
        # loops through every item
        if "=" not in raw:
            print(f"Warning: skipping '{raw}' — must be key=val1,val2")
            continue
        key,value_str=raw.split("=",1)
        values=[v.strip() for v in value_str.split(",")]
        multi_params[key]=values

    if not multi_params:
        print("No valid multi params found.")
        return pd.DataFrame()
        
    print(f"\nRunning multi-fetch for: {multi_params}\n")

    keys = list(multi_params.keys())
    # keys = ["category", "country"]

    value_combinations = list(product(*multi_params.values()))
    # multi_params.values() = [["technology", "business"], ["us", "gb"]]
    # product() generates cartesian product — every possible combination

    print(f"Total combinations to fetch: {len(value_combinations)}\n")

    all_dfs = []

    for combo in value_combinations:
        extra_params=dict(zip(keys,combo))
        
        print(f"\n--- Fetching {extra_params} ---")
        df = run_pipeline(config, extra_params)

        if df.empty:
            print(f"No data for {extra_params}, skipping.")
            continue

        #add all param values as columns so you know where each row came from
        for key, value in extra_params.items():
            df[key] = value

        print(f"Got {len(df)} records.")
        all_dfs.append(df)

    if not all_dfs:
        print("No data collected.")
        return pd.DataFrame()
        
    final_df=pd.concat(all_dfs,ignore_index=True)

    dedup_key=config.get("dedup_key","id")
    # use whatever the config says, default to id

    if dedup_key in final_df.columns:
        final_df=final_df.drop_duplicates(subset=dedup_key)
    else:
        final_df=final_df.drop_duplicates()


    return final_df




def main():
    args=parse_args()

    #load the config for the requested API
    print(f"Loading config for: {args.source}")
    config=load_config(args.source)
    # returns a Python dict

    #override max_pages if user passed --pages
    if args.pages is not None:
        config["pagination"]["max_pages"]=args.pages
        print(f"Overriding max pages to: {args.pages}")
        # lets user control how many pages without editing the yaml
    
    if args.multi:
        df=run_multi(config,args.multi,args.format)
    else:
        extra_params =parse_extra_params(args.params)
        print(f"extra_params:{extra_params}")
        # {} if user didnt pass --params

        df=run_pipeline(config,extra_params)
        # get_api_key → build_auth → fetch_page loop → process_page → final DataFrame

    if not df.empty:
        save_output(df,config,format=args.format)

    #show a preview of the data
    if not df.empty:
        print("\nPreview of fetched data:")
        print(df.head())
    else:
        print("No data fetched.")

if __name__=="__main__":
    main()
    #only run main() if this file is run directly
    # if another file imports main.py, main() wont run automatically
    #used for entry point files
