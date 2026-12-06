-- Daily passages per mode, with calendar flags.
SELECT d.date, d.weekday, d.is_weekend, d.holiday, d.half_day, d.special, d.ramadan, d.school_open, d.normal,
       h.mode, sum(h.passages) AS passages
FROM hourly h
JOIN days d USING (date)
GROUP BY ALL
ORDER BY d.date, h.mode;
