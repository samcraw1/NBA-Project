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

