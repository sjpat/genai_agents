from datetime import datetime
import re
import time
import polars as pl
import requests

from nba_api.stats.endpoints import (
    LeagueDashTeamStats, 
    LeagueGameFinder, 
    BoxScoreTraditionalV2, 
    PlayerDashboardByYearOverYear,
    ScheduleLeagueV2
)

import json 
from util.utils import retry
from util.Dictionaries import team_index_current

@retry
def get_api_data(season: str, date_from: str):
    team_stats = LeagueDashTeamStats(
        season=season, 
        date_from_nullable=date_from, 
        date_to_nullable=date_from, 
        season_type_all_star="Regular Season",
        # measure_type_detailed_defense="Advanced",  # (Base)|(Advanced)|(Misc)|(Four Factors)|(Scoring)|(Opponent)|(Usage)|(Defense)
        # pace_adjust="Y",
        # per_mode_detailed="Per100Possessions", # (Totals)|(PerGame)|(MinutesPer)|(Per48)|(Per40)|(Per36)|(PerMinute)|(PerPossession)|(PerPlay)|(Per100Possessions)|(Per100Plays)
        )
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

# @retry
# def get_team_ratings(season: str, starters):

def create_todays_games(input_list):
    games = []
    for game in input_list:
        home = game.get('h')
        away = game.get('v')
        home_team = home.get('tc') + ' ' + home.get('tn')
        away_team = away.get('tc') + ' ' + away.get('tn')
        games.append([home_team, away_team])
    return games


def create_todays_games_from_odds(input_dict):
    games = []
    for game in input_dict.keys():
        home_team, away_team = game.split(":")
        if home_team not in team_index_current or away_team not in team_index_current:
            continue
        games.append([home_team, away_team])
    return games

def get_todays_games_json(url):
    games_header = {
        'user-agent': 'Mozilla/5.0 (Windows NT 6.2; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/57.0.2987.133 Safari/537.36',
        'Dnt': '1',
        'Accept-Encoding': 'gzip, deflate, sdch',
        'Accept-Language': 'en',
        'origin': 'http://stats.nba.com',
        'Referer': 'https://github.com'
    }

    raw_data = requests.get(url, headers=games_header)
    json = raw_data.json()
    return json.get('gs').get('g')

@retry
def get_season_schedule(season: str):
    try:
        response = ScheduleLeagueV2(season=season)
        response_json = response.get_json()
        results = json.loads(response_json)

        league_schedule = results["leagueSchedule"]
        game_dates = league_schedule["gameDates"]

        games = []
        for game in game_dates:
            game_date = game["gameDate"]
            games_list = game["games"]
            for g in games_list:
                games.append(g)

        schedule = pl.DataFrame(games)

        # Update columns to readable team names
        schedule = schedule.with_columns(
            pl.col("homeTeam").map_elements(lambda x: x["teamCity"] + " " + x["teamName"])
        )

        schedule = schedule.with_columns(
            pl.col("awayTeam").map_elements(lambda x: x["teamCity"] + " " + x["teamName"])
        )

        # Convert datetime strings to datetime objects
        schedule = schedule.with_columns(
            pl.col("gameDateEst").str.strptime(pl.Datetime, format="%Y-%m-%dT%H:%M:%SZ")
        )
        return schedule["gameDateEst", "arenaName", "homeTeam", "awayTeam"]
    except Exception as e:
        print(f"Failed to retrieve schedule: {e}")
        return pl.DataFrame({})

@retry 
def get_latest_season_data(season: str):
    try:
        results = LeagueDashTeamStats(season=season, season_type_all_star="Regular Season", date_from_nullable="10/21/2025")
        response = results.get_json()
        results = json.loads(response)
        resultSets = results.get("resultSets", {})
        columns = resultSets[0].get("headers", {})
        data = resultSets[0].get("rowSet", {})
        df = pl.DataFrame(data, schema=columns, orient="row")
        return df
    except Exception as e:
        print(f"Failed to retrieve data: {e}")
        return pl.DataFrame({})