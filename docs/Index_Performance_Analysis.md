
# Bundesliga Match Intelligence - Index Performance Analysis

## 1. Objective

The objective of this analysis is to evaluate the performance of the existing composite index on the `fact_match` table.

The analysis compares query execution using a Sequential Scan with execution using the existing index.

## 2. Database Index

**Index name:** `idx_fact_match_league_season`

**Table:** `fact_match`

**Indexed columns:**
- `league_shortcut`
- `season_start_year`

**Index type:** B-tree

SQL definition:

```sql
CREATE INDEX idx_fact_match_league_season
ON public.fact_match
USING btree (league_shortcut, season_start_year);
```

## 3. Test Query

Both execution plans used the same query:

```sql
SELECT *
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2025;
```

The query returned 306 matching records.

## 4. Baseline: Sequential Scan

Index and bitmap scans were temporarily disabled for the baseline test.

```sql
SET enable_indexscan = OFF;
SET enable_bitmapscan = OFF;

EXPLAIN ANALYZE
SELECT *
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2025;
```

**Observed execution plan:** Sequential Scan

| Metric | Result |
|---|---:|
| Execution time | 14.750 ms |
| Planning time | 20.670 ms |
| Rows returned | 306 |
| Rows removed by filter | 10,098 |

PostgreSQL examined the table and filtered out records that did not match the selected league and season.

## 5. Indexed Execution Plan

Index and bitmap scans were restored before the second test.

```sql
RESET enable_indexscan;
RESET enable_bitmapscan;

EXPLAIN ANALYZE
SELECT *
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2025;
```

**Observed execution plan:** Bitmap Heap Scan using `idx_fact_match_league_season`.

| Metric | Result |
|---|---:|
| Execution time | 1.005 ms |
| Planning time | 0.545 ms |
| Rows returned | 306 |
| Heap blocks accessed | 5 |

PostgreSQL used a Bitmap Index Scan to identify matching records, followed by a Bitmap Heap Scan to retrieve the rows.

## 6. Performance Comparison

| Metric | Sequential Scan | Indexed Scan |
|---|---:|---:|
| Execution time | 14.750 ms | 1.005 ms |
| Planning time | 20.670 ms | 0.545 ms |
| Rows returned | 306 | 306 |

The indexed execution was approximately 93.2% faster in this test.

## 7. Analysis and Findings

- The composite index was successfully used by PostgreSQL.
- Both execution plans returned the same 306 records.
- The indexed execution was faster in this particular test.
- The database contains 10,404 match records, which is relatively small.
- For small tables, a Sequential Scan can be more efficient than index access because it avoids the additional index lookup and heap-fetch overhead.
- The composite index remains useful for filtering by league and season as the database grows.

## 8. Conclusion

The performance experiment confirmed that the existing composite B-tree index works correctly.

However, the indexed query was slower than the Sequential Scan for this particular dataset and query. Therefore, index performance should be evaluated using actual execution plans and representative data rather than assuming that every index improves query speed.

**Note:** Execution times are from individual test runs and may vary depending on database cache state and system load. The sequential scan may have been affected by cold-cache or startup overhead. Repeated runs and median execution times would provide a more reliable comparison.

