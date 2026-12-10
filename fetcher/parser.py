#turning the raw messy json given by the API and turning it into clean pandas DF ready for ML
import pandas as pd

def extract_data(json_data:list, data_key:str)->list:
    if not json_data:
        # if json_data is empty dict {} (failed request from requester.py)
        # return empty list instead of crashing
        return[]
    data=json_data.get(data_key,[])
    # data_key = "results" for TMDB, "articles" for NewsAPI
    # .get(data_key, []) means "give me results, if missing return []"

    if not isinstance(data,list):
        print(f"Warning: expected a list at '{data_key}' but got {type(data)}")
        return []
    
    return data
    # returns a list of dicts, each dict is one record
    # [{"id": 1, "title": "Inception"}, {"id": 2, "title": "Interstellar"}]

def flatten_nested(data:list,nested_fields:dict)->list:
    """
    Extracts fields from nested dicts and adds them as flat columns.
    e.g. source: {id: "bbc", name: "BBC"} 
    becomes source_id: "bbc", source_name: "BBC"
    """
    if not nested_fields:
        return data
        # if no nested fields in config just return data as is
    flattened=[]

    for record in data:
        # record = {"title": "...", "source": {"id": "bbc", "name": "BBC"}}

        for parent_key,child_keys in nested_fields.items():
            nested=record.get(parent_key,{})
            #nested = {"id": "bbc-news", "name": "BBC News"}
            # if source key doesnt exist return empty dict

            if not isinstance(nested, dict):
                # safety check — if source isnt a dict skip it
                continue

            for child_key in child_keys:
                flat_key=f"{parent_key}_{child_key}"
                # flat_key = "source_id", "source_name"

                record[flat_key]=nested.get(child_key,None)
                # adds source_id and source_name directly to record
            
            record.pop(parent_key,None)
            # removes the original nested source dict
            # so you dont have a column with {"id":..., "name":...} in it
        
        flattened.append(record)
    return flattened
    

def filter_columns(data:list,columns:list)->list:
    if not data:
        return []
    filtered=[]
    for record in data:
        filtered_record={}
        for col in columns:
            filtered_record[col]=record.get(col,None)
        
        filtered.append(filtered_record)

    return filtered

def to_dataframe(data:list)->pd.DataFrame:
    if not data:
        return pd.DataFrame()
    df=pd.DataFrame(data)
    return df

def clean_data(df:pd.DataFrame)->pd.DataFrame:
    if df.empty:
        return df
    
    #drop rows where every single column is None/NaN
    df=df.dropna(how="all")

    # strip whitespace — this is never useful to keep
    df=df.apply(lambda s: s.map(lambda v: v.strip() if isinstance(v,str) else v))

    #reset index so rows are numbered cleanly 0,1,2...
    df = df.reset_index(drop=True)
    return df

def process_page(json_data:list,config:dict)->pd.DataFrame:
    """
    Master function — runs the full parsing pipeline for one page.
    This is the only function pipeline.py needs to call.
    """
    data=extract_data(json_data,config["data_key"])
    # step 1: pull the records out of the raw JSON

    nested_fields=config.get("nested_fields",{})
    data=flatten_nested(data,nested_fields)
    # must happen before filter_columns so source_id and source_name
    # exist in the record before we try to keep them

    columns=list(config["columns"])
    for parent_key,child_keys in nested_fields.items():
        for child_key in child_keys:
            columns.append(f"{parent_key}_{child_key}")
            # adds "source_id" and "source_name" to columns list
            # so filter_columns keeps them

    data=filter_columns(data,columns)
    # step 2: keep only the columns we want

    df=to_dataframe(data)
    # step 3: convert to DataFrame

    df=clean_data(df)
    #step 4: clean it

    return df
    # one clean DataFrame for this page, ready to be stacked with other pages



