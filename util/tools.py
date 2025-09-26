from datetime import datetime
import re
import requests
import time
import polars as pl
from nba_api.stats.endpoints import LeagueDashTeamStats
import json 

def get_api_data(season: str, date_from: str):
    team_stats = LeagueDashTeamStats(season=season, date_from_nullable=date_from, date_to_nullable=date_from)
    time.sleep(27)
    try:
        response = team_stats.get_response()
        results = json.loads(response)

        resultSets = results.get("resultSets", {})
        columns = resultSets[0].get("headers", {})
        data = resultSets[0].get("rowSet", {})
        df = pl.DataFrame(data, schema=columns, orient="row")
        return df
    except Exception as e:
        print(f"Failed to retrieve data: {e}")
        return pl.DataFrame({})

def get_date(date_string):
    year1, month, day = re.search(r'(\d+)-\d+-(\d\d)(\d\d)', date_string).groups()
    year = year1 if int(month) > 8 else int(year1) + 1
    return datetime.strptime(f"{year}-{month}-{day}", '%Y-%m-%d')