import os
import sys
import polars as pl
from datetime import datetime
from tqdm import tqdm
from pathlib import Path

# --- Configuration ---

# Use pathlib for cross-platform and more readable paths
# Assumes 'data' directory is relative to the 'src' directory where the script lives
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "src" / "data"

# Define database connection strings
DB_PATH_TEAMS = f"sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/teams.sqlite"
DB_PATH_ODDS = f"sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/odds.sqlite"
DB_PATH_DATASET = f"sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/dataset.sqlite"

# Add parent directory to sys.path
# Note: This is functional, but for larger projects, consider using
# proper Python packaging or running your script as a module.
sys.path.insert(1, str(BASE_DIR))

# --- Main Processing Function ---

def main():
    # Set the season(s) to process
    season_array = ["2025-26"]

    games = []
    today = datetime.now().date()

    for season in season_array:
        print(f"Processing season: {season}...")
        
        try:
            odds_df = pl.read_database_uri(f'select * from "odds_{season}"', DB_PATH_ODDS)
        except Exception as e:
            print(f"Error reading odds table for season {season}: {e}")
            continue
        
        for row in tqdm(odds_df.to_dicts(), desc=f"Season {season}"):
            
            # --- 1. Date Parsing and Filtering ---
            game_date_str = row["Date"] # Assumes date is column 1
            date_parts = game_date_str.split('-')
            if len(date_parts) != 3:
                print(f"Skipping row with malformed date: {game_date_str}")
                continue
            
            season_str = f"{date_parts[0]}-{date_parts[1]}" # e.g., "2025-26"
            md_str = date_parts[2] # e.g., "1025"

            if len(md_str) != 4:
                print(f"Skipping row with malformed date: {game_date_str}")
                continue
            
            try:
                month_int = int(md_str[:2])
                day_int = int(md_str[2:])
                start_year_int = int(date_parts[0])
                
                # Determine correct calendar year (handles New Year crossover)
                # Assumes season starts > July (e.g., Oct) and ends < July (e.g., June)
                calendar_year = start_year_int + 1 if month_int < 7 else start_year_int
                game_date = datetime(calendar_year, month_int, day_int).date()
            
            except ValueError as e:
                print(f"Skipping invalid date (e.g., Feb 30): {game_date_str} -> {e}")
                continue
            
            # Skip games that haven't happened yet
            if game_date >= today:
                continue

            # --- 2. Database Query for Team Stats ---
            home_team = row['Home'] # Assumes Home Team is column 2
            away_team = row['Away'] # Assumes Away Team is column 3

            # Use un-padded month/day for table name, as in original script
            table_name = f"teams_{season_str}-{month_int}-{day_int}"
            
            try:
                team_df = pl.read_database_uri(f'select * from "{table_name}"', DB_PATH_TEAMS)
            except Exception as e:
                # This is common if a game was scheduled but not played, or data is missing
                print(f"Warning: Could not read table '{table_name}'. Skipping game. Error: {e}")
                continue
                
            if team_df.is_empty():
                print(f"Warning: Table '{table_name}' is empty. Skipping game.")
                continue

            # --- 3. Assemble Game Data ---            
            home_team_df = team_df.filter(pl.col("TEAM_NAME") == home_team)
            away_team_df = team_df.filter(pl.col("TEAM_NAME") == away_team)
            
            # Rename away team columns
            away_team_renamed_df = away_team_df.rename({col: f"{col}.1" for col in away_team_df.columns})
            
            # Combine home and away stats
            game = pl.concat([home_team_df, away_team_renamed_df], how="horizontal")
            
            # --- 4. Calculate and Add Target Variables ---
            total_score = row['Points']
            over_under_line = row['OU']
            
            # 0 = Home Loss (or Away Win), 1 = Home Win
            win_margin_val = 1 if row['Win_Margin'] > 0 else 0 
            
            # 0 = Under, 1 = Over, 2 = Push
            if total_score < over_under_line:
                ou_cover = 0
            elif total_score > over_under_line:
                ou_cover = 1
            else:
                ou_cover = 2

            # Add new columns directly to the 'game' DataFrame
            game = game.with_columns([
                pl.lit(total_score).alias("Score"),
                pl.lit(win_margin_val).alias("Home-Team-Win"),
                pl.lit(over_under_line).alias("OU"),
                pl.lit(ou_cover).alias("OU-Cover"),
                pl.lit(row['Days_Rest_Home']).alias("Days-Rest-Home"),
                pl.lit(row['Days_Rest_Away']).alias("Days-Rest-Away"),
            ])
            
            games.append(game)

    # --- 5. Final Processing and Save ---
    if not games:
        print("No games were processed. Exiting.")
        return

    print(f"\nTotal games processed: {len(games)}")
    
    # Concatenate all single-row DataFrames into one large DataFrame
    frame = pl.concat(games, how="vertical")

    # Drop metadata columns
    cols_to_drop = [
        'TEAM_ID', 'CFID', 'CFPARAMS', 'Unnamed: 0',
        'TEAM_ID.1', 'CFID.1', 'CFPARAMS.1', 'Unnamed: 0.1'
    ]
    # Drop only the columns that actually exist
    existing_cols_to_drop = [col for col in cols_to_drop if col in frame.columns]
    frame = frame.drop(existing_cols_to_drop)

    # Fix types: Cast all columns to Float64, except for specific ones
    
    # Identify columns to *exclude* from casting
    exclude_cols = set()
    for col in frame.columns:
        if 'TEAM_' in col or 'Date' in col:
            exclude_cols.add(col)

    # Add our manually created (already correct) columns to the exclusion list
    exclude_cols.update([
        "Score", "Home-Team-Win", "OU", "OU-Cover",
        "Days-Rest-Home", "Days-Rest-Away"
    ])
    
    # Get the list of columns *to* cast
    cols_to_cast = [col for col in frame.columns if col not in exclude_cols]

    frame = frame.with_columns(
        [pl.col(c).cast(pl.Float64, strict=False) for c in cols_to_cast]
    )

    # Write to the final database
    try:
        table_name = "dataset_2012-23"
        print(f"Writing frame to database: {frame}")
        # table_name = "dataset_2025-26"
        frame.write_database(table_name, DB_PATH_DATASET, if_table_exists="append")
        print("Write complete.")
    except Exception as e:
        print(f"Error writing to database: {e}")

# Standard Python entry point
if __name__ == "__main__":
    main()