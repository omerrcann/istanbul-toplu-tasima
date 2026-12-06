-- Card type share by hour on normal weekdays (school days only, so the student effect is visible).
WITH x AS (
    SELECT h.hour, h.card, sum(h.passages) AS passages
    FROM hourly h JOIN days d USING (date)
    WHERE d.normal AND NOT d.is_weekend AND d.school_open
    GROUP BY ALL
)
SELECT hour, card, passages, passages / sum(passages) OVER (PARTITION BY hour) AS share
FROM x
ORDER BY hour, card;
