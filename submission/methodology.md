# Analytical and Engineering Methodology

The fixed-seed generator creates 100,000 records across 24+ months. Bronze preserves raw CSV inputs and metadata. Silver removes duplicates, parses dates and numbers, removes invalid values and validates reference keys. Gold joins dimensions and creates monthly, artist, territory, platform and executive aggregates.

Exploratory analysis covers descriptive statistics, distributions, trend, concentration, variance and segmentation. SQL uses joins, CTEs, windows, ranking, CASE, subqueries and date analysis. Reconciliation compares reported revenue with a simulated contractual estimate.

The forecasting baseline uses linear time trend and residual prediction intervals. Isolation Forest detects monthly multi-feature anomalies. A Random Forest classifier demonstrates artist performance classification. Findings are not causal claims.
