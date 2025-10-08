from datetime import datetime
import re
import time
import polars as pl
from nba_api.stats.endpoints import LeagueDashTeamStats, LeagueGameFinder, BoxScoreTraditionalV2, PlayerDashboardByYearOverYear
import json 
from utils import retry

@retry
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

@retry
def find_game(team_id: str, date: str):
    game_data = LeagueGameFinder(team_id_nullable=team_id, date_from_nullable=date, date_to_nullable=date).get_json()

    try:
        results = json.loads(game_data)
        resultSets = results.get("resultSets", {})
        columns = resultSets[0].get("headers", {})
        data = resultSets[0].get("rowSet", {})
        df = pl.DataFrame(data, schema=columns, orient="row")
        return df["GAME_ID"][0]
    except Exception as e:
        print(f"Failed to retrieve data: {e}")
        return pl.DataFrame({})

@retry
def get_starters(game_id: str, team_id: str):
    boxscore = BoxScoreTraditionalV2(game_id=game_id)
    
    try:
        response = boxscore.get_json()
        results = json.loads(response)
        resultSets = results.get("resultSets", {})
        columns = resultSets[0].get("headers", {})
        data = resultSets[0].get("rowSet", {})
        box_score_df = pl.DataFrame(data, schema=columns, orient="row")
        df = box_score_df.filter(pl.col("TEAM_ID") == int(team_id))
        return df[["PLAYER_ID", "PLAYER_NAME"]][0:5]
    except Exception as e:
        print(f"Failed to retrieve data: {e}")
        return None 

@retry
def get_player_plus_minus(player_id: str, season: str):
    player_stats = PlayerDashboardByYearOverYear(
        player_id=player_id,
        season=season,
        # date_from_nullable=date,
        # date_to_nullable=date
    )
    try:
        response = player_stats.get_json()
        results = json.loads(response)
        resultSets = results.get("resultSets", {})
        columns = resultSets[0].get("headers", {})
        data = resultSets[0].get("rowSet", {})
        df = pl.DataFrame(data, schema=columns, orient="row")
        return df 
    except Exception as e:
        print(f"Failed to retrieve data: {e}")
        return pl.DataFrame({})
