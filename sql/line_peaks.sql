-- Peak hour and "peakiness" of the busiest lines on weekdays.
-- peak_ratio = busiest hour / average hour between 06:00 and 23:00.
WITH prof AS (
    SELECT mode, line, any_value(line_name) AS line_name, hour, sum(passages) / sum(days) AS per_day
    FROM line_hourly
    WHERE NOT is_weekend
    GROUP BY mode, line, hour
),
top AS (
    SELECT line FROM prof GROUP BY line ORDER BY sum(per_day) DESC LIMIT $n
),
stats AS (
    SELECT p.*,
           row_number() OVER (PARTITION BY p.line ORDER BY per_day DESC) AS rn,
           avg(per_day) FILTER (WHERE hour BETWEEN 6 AND 23) OVER (PARTITION BY p.line) AS day_avg,
           sum(per_day) OVER (PARTITION BY p.line) AS daily_total,
           sum(per_day) FILTER (WHERE hour BETWEEN 7 AND 9) OVER (PARTITION BY p.line) AS morning,
           sum(per_day) FILTER (WHERE hour BETWEEN 17 AND 19) OVER (PARTITION BY p.line) AS evening
    FROM prof p JOIN top USING (line)
)
SELECT mode, line, line_name, hour AS peak_hour, per_day AS peak_passages, daily_total,
       per_day / day_avg AS peak_ratio, morning / evening AS morning_evening_ratio
FROM stats
WHERE rn = 1
ORDER BY daily_total DESC;
