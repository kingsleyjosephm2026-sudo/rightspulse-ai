-- RightsPulse AI: 50 business analytical queries
-- 1. Executive revenue
SELECT SUM(reported_revenue) AS total_revenue FROM streaming_transactions;
-- 2. Total streams
SELECT SUM(streams) AS total_streams FROM streaming_transactions;
-- 3. Revenue and streams by month
SELECT substr(transaction_date,1,7) month,SUM(reported_revenue) revenue,SUM(streams) streams FROM streaming_transactions GROUP BY month ORDER BY month;
-- 4. Revenue and streams by quarter
SELECT substr(transaction_date,1,4)||'-Q'||((CAST(substr(transaction_date,6,2) AS INTEGER)-1)/3+1) quarter,SUM(reported_revenue) revenue FROM streaming_transactions GROUP BY quarter;
-- 5. Top artists
SELECT t.artist_name,SUM(g.reported_revenue) revenue FROM gold_enriched_transactions g JOIN tracks k ON k.track_id=g.track_id JOIN artists t ON t.artist_id=k.artist_id GROUP BY t.artist_name ORDER BY revenue DESC;
-- 6. Bottom artists
SELECT * FROM gold_artist_performance ORDER BY revenue ASC;
-- 7. Artist revenue concentration
SELECT artist_name,revenue,ROUND(100.0*revenue/(SELECT SUM(revenue) FROM gold_artist_performance),2) revenue_share_pct FROM gold_artist_performance ORDER BY revenue DESC;
-- 8. Top albums
SELECT album_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY album_name ORDER BY revenue DESC;
-- 9. Bottom albums
SELECT album_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY album_name ORDER BY revenue ASC;
-- 10. Top tracks
SELECT track_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY track_name ORDER BY revenue DESC LIMIT 20;
-- 11. Platform revenue
SELECT platform_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY platform_name;
-- 12. Platform estimated royalties
SELECT platform_name,SUM(estimated_royalty) estimated_royalty FROM gold_enriched_transactions GROUP BY platform_name;
-- 13. Territory revenue
SELECT territory_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY territory_name;
-- 14. Territory streams
SELECT territory_name,SUM(streams) streams FROM gold_enriched_transactions GROUP BY territory_name;
-- 15. Agreement profitability
SELECT agreement_name,SUM(reported_revenue) reported,SUM(estimated_royalty) estimated FROM gold_enriched_transactions GROUP BY agreement_name;
-- 16. Average revenue per stream
SELECT SUM(reported_revenue)/NULLIF(SUM(streams),0) avg_revenue_per_stream FROM streaming_transactions;
-- 17. Monthly revenue running total
SELECT month,revenue,SUM(revenue) OVER (ORDER BY month) running_revenue FROM gold_monthly_revenue;
-- 18. Month-over-month growth
SELECT month,revenue,LAG(revenue) OVER (ORDER BY month) prior_revenue,ROUND(100.0*(revenue-LAG(revenue) OVER (ORDER BY month))/NULLIF(LAG(revenue) OVER (ORDER BY month),0),2) mom_pct FROM gold_monthly_revenue;
-- 19. Year-over-year style annual comparison
SELECT substr(month,1,4) year,SUM(revenue) revenue FROM gold_monthly_revenue GROUP BY year ORDER BY year;
-- 20. Revenue rank by territory
SELECT territory_name,revenue,RANK() OVER (ORDER BY revenue DESC) territory_rank FROM gold_territory_performance;
-- 21. Revenue rank by artist
SELECT artist_name,revenue,RANK() OVER (ORDER BY revenue DESC) artist_rank FROM gold_artist_performance;
-- 22. Artist contribution share
WITH x AS (SELECT SUM(revenue) total FROM gold_artist_performance) SELECT artist_name,revenue,ROUND(100.0*revenue/x.total,2) share FROM gold_artist_performance,x ORDER BY revenue DESC;
-- 23. Platform contribution share
WITH x AS (SELECT SUM(revenue) total FROM gold_platform_performance) SELECT platform_name,revenue,ROUND(100.0*revenue/x.total,2) share FROM gold_platform_performance,x;
-- 24. Highest and lowest month
SELECT * FROM gold_monthly_revenue WHERE revenue=(SELECT MAX(revenue) FROM gold_monthly_revenue) OR revenue=(SELECT MIN(revenue) FROM gold_monthly_revenue);
-- 25. Revenue variance
SELECT AVG(revenue) mean_revenue,MIN(revenue) min_revenue,MAX(revenue) max_revenue,MAX(revenue)-MIN(revenue) range_revenue FROM gold_monthly_revenue;
-- 26. Artist median revenue
WITH sorted AS (SELECT revenue,ROW_NUMBER() OVER (ORDER BY revenue) rn,COUNT(*) OVER () cnt FROM gold_artist_performance) SELECT AVG(revenue) median_revenue FROM sorted WHERE rn IN ((cnt+1)/2,(cnt+2)/2);
-- 27. Artist segmentation
SELECT artist_name,revenue,CASE WHEN revenue>= (SELECT AVG(revenue) FROM gold_artist_performance) THEN 'Core' ELSE 'Develop' END segment FROM gold_artist_performance;
-- 28. Territory segmentation
SELECT territory_name,revenue,CASE WHEN revenue>=1000 THEN 'Priority' WHEN revenue>=500 THEN 'Growth' ELSE 'Monitor' END segment FROM gold_territory_performance;
-- 29. Platform segmentation
SELECT platform_name,revenue,CASE WHEN revenue=(SELECT MAX(revenue) FROM gold_platform_performance) THEN 'Leader' ELSE 'Other' END segment FROM gold_platform_performance;
-- 30. Outlier revenue months
WITH stats AS (SELECT AVG(revenue) avg_r FROM gold_monthly_revenue) SELECT month,revenue FROM gold_monthly_revenue,stats WHERE ABS(revenue-avg_r)>avg_r*0.15;
-- 31. Recent 3-month revenue
SELECT SUM(revenue) revenue FROM (SELECT * FROM gold_monthly_revenue ORDER BY month DESC LIMIT 3);
-- 32. Revenue by artist and month
SELECT month,artist_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY month,artist_name;
-- 33. Revenue by territory and month
SELECT month,territory_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY month,territory_name;
-- 34. Revenue by platform and month
SELECT month,platform_name,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY month,platform_name;
-- 35. Quarterly artist ranking
SELECT quarter,artist_name,SUM(reported_revenue) revenue,RANK() OVER(PARTITION BY quarter ORDER BY SUM(reported_revenue) DESC) artist_rank FROM gold_enriched_transactions GROUP BY quarter,artist_name;
-- 36. Catalogue concentration
SELECT COUNT(*) albums,COUNT(DISTINCT artist_name) artists,SUM(reported_revenue) revenue FROM gold_enriched_transactions;
-- 37. Streaming activity by year
SELECT substr(transaction_date,1,4) year,SUM(streams) streams FROM streaming_transactions GROUP BY year;
-- 38. Average streams per transaction
SELECT AVG(streams) avg_streams FROM streaming_transactions;
-- 39. Active artists per month
SELECT month,COUNT(DISTINCT artist_name) active_artists FROM gold_enriched_transactions GROUP BY month;
-- 40. Active territories per month
SELECT month,COUNT(DISTINCT territory_name) active_territories FROM gold_enriched_transactions GROUP BY month;
-- 41. High-rate royalty calculations
SELECT transaction_id,streams,rate_per_stream,estimated_royalty FROM gold_enriched_transactions WHERE rate_per_stream>0.007;
-- 42. Reported versus estimated royalty
SELECT transaction_id,reported_revenue,estimated_royalty,reported_revenue-estimated_royalty variance FROM gold_enriched_transactions;
-- 43. Positive discrepancies
SELECT transaction_id,reported_revenue-estimated_royalty variance FROM gold_enriched_transactions WHERE reported_revenue>estimated_royalty*1.2;
-- 44. Negative discrepancies
SELECT transaction_id,estimated_royalty-reported_revenue variance FROM gold_enriched_transactions WHERE reported_revenue<estimated_royalty*0.8;
-- 45. Duplicate transaction check
SELECT transaction_id,COUNT(*) occurrences FROM streaming_transactions GROUP BY transaction_id HAVING COUNT(*)>1;
-- 46. Missing revenue check
SELECT COUNT(*) missing_revenue FROM streaming_transactions WHERE reported_revenue IS NULL OR reported_revenue<0;
-- 47. Missing stream check
SELECT COUNT(*) missing_streams FROM streaming_transactions WHERE streams IS NULL OR streams<=0;
-- 48. Currency check
SELECT currency,COUNT(*) records FROM streaming_transactions GROUP BY currency;
-- 49. Contract agreement count
SELECT agreement_name,COUNT(DISTINCT agreement_id) contracts FROM gold_enriched_transactions GROUP BY agreement_name;
-- 50. Top emerging territories
WITH monthly AS (SELECT territory_name,substr(month,1,7) month,SUM(reported_revenue) revenue FROM gold_enriched_transactions GROUP BY territory_name,month), growth AS (SELECT territory_name,revenue,LAG(revenue) OVER(PARTITION BY territory_name ORDER BY month) prior FROM monthly) SELECT territory_name,ROUND(100.0*(revenue-prior)/NULLIF(prior,0),2) growth_pct FROM growth WHERE prior IS NOT NULL ORDER BY growth_pct DESC LIMIT 10;
