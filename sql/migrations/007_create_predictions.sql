-- One row per (game, player, model version): the 20+ points prediction made BEFORE the game,
-- later filled in with what actually happened.
--
-- No foreign key to games on purpose: tonight's games are not in `games` until they are over and loaded.
-- game_id is TEXT like the other tables (keeps the leading zeros, e.g. '0022601204').
CREATE TABLE predictions (
    game_id TEXT NOT NULL,
    player_id INTEGER NOT NULL REFERENCES players (player_id),
    team_id INTEGER NOT NULL REFERENCES teams (team_id),
    opponent_team_id INTEGER NOT NULL REFERENCES teams (team_id),
    game_date DATE NOT NULL,                 -- the game's date in US Eastern, as the scoreboard reports it
    tipoff TIMESTAMPTZ NOT NULL,             -- scheduled start of this game
    prior_5_avg_pts NUMERIC NOT NULL,        -- the model's inputs: average over the player's previous 5 games played
    prior_5_avg_min NUMERIC NOT NULL,
    p20 NUMERIC NOT NULL CHECK (p20 BETWEEN 0 AND 1),   -- predicted chance of scoring 20 or more
    predicted_20_plus BOOLEAN NOT NULL,      -- the call: p20 >= 0.5
    model_version TEXT NOT NULL,
    locked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    locked_before_tipoff BOOLEAN NOT NULL,   -- true only if the prediction was stored before this game started
    -- filled in at grading time:
    actual_pts INTEGER,
    played BOOLEAN,                          -- false = DNP (did not play)
    correct BOOLEAN,                         -- predicted_20_plus = (actual_pts >= 20); null until graded, null for DNP
    graded_at TIMESTAMPTZ,
    PRIMARY KEY (game_id, player_id, model_version)
);

CREATE INDEX predictions_game_date_idx ON predictions (game_date);
