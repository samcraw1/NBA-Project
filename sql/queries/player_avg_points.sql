select p.full_name, avg(pgs.pts)
from players as p
inner join player_game_stats as pgs on p.player_id = pgs.player_id
group by p.player_id
order by avg(pgs.pts) desc
limit 10;



select p.player_id, p.full_name, pgs.pts, g.season
from players as p
join player_game_stats as pgs on pgs.player_id = p.player_id
join games as g on g.game_id = pgs.game_id
where season =  '2026-27'
group by p.full_name, pts, g.season, p.player_id;