-- Average passages per hour on normal days, by mode and day type.
-- Averaging over days (not summing) keeps weekdays and weekends comparable.
WITH per_day AS (
    SELECT h.date, h.hour, h.mode,
           CASE WHEN d.weekday = 5 THEN 'Cumartesi' WHEN d.weekday = 6 THEN 'Pazar' ELSE 'Hafta içi' END AS day_type,
           sum(h.passages) AS passages
    FROM hourly h JOIN days d USING (date)
    WHERE d.normal
    GROUP BY ALL
)
SELECT mode, day_type, hour, avg(passages) AS avg_passages
FROM per_day
GROUP BY ALL
ORDER BY mode, day_type, hour;
