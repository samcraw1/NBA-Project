import { useState } from "react";
import { endpoints } from "../api";
import { EmptyState, ErrorState, SkeletonRows } from "../components/StateMessage";
import { SectionHeader } from "../components/SectionHeader";
import { monthDay } from "../format";
import { useFetch } from "../hooks/useFetch";
import type { TeamAverage, TeamGame } from "../types";

export function TeamGameLogPage() {
  // Newest season in the database and its teams (already ranked by points per game).
  const seasons = useFetch<string[]>(endpoints.seasons);
  const season = seasons.data?.[0];
  const teams = useFetch<TeamAverage[]>(season ? endpoints.teamAveragesFor(season) : null);
  const [picked, setPicked] = useState<number | null>(null);
  const teamId = picked ?? teams.data?.[0]?.team_id ?? null;
  const games = useFetch<TeamGame[]>(season && teamId ? endpoints.teamGames(teamId, season) : null);

  let content;
  if (seasons.loading || teams.loading || games.loading) {
    content = <SkeletonRows count={6} />;
  } else if (seasons.error || teams.error || games.error) {
    content = (
      <ErrorState
        message="Couldn't load the team game log from the database."
        onRetry={games.error ? games.reload : teams.error ? teams.reload : seasons.reload}
      />
    );
  } else if (!games.data?.length) {
    content = <EmptyState message="No games for this team yet." />;
  } else {
    const avg = Number(games.data[0].season_avg_points);
    content = (
      <>
        <p className="lead">
          Season average: <strong>{avg.toFixed(1)}</strong> points over {games.data.length} games.
        </p>
        <table className="mini-table">
          <thead>
            <tr>
              <th scope="col">Date</th>
              <th scope="col">PTS</th>
              <th scope="col">vs avg</th>
            </tr>
          </thead>
          <tbody>
            {[...games.data].reverse().map((g) => {
              const diff = Number(g.total_game_points) - Number(g.season_avg_points);
              return (
                <tr key={g.game_id}>
                  <td>{monthDay(g.game_date)}</td>
                  <td>{g.total_game_points}</td>
                  <td>{diff > 0 ? "+" : ""}{diff.toFixed(1)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </>
    );
  }

  return (
    <section className="panel" aria-labelledby="team-game-log-heading" aria-busy={games.loading}>
      <p className="crumbs"><a className="link" href="#/analytics">← Analytics</a></p>
      <SectionHeader id="team-game-log-heading" title={`Team game log${season ? `, ${season}` : ""}`} />
      {teams.data && (
        <select
          className="select"
          aria-label="Team"
          value={teamId ?? ""}
          onChange={(e) => setPicked(Number(e.target.value))}
        >
          {[...teams.data]
            .sort((a, b) => a.full_name.localeCompare(b.full_name))
            .map((t) => (
              <option key={t.team_id} value={t.team_id}>
                {t.full_name}
              </option>
            ))}
        </select>
      )}
      {content}
    </section>
  );
}
