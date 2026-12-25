-- SQLite 3.25+，user_action 为原始日志表，time 格式为 YYYY-MM-DD HH
WITH per_buyer AS (
    SELECT item_category, user_id, COUNT(*) AS records,
           COUNT(DISTINCT substr(time, 1, 10)) AS days
    FROM user_action
    WHERE behavior_type = 4
    GROUP BY item_category, user_id
), top_categories AS (
    SELECT item_category, COUNT(*) AS buyers,
           SUM(CASE WHEN records >= 2 THEN 1 ELSE 0 END) AS multi,
           SUM(CASE WHEN days >= 2 THEN 1 ELSE 0 END) AS cross_day
    FROM per_buyer
    GROUP BY item_category
    ORDER BY buyers DESC, item_category
    LIMIT 3
), rates AS (
    SELECT *, 100.0 * multi / buyers AS a, 100.0 * cross_day / buyers AS b
    FROM top_categories
)
SELECT item_category, buyers, multi, cross_day, multi - cross_day AS same_day_only,
       ROUND(a, 2) AS multi_pct, RANK() OVER (ORDER BY a DESC) AS multi_rank,
       ROUND(b, 2) AS cross_day_pct, RANK() OVER (ORDER BY b DESC) AS cross_day_rank,
       ROUND(a - b, 2) AS gap_pp
FROM rates
ORDER BY multi_rank;
