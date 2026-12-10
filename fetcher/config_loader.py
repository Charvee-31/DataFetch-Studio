import yaml
import os
REQUIRED_KEYS = ["name", "base_url", "auth_type", "data_key", "columns", "pagination"]

def load_config(api_name: str)->dict:
    print(api_name)
    config_path=os.path.join("configs",f"{api_name}.yaml")
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"No config found for '{api_name}' at {config_path}")
    with open(config_path,'r')as f:
        config=yaml.safe_load(f)
    
    _validate_config(config,api_name)
    return config

def _validate_config(config: dict, api_name: str):
    '''
    checks that all required keys exist in the config
    raises error if anything is missing
    '''
    missing=[key for key in REQUIRED_KEYS if key not in config]
    if missing:
        raise ValueError(f"Config for '{api_name}' is missing keys: {missing}")
    
