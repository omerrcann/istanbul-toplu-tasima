-- Each special day vs the expected value: the mean of the same weekday on normal days
-- within +-21 days (so seasonal drift stays small).
WITH daily AS (
    SELECT h.date, sum(h.passages) AS passages FROM hourly h GROUP BY h.date
),
d2 AS (
    SELECT d.*, x.passages FROM days d JOIN daily x USING (date)
),
baseline AS (
    SELECT s.date, avg(b.passages) AS expected, count(b.passages) AS baseline_days
    FROM d2 s
    JOIN d2 b ON b.weekday = s.weekday AND b.normal AND abs(date_diff('day', b.date, s.date)) <= 21
    WHERE s.special IS NOT NULL
    GROUP BY s.date
)
SELECT s.date, s.special, s.weekday, s.passages, b.expected, b.baseline_days,
       s.passages / b.expected - 1 AS change
FROM d2 s JOIN baseline b USING (date)
ORDER BY s.date;
