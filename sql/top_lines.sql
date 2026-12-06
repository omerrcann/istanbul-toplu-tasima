-- Busiest lines on normal weekdays, ranked overall and within each mode.
WITH weekday_avg AS (
    SELECT l.mode, l.line, any_value(l.line_name) AS line_name, avg(l.passages) AS avg_weekday
    FROM line_daily l JOIN days d USING (date)
    WHERE d.normal AND NOT d.is_weekend
    GROUP BY l.mode, l.line
),
ranked AS (
    SELECT *,
           rank() OVER (ORDER BY avg_weekday DESC)                    AS overall_rank,
           rank() OVER (PARTITION BY mode ORDER BY avg_weekday DESC)  AS mode_rank,
           avg_weekday / sum(avg_weekday) OVER ()                     AS share_of_all,
           sum(avg_weekday) OVER (ORDER BY avg_weekday DESC
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
               / sum(avg_weekday) OVER ()                             AS cumulative_share
    FROM weekday_avg
)
SELECT * FROM ranked
WHERE overall_rank <= $n
ORDER BY overall_rank;
