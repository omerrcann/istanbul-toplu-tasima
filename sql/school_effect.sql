-- Mid-term school break (Mon 17 - Wed 19 April 2023) vs the same weekdays (Mon-Wed) of the
-- surrounding weeks (3 Apr - 3 May). Only the schools change, so the drop per card type
-- shows which cards students use.
WITH w AS (
    SELECT h.card, d.school_open, h.date, sum(h.passages) AS passages
    FROM hourly h JOIN days d USING (date)
    WHERE d.normal AND d.weekday <= 2
      AND h.date BETWEEN DATE '2023-04-03' AND DATE '2023-05-03'
    GROUP BY ALL
)
SELECT card,
       avg(passages) FILTER (WHERE school_open)     AS school_days,
       avg(passages) FILTER (WHERE NOT school_open) AS break_days,
       avg(passages) FILTER (WHERE NOT school_open) / avg(passages) FILTER (WHERE school_open) - 1 AS change,
       count(DISTINCT date) FILTER (WHERE school_open)     AS n_school_days,
       count(DISTINCT date) FILTER (WHERE NOT school_open) AS n_break_days
FROM w
GROUP BY card
ORDER BY school_days DESC;
