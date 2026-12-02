-- A case with no closure timestamp counts as not closed by either threshold.
WITH flags AS (
    SELECT month, request_type,
           COALESCE(delay_us <= :d7, 0) AS by_7d,
           COALESCE(delay_us <= :d30, 0) AS by_30d
    FROM cases
), groups AS (
    SELECT 'overall' AS bucket, '' AS label, COUNT(*) AS requests,
           SUM(by_7d) AS closed_7d, SUM(by_30d) AS closed_30d
    FROM flags
    UNION ALL
    SELECT 'months', month, COUNT(*), SUM(by_7d), SUM(by_30d)
    FROM flags GROUP BY month
    UNION ALL
    SELECT 'types', request_type, COUNT(*), SUM(by_7d), SUM(by_30d)
    FROM flags GROUP BY request_type HAVING COUNT(*) >= :floor
)
SELECT bucket, label, requests, closed_7d, requests - closed_7d AS past_7d, closed_30d
FROM groups
ORDER BY bucket, CASE WHEN bucket = 'types' THEN past_7d ELSE 0 END DESC, label;
