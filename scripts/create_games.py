import os
teams_con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/teams.sqlite"
odds_con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/odds.sqlite"
con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/dataset.sqlite"

# import sqlite3
import numpy as np
# import pandas as pd
import polars as pl
import sys
from datetime import datetime
from tqdm import tqdm
sys.path.insert(1, os.path.join(sys.path[0], '..'))
from util.Dictionaries import team_index_07, team_index_08, team_index_12, team_index_13, team_index_14, team_index_current

# season_array = ["2007-08", "2008-09", "2009-10", "2010-11", "2011-12", "2012-13", "2013-14", "2014-15", "2015-16",
#                 "2016-17", "2017-18", "2018-19", "2019-20", "2020-21", "2021-22", "2022-23"]
season_array = ["2024-25"]

df = pl.DataFrame
scores = []
win_margin = []
OU = []
OU_Cover = []
games = []
days_rest_away = []
days_rest_home = []

teams_con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/teams.sqlite"
odds_con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/odds.sqlite"

for season in tqdm(season_array):
    odds_df = pl.read_database_uri(f"select * from \"odds_{season}\"", odds_con)
    team_table_str = "teams_{}-{}-" + season
    year_count = 0

    for row in odds_df.iter_rows():
        home_team = row[2]
        away_team = row[3]

        date = row[1]
        date_array = date.split('-')
        if not date_array or len(date_array) < 2:
            continue
        year = date_array[0] + '-' + date_array[1]
        month = date_array[2][:2]
        day = date_array[2][2:]

        if month[0] == '0':
            month = month[1:]
        if day[0] == '0':
            day = day[1:]
        if int(month) == 1:
            year_count = 1
        end_year_pointer = int(date_array[0]) + year_count
        if end_year_pointer == datetime.now().year:
            if int(month) == datetime.now().month and int(day) >= datetime.now().day:
                continue
            if int(month) > datetime.now().month:
                continue

        team_df = pl.read_database_uri(f"select * from \"teams_{year}-{month}-{day}\"", teams_con)
        if team_df.height == 30:
            scores.append(row[8])
            OU.append(row[4])
            days_rest_home.append(row[10])
            days_rest_away.append(row[11])
            
            if row[9] > 0:
                win_margin.append(1)
            else:
                win_margin.append(0)

            if row[8] < row[4]:
                OU_Cover.append(0)
            elif row[8] > row[4]:
                OU_Cover.append(1)
            elif row[8] == row[4]:
                OU_Cover.append(2)

            # Select the home and away team rows as single-row DataFrames
            if season == '2007-08':
                home_team_df = team_df[team_index_07.get(home_team)]
                away_team_df = team_df[team_index_07.get(away_team)]
            elif season in ['2008-09', "2009-10", "2010-11", "2011-12"]:
                home_team_df = team_df[team_index_08.get(home_team)]
                away_team_df = team_df[team_index_08.get(away_team)]
            elif season == "2012-13":
                home_team_df = team_df[team_index_12.get(home_team)]
                away_team_df = team_df[team_index_12.get(away_team)]
            elif season == '2013-14':
                home_team_df = team_df[team_index_13.get(home_team)]
                away_team_df = team_df[team_index_13.get(away_team)]
            elif season in ['2022-23', '2023-24', '2024-25']:
                home_team_df = team_df[team_index_current.get(home_team)]
                away_team_df = team_df[team_index_current.get(away_team)]
            else:
                try:
                    home_team_df = team_df[team_index_14.get(home_team)]
                    away_team_df = team_df[team_index_14.get(away_team)]
                except Exception as e:
                    print(home_team)
                    raise e
                    
            # Rename columns for the away team
            away_team_renamed_df = away_team_df.rename({col: f"{col}.1" for col in away_team_df.columns})
            
            # Horizontally concatenate the home and renamed away team DataFrames
            game = pl.concat([home_team_df, away_team_renamed_df], how="horizontal")
            games.append(game)
# odds_con.close()
# teams_con.close()
season = pl.concat(games, how="vertical")
season = season.T
frame = season.drop(columns=['TEAM_ID', 'CFID', 'CFPARAMS', 'Unnamed: 0', 'Unnamed: 0.1', 'CFPARAMS.1', 'TEAM_ID.1', 'CFID.1'])
frame['Score'] = np.asarray(scores)
frame['Home-Team-Win'] = np.asarray(win_margin)
frame['OU'] = np.asarray(OU)
frame['OU-Cover'] = np.asarray(OU_Cover)
frame['Days-Rest-Home'] = np.asarray(days_rest_home)
frame['Days-Rest-Away'] = np.asarray(days_rest_away)
# fix types
for field in frame.columns.values:
    if 'TEAM_' in field  or 'Date' in field or field not in frame:
        continue
    frame[field] = frame[field].astype(float)
# con = sqlite3.connect("../../Data/dataset.sqlite")
# frame.to_sql("dataset_2012-23", con, if_exists="replace")
# con.close()

con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/dataset.sqlite"
frame.write_database("dataset_2012-23", con, if_table_exists="replace")