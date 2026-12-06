-- Share of passages that are transfers, by mode and hour (normal weekdays).
SELECT h.mode, h.hour,
       sum(h.passages) FILTER (WHERE h.is_transfer) / sum(h.passages) AS transfer_share,
       sum(h.passages) AS passages
FROM hourly h JOIN days d USING (date)
WHERE d.normal AND NOT d.is_weekend
GROUP BY ALL
ORDER BY h.mode, h.hour;
