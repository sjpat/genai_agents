## Schema for dataset.sqlite

### Table: `dataset_{Season}`

| Column Name | Data Type | Not Null | Primary Key |
|---|---|---|---|
| index | INTEGER | False | False |
| TEAM_NAME | TEXT | False | False |
| GP | REAL | False | False |
| W | REAL | False | False |
| L | REAL | False | False |
| W_PCT | REAL | False | False |
| MIN | REAL | False | False |
| FGM | REAL | False | False |
| FGA | REAL | False | False |
| FG_PCT | REAL | False | False |
| FG3M | REAL | False | False |
| FG3A | REAL | False | False |
| FG3_PCT | REAL | False | False |
| FTM | REAL | False | False |
| FTA | REAL | False | False |
| FT_PCT | REAL | False | False |
| OREB | REAL | False | False |
| DREB | REAL | False | False |
| REB | REAL | False | False |
| AST | REAL | False | False |
| TOV | REAL | False | False |
| STL | REAL | False | False |
| BLK | REAL | False | False |
| BLKA | REAL | False | False |
| PF | REAL | False | False |
| PFD | REAL | False | False |
| PTS | REAL | False | False |
| PLUS_MINUS | REAL | False | False |
| GP_RANK | REAL | False | False |
| W_RANK | REAL | False | False |
| L_RANK | REAL | False | False |
| W_PCT_RANK | REAL | False | False |
| MIN_RANK | REAL | False | False |
| FGM_RANK | REAL | False | False |
| FGA_RANK | REAL | False | False |
| FG_PCT_RANK | REAL | False | False |
| FG3M_RANK | REAL | False | False |
| FG3A_RANK | REAL | False | False |
| FG3_PCT_RANK | REAL | False | False |
| FTM_RANK | REAL | False | False |
| FTA_RANK | REAL | False | False |
| FT_PCT_RANK | REAL | False | False |
| OREB_RANK | REAL | False | False |
| DREB_RANK | REAL | False | False |
| REB_RANK | REAL | False | False |
| AST_RANK | REAL | False | False |
| TOV_RANK | REAL | False | False |
| STL_RANK | REAL | False | False |
| BLK_RANK | REAL | False | False |
| BLKA_RANK | REAL | False | False |
| PF_RANK | REAL | False | False |
| PFD_RANK | REAL | False | False |
| PTS_RANK | REAL | False | False |
| PLUS_MINUS_RANK | REAL | False | False |
| Date | TEXT | False | False |
| TEAM_NAME.1 | TEXT | False | False |
| GP.1 | REAL | False | False |
| W.1 | REAL | False | False |
| L.1 | REAL | False | False |
| W_PCT.1 | REAL | False | False |
| MIN.1 | REAL | False | False |
| FGM.1 | REAL | False | False |
| FGA.1 | REAL | False | False |
| FG_PCT.1 | REAL | False | False |
| FG3M.1 | REAL | False | False |
| FG3A.1 | REAL | False | False |
| FG3_PCT.1 | REAL | False | False |
| FTM.1 | REAL | False | False |
| FTA.1 | REAL | False | False |
| FT_PCT.1 | REAL | False | False |
| OREB.1 | REAL | False | False |
| DREB.1 | REAL | False | False |
| REB.1 | REAL | False | False |
| AST.1 | REAL | False | False |
| TOV.1 | REAL | False | False |
| STL.1 | REAL | False | False |
| BLK.1 | REAL | False | False |
| BLKA.1 | REAL | False | False |
| PF.1 | REAL | False | False |
| PFD.1 | REAL | False | False |
| PTS.1 | REAL | False | False |
| PLUS_MINUS.1 | REAL | False | False |
| GP_RANK.1 | REAL | False | False |
| W_RANK.1 | REAL | False | False |
| L_RANK.1 | REAL | False | False |
| W_PCT_RANK.1 | REAL | False | False |
| MIN_RANK.1 | REAL | False | False |
| FGM_RANK.1 | REAL | False | False |
| FGA_RANK.1 | REAL | False | False |
| FG_PCT_RANK.1 | REAL | False | False |
| FG3M_RANK.1 | REAL | False | False |
| FG3A_RANK.1 | REAL | False | False |
| FG3_PCT_RANK.1 | REAL | False | False |
| FTM_RANK.1 | REAL | False | False |
| FTA_RANK.1 | REAL | False | False |
| FT_PCT_RANK.1 | REAL | False | False |
| OREB_RANK.1 | REAL | False | False |
| DREB_RANK.1 | REAL | False | False |
| REB_RANK.1 | REAL | False | False |
| AST_RANK.1 | REAL | False | False |
| TOV_RANK.1 | REAL | False | False |
| STL_RANK.1 | REAL | False | False |
| BLK_RANK.1 | REAL | False | False |
| BLKA_RANK.1 | REAL | False | False |
| PF_RANK.1 | REAL | False | False |
| PFD_RANK.1 | REAL | False | False |
| PTS_RANK.1 | REAL | False | False |
| PLUS_MINUS_RANK.1 | REAL | False | False |
| Date.1 | TEXT | False | False |
| Score | REAL | False | False |
| Home-Team-Win | REAL | False | False |
| OU | REAL | False | False |
| OU-Cover | REAL | False | False |
| Days-Rest-Home | REAL | False | False |
| Days-Rest-Away | REAL | False | False |

