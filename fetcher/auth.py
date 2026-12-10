import os
from dotenv import load_dotenv

load_dotenv()

def get_api_key(api_name:str)->str:
    '''
    looks up api key in .env using the api_name
    '''
    env_var=f"{api_name.upper()}_API_KEY"
    key=os.getenv(env_var)

    if not key:
        raise EnvironmentError(
            f"API key not found. Add '{env_var}' to your .env file."
        )
    return key

def build_auth(config:dict,api_key:str)->dict:
    '''
    returns dict with either headers or params
    o/p always looks like "headers":{......},"params":{.....}
    so requester never needs to know which auth style was used
    '''
    auth={"headers":{},"params":{}}
    auth_type=config["auth_type"]
    key_name=config["auth_key_name"]

    if auth_type=="headers":
        auth["headers"]={
            "accept":"application/json",
            "Authorization":f"Bearer {api_key}"
        }
    elif auth_type=="params":
        auth["headers"] = {"accept": "application/json"}
        auth["params"] = {key_name: api_key}
    else:
        raise ValueError(f"Unknown auth_type '{auth_type}'. Use 'header' or 'params'.")
    return auth




    

