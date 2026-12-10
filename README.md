# DataFetch Studio

Getting data out of an API usually means writing a new script every time: read the docs, handle the key, loop through pages, untangle nested JSON, save a CSV. I got tired of the repetition, so I built this.

Paste an API endpoint, tick the columns you want, and download your dataset. No code or config file needed for a new API.

## How it started

The first version was a command-line tool that needed a YAML file for every API (I began with TMDB and NewsAPI). It worked, but "generic" wasn't really true if you had to write config each time. This version detects the columns for you in a simple Streamlit app.

## What it does

- Finds the list of records in a JSON response
- Flattens nested objects into columns such as `source.name`
- Works with no authentication, a key in the URL or header, or a bearer token
- Follows page-number, offset and next-link pagination
- Exports to CSV or JSON

## Run it

    git clone https://github.com/Charvee-31/DataFetch-Studio.git
    cd DataFetch-Studio
    pip install -r requirements.txt
    streamlit run app.py

## Try it in a minute

1. Paste `https://pokeapi.co/api/v2/pokemon?limit=2000`
2. Click **Load columns** and keep `name`
3. Click **Fetch dataset**, then **Download CSV**

## Command line

The YAML workflow is still here for fetches you repeat. Copy `.env.example` to `.env`, add your keys, then:

    python main.py --source tmdb --pages 2
    python main.py --source newsapi --params category=technology

## Project layout

    app.py                 Streamlit interface
    main.py                command-line entry point
    fetcher/discovery.py   finds records and describes columns
    fetcher/universal.py   pagination for the app
    fetcher/               auth, requests, parsing for the command line
    configs/               YAML files for the command line

## What it can't do yet

It only handles GET requests that return JSON. OAuth logins and cursor-token pagination aren't supported, and the app doesn't remember your settings after a reload.
