-- name: latest_daily_kpis
SELECT
    activity_date,
    dau,
    sessions,
    sessions_per_user,
    minutes_per_user,
    revenue_usd,
    arpdau,
    payer_conversion_pct
FROM v_daily_kpis
ORDER BY activity_date DESC
LIMIT 14;

-- name: cohort_retention
SELECT
    cohort_week,
    cohort_size,
    d1_retention_pct,
    d7_retention_pct,
    d14_retention_pct,
    d30_retention_pct
FROM v_cohort_retention
ORDER BY cohort_week DESC
LIMIT 12;

-- name: acquisition_performance
SELECT
    acquisition_channel,
    players,
    avg_ltv_usd,
    total_revenue_usd,
    payer_rate_pct,
    avg_observed_lifetime_days
FROM v_acquisition_summary
ORDER BY total_revenue_usd DESC;

-- name: best_segments
SELECT
    platform,
    country,
    acquisition_channel,
    players,
    avg_ltv_usd,
    total_revenue_usd,
    payer_rate_pct,
    avg_sessions
FROM v_segment_ltv
WHERE players >= 5
ORDER BY avg_ltv_usd DESC, players DESC
LIMIT 15;

-- name: top_skus
SELECT
    sku,
    COUNT(*) AS purchases,
    COUNT(DISTINCT player_id) AS buyers,
    ROUND(SUM(amount_usd), 2) AS revenue_usd,
    ROUND(AVG(amount_usd), 2) AS avg_order_value
FROM purchases
GROUP BY sku
ORDER BY revenue_usd DESC;

-- name: archetype_monetization
SELECT
    archetype,
    COUNT(*) AS players,
    ROUND(AVG(revenue_usd), 2) AS avg_ltv_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(is_payer) * 100.0, 2) AS payer_rate_pct,
    ROUND(AVG(sessions), 1) AS avg_sessions,
    ROUND(AVG(win_rate_pct), 2) AS avg_win_rate_pct
FROM v_player_lifetime
GROUP BY archetype
ORDER BY avg_ltv_usd DESC;

-- name: mode_balance
SELECT
    mode,
    character_class,
    matches,
    avg_match_minutes,
    avg_damage,
    win_rate_pct,
    draw_rate_pct
FROM v_mode_balance
ORDER BY ABS(win_rate_pct - 50.0) DESC, matches DESC
LIMIT 20;

-- name: automation_health
SELECT 'players' AS table_name, COUNT(*) AS row_count FROM players
UNION ALL
SELECT 'sessions' AS table_name, COUNT(*) AS row_count FROM sessions
UNION ALL
SELECT 'purchases' AS table_name, COUNT(*) AS row_count FROM purchases
UNION ALL
SELECT 'matches' AS table_name, COUNT(*) AS row_count FROM matches;
