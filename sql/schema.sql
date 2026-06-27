PRAGMA foreign_keys = OFF;

DROP VIEW IF EXISTS v_acquisition_summary;
DROP VIEW IF EXISTS v_segment_ltv;
DROP VIEW IF EXISTS v_mode_balance;
DROP VIEW IF EXISTS v_cohort_retention;
DROP VIEW IF EXISTS v_player_lifetime;
DROP VIEW IF EXISTS v_daily_kpis;

DROP TABLE IF EXISTS matches;
DROP TABLE IF EXISTS purchases;
DROP TABLE IF EXISTS sessions;
DROP TABLE IF EXISTS players;

CREATE TABLE players (
    player_id TEXT PRIMARY KEY,
    signup_date TEXT NOT NULL,
    country TEXT NOT NULL,
    platform TEXT NOT NULL,
    acquisition_channel TEXT NOT NULL,
    archetype TEXT NOT NULL,
    skill_score REAL NOT NULL,
    spend_affinity REAL NOT NULL,
    loyalty_score REAL NOT NULL
);

CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    player_id TEXT NOT NULL,
    session_date TEXT NOT NULL,
    session_number INTEGER NOT NULL,
    session_minutes REAL NOT NULL,
    levels_completed INTEGER NOT NULL,
    ads_watched INTEGER NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players (player_id)
);

CREATE TABLE purchases (
    purchase_id TEXT PRIMARY KEY,
    player_id TEXT NOT NULL,
    purchase_date TEXT NOT NULL,
    sku TEXT NOT NULL,
    amount_usd REAL NOT NULL,
    currency TEXT NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players (player_id)
);

CREATE TABLE matches (
    match_id TEXT PRIMARY KEY,
    player_id TEXT NOT NULL,
    match_date TEXT NOT NULL,
    mode TEXT NOT NULL,
    character_class TEXT NOT NULL,
    result TEXT NOT NULL,
    damage_dealt INTEGER NOT NULL,
    match_minutes REAL NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players (player_id)
);

CREATE INDEX idx_sessions_player_date ON sessions (player_id, session_date);
CREATE INDEX idx_purchases_player_date ON purchases (player_id, purchase_date);
CREATE INDEX idx_matches_mode_class ON matches (mode, character_class);

CREATE VIEW v_daily_kpis AS
WITH session_daily AS (
    SELECT
        session_date AS activity_date,
        COUNT(*) AS sessions,
        COUNT(DISTINCT player_id) AS dau,
        ROUND(SUM(session_minutes), 2) AS minutes_played,
        SUM(levels_completed) AS levels_completed,
        SUM(ads_watched) AS ads_watched
    FROM sessions
    GROUP BY session_date
),
purchase_daily AS (
    SELECT
        purchase_date AS activity_date,
        COUNT(*) AS purchases,
        COUNT(DISTINCT player_id) AS payers,
        ROUND(SUM(amount_usd), 2) AS revenue_usd
    FROM purchases
    GROUP BY purchase_date
)
SELECT
    sd.activity_date,
    sd.dau,
    sd.sessions,
    ROUND(sd.sessions * 1.0 / sd.dau, 2) AS sessions_per_user,
    sd.minutes_played,
    ROUND(sd.minutes_played * 1.0 / sd.dau, 2) AS minutes_per_user,
    sd.levels_completed,
    sd.ads_watched,
    COALESCE(pd.purchases, 0) AS purchases,
    COALESCE(pd.payers, 0) AS payers,
    COALESCE(pd.revenue_usd, 0.0) AS revenue_usd,
    ROUND(COALESCE(pd.revenue_usd, 0.0) / sd.dau, 2) AS arpdau,
    ROUND(COALESCE(pd.payers, 0) * 100.0 / sd.dau, 2) AS payer_conversion_pct
FROM session_daily sd
LEFT JOIN purchase_daily pd ON pd.activity_date = sd.activity_date;

