import os
import random
import time
import sys
from datetime import date, datetime, timedelta
from tqdm import tqdm
import polars as pl

sys.path.insert(1, os.path.join(sys.path[0], '..'))
from util.tools import get_api_data
      
# year = [2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]
year = [2025]
season = ["2024-25"]
# season = ["2007-08", "2008-09", "2009-10", "2010-11", "2011-12", "2012-13", "2013-14", "2014-15", "2015-16", "2016-17",
#           "2017-18", "2018-19", "2019-20", "2020-2021", "2021-2022"]

# month = [10, 11, 12, 1, 2, 3, 4, 5, 6]
month = [4]
days = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]

begin_year_pointer = year[0]
end_year_pointer = year[0]
count = 0

# con = sqlite3.connect("./src/data/teams.sqlite")
con = "sqlite:///./src/data/teams.sqlite"


for season1 in tqdm(season):
    # for month1 in tqdm(month):
    for month1 in month:
        if month1 == 1:
            count += 1
            end_year_pointer = year[count]
        # for day1 in tqdm(days):
        for day1 in days:
            if month1 == 10 and day1 < 19:
                continue
            if month1 in [4,6,9,11] and day1 > 30:
                continue
            if month1 == 2 and day1 > 28:
                continue
            if end_year_pointer == datetime.now().year:
                if month1 == datetime.now().month and day1 > datetime.now().day:
                    continue
                if month1 > datetime.now().month:
                    continue
            general_df = get_api_data(season=season1, date_from=f"{month1}/{day1}/{end_year_pointer}")
            if general_df.is_empty():
                print(f"Dataframe for {month1}/{day1}/{end_year_pointer} is empty")
                continue

            real_date = date(year=end_year_pointer, month=month1, day=day1) + timedelta(days=1)
            general_df = general_df.with_columns(pl.lit(str(real_date)).alias("Date"))

            x = str(real_date).split('-')
            general_df.write_database(table_name=f"teams_{season1}-{str(int(x[1]))}-{str(int(x[2]))}", connection=con, if_table_exists="replace")
            
            time.sleep(random.randint(1, 3))
    begin_year_pointer = year[count]