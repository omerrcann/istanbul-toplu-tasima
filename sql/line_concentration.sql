-- How concentrated is ridership? Share of weekday passages carried by the top k lines.
WITH weekday_avg AS (
    SELECT l.line, l.mode, avg(l.passages) AS avg_weekday
    FROM line_daily l JOIN days d USING (date)
    WHERE d.normal AND NOT d.is_weekend
    GROUP BY ALL
),
ranked AS (
    SELECT row_number() OVER (ORDER BY avg_weekday DESC) AS k,
           sum(avg_weekday) OVER (ORDER BY avg_weekday DESC ROWS UNBOUNDED PRECEDING) / sum(avg_weekday) OVER () AS cumulative_share
    FROM weekday_avg
)
SELECT k, cumulative_share, (SELECT count(*) FROM weekday_avg) AS n_lines
FROM ranked
WHERE k IN (1, 5, 10, 20, 50, 100);