CREATE VIEW v_player_lifetime AS
WITH session_totals AS (
    SELECT
        player_id,
        COUNT(*) AS sessions,
        ROUND(SUM(session_minutes), 2) AS lifetime_minutes,
        SUM(levels_completed) AS lifetime_levels,
        SUM(ads_watched) AS lifetime_ads,
        MIN(session_date) AS first_seen,
        MAX(session_date) AS last_seen
    FROM sessions
    GROUP BY player_id
),
purchase_totals AS (
    SELECT
        player_id,
        COUNT(*) AS purchases,
        ROUND(SUM(amount_usd), 2) AS revenue_usd
    FROM purchases
    GROUP BY player_id
),
match_totals AS (
    SELECT
        player_id,
        COUNT(*) AS matches_played,
        SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) AS wins,
        SUM(CASE WHEN result = 'loss' THEN 1 ELSE 0 END) AS losses
    FROM matches
    GROUP BY player_id
)
SELECT
    p.player_id,
    p.signup_date,
    p.country,
    p.platform,
    p.acquisition_channel,
    p.archetype,
    p.skill_score,
    p.spend_affinity,
    p.loyalty_score,
    COALESCE(st.sessions, 0) AS sessions,
    COALESCE(st.lifetime_minutes, 0.0) AS lifetime_minutes,
    COALESCE(st.lifetime_levels, 0) AS lifetime_levels,
    COALESCE(st.lifetime_ads, 0) AS lifetime_ads,
    COALESCE(pt.purchases, 0) AS purchases,
    COALESCE(pt.revenue_usd, 0.0) AS revenue_usd,
    CASE WHEN COALESCE(pt.revenue_usd, 0.0) > 0 THEN 1 ELSE 0 END AS is_payer,
    COALESCE(mt.matches_played, 0) AS matches_played,
    COALESCE(mt.wins, 0) AS wins,
    COALESCE(mt.losses, 0) AS losses,
    ROUND(COALESCE(mt.wins, 0) * 100.0 / NULLIF(mt.matches_played, 0), 2) AS win_rate_pct,
    CAST(julianday(COALESCE(st.last_seen, p.signup_date)) - julianday(p.signup_date) + 1 AS INTEGER) AS observed_lifetime_days
FROM players p
LEFT JOIN session_totals st ON st.player_id = p.player_id
LEFT JOIN purchase_totals pt ON pt.player_id = p.player_id
LEFT JOIN match_totals mt ON mt.player_id = p.player_id;

CREATE VIEW v_cohort_retention AS
WITH player_activity AS (
    SELECT
        p.player_id,
        strftime('%Y-W%W', p.signup_date) AS cohort_week,
        CAST(julianday(s.session_date) - julianday(p.signup_date) AS INTEGER) AS age_day
    FROM players p
    LEFT JOIN sessions s ON s.player_id = p.player_id
),
cohort_sizes AS (
    SELECT
        strftime('%Y-W%W', signup_date) AS cohort_week,
        COUNT(*) AS cohort_size
    FROM players
    GROUP BY strftime('%Y-W%W', signup_date)
)
SELECT
    pa.cohort_week,
    cs.cohort_size,
    ROUND(COUNT(DISTINCT CASE WHEN pa.age_day = 1 THEN pa.player_id END) * 100.0 / cs.cohort_size, 2) AS d1_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN pa.age_day = 7 THEN pa.player_id END) * 100.0 / cs.cohort_size, 2) AS d7_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN pa.age_day = 14 THEN pa.player_id END) * 100.0 / cs.cohort_size, 2) AS d14_retention_pct,
    ROUND(COUNT(DISTINCT CASE WHEN pa.age_day = 30 THEN pa.player_id END) * 100.0 / cs.cohort_size, 2) AS d30_retention_pct
FROM player_activity pa
JOIN cohort_sizes cs ON cs.cohort_week = pa.cohort_week
GROUP BY pa.cohort_week, cs.cohort_size;

CREATE VIEW v_mode_balance AS
SELECT
    mode,
    character_class,
    COUNT(*) AS matches,
    ROUND(AVG(match_minutes), 2) AS avg_match_minutes,
    ROUND(AVG(damage_dealt), 0) AS avg_damage,
    ROUND(SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS win_rate_pct,
    ROUND(SUM(CASE WHEN result = 'draw' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS draw_rate_pct
FROM matches
GROUP BY mode, character_class;

CREATE VIEW v_segment_ltv AS
SELECT
    platform,
    country,
    acquisition_channel,
    COUNT(*) AS players,
    ROUND(AVG(revenue_usd), 2) AS avg_ltv_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(is_payer) * 100.0, 2) AS payer_rate_pct,
    ROUND(AVG(observed_lifetime_days), 1) AS avg_observed_lifetime_days,
    ROUND(AVG(sessions), 1) AS avg_sessions
FROM v_player_lifetime
GROUP BY platform, country, acquisition_channel;

CREATE VIEW v_acquisition_summary AS
SELECT
    acquisition_channel,
    COUNT(*) AS players,
    ROUND(AVG(revenue_usd), 2) AS avg_ltv_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(is_payer) * 100.0, 2) AS payer_rate_pct,
    ROUND(AVG(observed_lifetime_days), 1) AS avg_observed_lifetime_days
FROM v_player_lifetime
GROUP BY acquisition_channel;

PRAGMA foreign_keys = ON;
