import { endpoints } from "../api";
import { PlayerRows } from "../components/PlayerRows";
import { EmptyState, ErrorState, SkeletonRows } from "../components/StateMessage";
import { SectionHeader } from "../components/SectionHeader";
import { useFetch } from "../hooks/useFetch";
import type { FantasyCareerTotal } from "../types";

export function FantasyCareerPage({ onSelectPlayer }: { onSelectPlayer: (playerId: number) => void }) {
  const totals = useFetch<FantasyCareerTotal[]>(endpoints.fantasyCareerTotals);

  let content;
  if (totals.loading) {
    content = <SkeletonRows count={6} />;
  } else if (totals.error) {
    content = <ErrorState message="Couldn't load career fantasy totals from the database." onRetry={totals.reload} />;
  } else if (!totals.data?.length) {
    content = <EmptyState message="No fantasy totals yet." />;
  } else {
    content = (
      <PlayerRows
        players={totals.data.map((player, i) => ({
          playerId: player.player_id,
          playerName: player.full_name,
          pos: `Through ${player.game_date}`,
          pts: Number(Number(player.running_fantasy_points).toFixed(0)),
          rank: i + 1,
        }))}
        onSelect={onSelectPlayer}
        showRank
      />
    );
  }

  return (
    <section className="panel" aria-labelledby="fantasy-career-heading" aria-busy={totals.loading}>
      <p className="crumbs"><a className="link" href="#/analytics">← Analytics</a></p>
      <SectionHeader id="fantasy-career-heading" title="Career fantasy totals" />
      <p className="lead">
        Each player's running fantasy-point total across every season in the database (2025-26 and 2026-27),
        taken at their latest game.
      </p>
      {content}
    </section>
  );
}
