with team_game_points as (
    
    select t.team_id, t.full_name, g.game_id, g.season, sum(pgs.pts) as total_game_points
from teams as t
join player_game_stats as pgs on pgs.team_id = t.team_id
join games as g on pgs.game_id = g.game_id
group by t.team_id, t.full_name, g.game_id , g.season
)
select 
    team_id,
    game_id,
    season,
    full_name,
    total_game_points,
    avg(total_game_points) over(
        partition by team_id, full_name, season
        ) as season_avg_points
from team_game_points;




WITH total_fantasy_points AS (
    SELECT
        p.player_id,
        p.full_name,
        g.season,
        g.game_date,
        pgs.game_id,
        pgs.fantasy_pts
    FROM players AS p
    JOIN player_game_stats AS pgs ON p.player_id = pgs.player_id
    JOIN games AS g ON g.game_id = pgs.game_id
    WHERE g.game_date <= CURRENT_DATE
),
running_totals AS (
    SELECT
        player_id,
        full_name,
        season,
        game_date,
        game_id,
        fantasy_pts,
        SUM(fantasy_pts) OVER (
            PARTITION BY player_id
            ORDER BY game_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS running_fantasy_points
    FROM total_fantasy_points
),
latest_game AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY player_id
            ORDER BY game_date DESC
        ) AS row_num
    FROM running_totals
)
SELECT
    player_id,
    full_name,
    season,
    game_date,
    game_id,
    running_fantasy_points
FROM latest_game
WHERE row_num = 1