## Schema for odds.sqlite

### Table: `odds_{Season}`

| Column Name | Data Type | Not Null | Primary Key |
|---|---|---|---|
| index | INTEGER | False | False |
| Unnamed: 0 | INTEGER | False | False |
| Date | TEXT | False | False |
| Home | TEXT | False | False |
| Away | TEXT | False | False |
| OU | REAL | False | False |
| Spread | REAL | False | False |
| ML_Home | INTEGER | False | False |
| ML_Away | TEXT | False | False |
| Points | INTEGER | False | False |
| Win_Margin | INTEGER | False | False |
| Days_Rest_Home | REAL | False | False |
| Days_Rest_Away | REAL | False | False |

## Schema for teams.sqlite

### Table: `teams_{Season}-{Month}-{Day}`

| Column Name | Data Type | Not Null | Primary Key |
|---|---|---|---|
| index | INTEGER | False | False |
| Unnamed: 0 | INTEGER | False | False |
| TEAM_ID | INTEGER | False | False |
| TEAM_NAME | TEXT | False | False |
| GP | INTEGER | False | False |
| W | INTEGER | False | False |
| L | INTEGER | False | False |
| W_PCT | REAL | False | False |
| MIN | REAL | False | False |
| FGM | REAL | False | False |
| FGA | REAL | False | False |
| FG_PCT | REAL | False | False |
| FG3M | REAL | False | False |
| FG3A | REAL | False | False |
| FG3_PCT | REAL | False | False |
| FTM | REAL | False | False |
| FTA | REAL | False | False |
| FT_PCT | REAL | False | False |
| OREB | REAL | False | False |
| DREB | REAL | False | False |
| REB | REAL | False | False |
| AST | REAL | False | False |
| TOV | REAL | False | False |
| STL | REAL | False | False |
| BLK | REAL | False | False |
| BLKA | REAL | False | False |
| PF | REAL | False | False |
| PFD | REAL | False | False |
| PTS | REAL | False | False |
| PLUS_MINUS | REAL | False | False |
| GP_RANK | INTEGER | False | False |
| W_RANK | INTEGER | False | False |
| L_RANK | INTEGER | False | False |
| W_PCT_RANK | INTEGER | False | False |
| MIN_RANK | INTEGER | False | False |
| FGM_RANK | INTEGER | False | False |
| FGA_RANK | INTEGER | False | False |
| FG_PCT_RANK | INTEGER | False | False |
| FG3M_RANK | INTEGER | False | False |
| FG3A_RANK | INTEGER | False | False |
| FG3_PCT_RANK | INTEGER | False | False |
| FTM_RANK | INTEGER | False | False |
| FTA_RANK | INTEGER | False | False |
| FT_PCT_RANK | INTEGER | False | False |
| OREB_RANK | INTEGER | False | False |
| DREB_RANK | INTEGER | False | False |
| REB_RANK | INTEGER | False | False |
| AST_RANK | INTEGER | False | False |
| TOV_RANK | INTEGER | False | False |
| STL_RANK | INTEGER | False | False |
| BLK_RANK | INTEGER | False | False |
| BLKA_RANK | INTEGER | False | False |
| PF_RANK | INTEGER | False | False |
| PFD_RANK | INTEGER | False | False |
| PTS_RANK | INTEGER | False | False |
| PLUS_MINUS_RANK | INTEGER | False | False |
| CFID | INTEGER | False | False |
| CFPARAMS | TEXT | False | False |
| Date | TEXT | False | False |
