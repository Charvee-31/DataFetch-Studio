import time
import requests

def fetch_page(config: dict,auth:dict,page:int,extra_params={}):
    """
    Fetches a single page from the API.
    Retries up to 3 times if something goes wrong.
    """
    params={}
    params.update(config.get("default_params",{}))
    #gets default params from config, if doesnt exist give empty dict
    if auth["params"]:
        #if the auth_style is params
        params.update(auth["params"])
    params[config["pagination"]["param_name"]]=page
    #sets params[page]=page ie the page number in func

    #adding optional/extra params
    allowed=config.get("optional_params",[])
    for key,value in extra_params.items():
        if key in allowed:
            params[key]=value
        else:
            print(f"Warning '{key}' is not an allowed param,skipping")
        
    #retry logic 3 times
    for attempt in range(1,4):
        try:
            print(f"page {page}-attempt {attempt}...")

            response=requests.get(
                config["base_url"],
                headers=auth["headers"],
                params=params,
                timeout=15
            )
            response.raise_for_status()
            # 200 → nothing happens, continues
            # 404 → raises requests.exceptions.HTTPError
            # 429 → raises requests.exceptions.HTTPError (rate limited)
            # 500 → raises requests.exceptions.HTTPError (server error)


            return response.json()
        
        except requests.exceptions.HTTPError as e:
            status=response.status_code

            if status==429:
                # 429 means "too many requests" — API is rate limiting you
                print(f"  Rate limited. Waiting 10 seconds...")
                time.sleep(10)
                #pauses execution for 10 sec then loop retries
            elif status>=500:
                print(f"  Server error ({status}). Waiting 5 seconds...")
                time.sleep(5)
            else:
                # 4xx that isnt 429 — bad request, wrong key, not found etc.
                # retrying wont help here so we stop immediately
                print(f"  Client error ({status}): {e}")
                return {}
        except requests.exceptions.ConnectionError:
            # internet dropped, DNS failed, API is down etc.
            print(f"  Connection error. Waiting 5 seconds...")
            time.sleep(5)
        except requests.exceptions.Timeout:
            # request took too long to respond
            print(f"  Request timed out. Waiting 5 seconds...")
            time.sleep(5)
        
    print(f"Page{page} failed after 3 attempts. Skipping ")
    return{}

    
def rate_limit(requests_per_sec: int=5):
    """
    Simple rate limiter — pauses between requests.
    Default is 5 requests per second which is safe for most APIs.
    """
    time.sleep(1/requests_per_sec)
    
