# Need to figure out a way to incorporate player injury, load management

from util.tools import find_game, get_starters, get_player_plus_minus
from tqdm import tqdm
import polars as pl

season = ['2024-25']
month = [4]
days = [1]

con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/teams.sqlite"

for season in tqdm(season):
    for month in month:
        for day in days:
            if month == 10 and day < 19:
                continue 
            if month in [4,6,9,11] and day > 30:
                continue 
            if month == 2 and day > 28:
                continue
            
            query = f"SELECT * FROM 'teams_{str(season)}-{str(month)}-{str(day)}'"
            general_df = pl.read_database_uri(query, con)

            for row in general_df.iter_rows():
                team_id = str(row["TEAM_"])
                date = row["Date"][0]

                game_id = find_game(team_id, date)
                starters = get_starters(game_id)
                avg_plm = starters.with_columns((starters.map_rows(get_player_plus_minus)).alias("avg"))
