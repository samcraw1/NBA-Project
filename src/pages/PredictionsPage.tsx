import { useEffect, useState } from "react";
import { endpoints } from "../api";
import { PlayerRows } from "../components/PlayerRows";
import { EmptyState, ErrorState, SkeletonRows } from "../components/StateMessage";
import { SectionHeader } from "../components/SectionHeader";
import { useFetch } from "../hooks/useFetch";
import type { PlayerPoints, Score20Prediction } from "../types";

type Row = PlayerPoints & { pos?: string | null };

export function PredictionsPage() {
  const [query, setQuery] = useState("");
  const [term, setTerm] = useState("");
  const [selected, setSelected] = useState<number | null>(null);

  // Wait for a pause in typing before searching, same idea as the Players page.
  useEffect(() => {
    const id = setTimeout(() => setTerm(query), 250);
    return () => clearTimeout(id);
  }, [query]);

  const players = useFetch<Row[]>(endpoints.playerSearch(term, 10));
  const prediction = useFetch<Score20Prediction>(selected ? endpoints.playerScore20(selected) : null);

  let list;
  if (players.loading) list = <SkeletonRows count={4} />;
  else if (players.error) list = <ErrorState message="Couldn't search players." onRetry={players.reload} />;
  else if (!players.data?.length) list = <EmptyState message="No players match." />;
  else list = <PlayerRows players={players.data} onSelect={setSelected} />;

  let result = null;
  if (selected) {
    if (prediction.loading) result = <SkeletonRows count={1} />;
    else if (prediction.error || !prediction.data) {
      result = <EmptyState message="No prediction for this player (needs 5 games played)." />;
    } else {
      const d = prediction.data;
      result = (
        <div className="panel" role="status">
          <h3>{d.playerName}</h3>
          <p className="lead">
            Last 5 games average {d.prior5GameAvgPts.toFixed(1)} points (through {d.lastGame}).
          </p>
          <p>
            <strong>{Math.round(d.probability * 100)}%</strong> chance of scoring 20+ in the next game.
          </p>
          <p style={{ color: "var(--muted)" }}>
            Simple logistic regression on one feature ({d.modelVersion}). A projection, not a promise.
          </p>
        </div>
      );
    }
  }

  return (
    <section className="panel" aria-labelledby="predictions-heading">
      <p className="crumbs"><a className="link" href="#/analytics">← Analytics</a></p>
      <SectionHeader id="predictions-heading" title="Scores 20+ predictions" />
      <p className="lead">Pick a player to see the chance they score 20 or more in their next game.</p>
      <input
        className="input"
        type="search"
        placeholder="Search players"
        aria-label="Search players"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {result}
      {list}
    </section>
  );
}
