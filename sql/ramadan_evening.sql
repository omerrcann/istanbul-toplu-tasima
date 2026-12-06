-- Hourly profile on normal weekdays during Ramadan vs the weeks after it (Apr 24 - May 31).
-- Values are shares of the day's total, so the overall level does not matter.
WITH per_day AS (
    SELECT h.date, h.hour, sum(h.passages) AS passages
    FROM hourly h JOIN days d USING (date)
    WHERE d.normal AND NOT d.is_weekend
      AND (d.ramadan OR h.date BETWEEN DATE '2023-04-24' AND DATE '2023-05-31')
    GROUP BY ALL
),
shares AS (
    SELECT p.*, passages / sum(passages) OVER (PARTITION BY date) AS share FROM per_day p
)
SELECT CASE WHEN d.ramadan THEN 'Ramazan' ELSE 'Ramazan sonrası' END AS period, s.hour, avg(s.share) AS avg_share
FROM shares s JOIN days d USING (date)
GROUP BY ALL
ORDER BY period, hour;
