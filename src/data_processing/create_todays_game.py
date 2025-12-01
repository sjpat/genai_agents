import os 
import sys 
sys.path.insert(1, os.path.join(sys.path[0], '..'))

import argparse
from datetime import datetime
from colorama import Fore, Style

import polars as pl
from src.DataProviders.SbrOddsProvider import SbrOddsProvider
from util.Dictionaries import team_index_current
from util.tools import create_todays_games, create_todays_games_from_odds, get_todays_games_json, get_latest_season_data

year = "2025"
season = "2025-26"
todays_games_url = f"https://data.nba.com/data/10s/v2015/json/mobile_teams/nba/{year}/scores/00_todays_scores.json"

def create_games(games, df, odds):
    match_data = []
    todays_games_uo = []
    home_team_odds = []
    away_team_odds = []

    home_team_days_rest = []
    away_team_days_rest = []

    for game in games:
        home_team = game[0]
        away_team = game[1]

        if home_team not in team_index_current or away_team not in team_index_current:
            continue

        if odds:
            try:
                game_odds = odds[home_team + ":" + away_team]
                todays_games_uo.append(game_odds['under_over_odds'])

                home_team_odds.append(game_odds[home_team]['money_line_odds'])
                away_team_odds.append(game_odds[away_team]['money_line_odds'])
            except KeyError:
                print(f"Odds not found for {home_team} vs {away_team}")
        
        else:
            todays_games_uo.append(input(home_team + ' vs ' + away_team + ': '))

            home_team_odds.append(input(home_team + ' odds: '))
            away_team_odds.append(input(away_team + ' odds: '))
        
        schedule_df = pl.read_csv('./src/data/nba_2025_schedule.csv', try_parse_dates=True)
        home_games = schedule_df.filter((pl.col('homeTeam') == home_team) | (pl.col('awayTeam') == home_team)).sort('gameDateEst')
        away_games = schedule_df.filter((pl.col('homeTeam') == away_team) | (pl.col('awayTeam') == away_team)).sort('gameDateEst')
        previous_home_game_date = home_games.filter(pl.col('gameDateEst') < datetime.today()).select('gameDateEst')[-2,0]
        previous_away_game_date = away_games.filter(pl.col('gameDateEst') < datetime.today()).select('gameDateEst')[-2,0]
        
        if previous_home_game_date:
            days_rest = (datetime.today() - previous_home_game_date).days
            home_team_days_rest.append(days_rest)
        else:
            home_team_days_rest.append(7)
        
        if previous_away_game_date:
            days_rest = (datetime.today() - previous_away_game_date).days
            away_team_days_rest.append(days_rest)
        else:
            away_team_days_rest.append(7)
        
        home_team_series = df.filter(pl.col('TEAM_NAME') == home_team)
        away_team_series = df.filter(pl.col('TEAM_NAME') == away_team)
        stats = pl.concat([home_team_series, away_team_series], how='vertical')
        stats = stats.with_columns(pl.lit(home_team_days_rest[-1]).alias("Day-Rest-Home"))
        stats = stats.with_columns(pl.lit(away_team_days_rest[-1]).alias("Day-Rest-Away"))
        match_data.append(stats)
    
    games_data_frame = pl.concat(match_data, how='vertical')
    # games_data_frame = games_data_frame.transpose()

    frame_ml = games_data_frame.drop(['TEAM_ID', 'TEAM_NAME'])
    data = frame_ml.to_numpy()
    data = data.astype(float)

    return data, todays_games_uo, frame_ml, home_team_odds, away_team_odds


def main():
    odds = None
    if args.odds:
        odds = SbrOddsProvider(sportsbook=args.odds).get_odds()
        games = create_todays_games_from_odds(odds)
        if len(games) == 0:
            print("No games found.")
            return
        if (games[0][0] + ':' + games[0][1]) not in list(odds.keys()):
            print(games[0][0] + ':' + games[0][1])
            print(Fore.RED,"--------------Games list not up to date for todays games!!! Scraping disabled until list is updated.--------------")
            print(Style.RESET_ALL)
            odds = None
        else:
            print(f"------------------{args.odds} odds data------------------")
            for g in odds.keys():
                home_team, away_team = g.split(":")
                print(f"{away_team} ({odds[g][away_team]['money_line_odds']}) @ {home_team} ({odds[g][home_team]['money_line_odds']})")
    else:
        data = get_todays_games_json(todays_games_url)
        games = create_todays_games(data)

    df = get_latest_season_data(season)
    return create_games(games, df, odds)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create today's NBA games data.")
    parser.add_argument('--odds', type=str, help='Specify sportsbook for odds data (e.g., "betonline"). If not provided, manual input will be prompted.')
    args = parser.parse_args()

    data, todays_games_uo, frame_ml, home_team_odds, away_team_odds = main()

    print("Games data prepared.")
    print(f"Todays Over/Under odds: {todays_games_uo}")
    print(f"Home Team Money Line odds: {home_team_odds}")
    print(f"Away Team Money Line odds: {away_team_odds}")   
    print("DataFrame for Money Line model:")
    print(frame_ml)