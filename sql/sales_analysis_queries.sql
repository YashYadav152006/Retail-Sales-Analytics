-- ============================================================================
-- sales_analysis_queries.sql
-- Universal Business Intelligence SQL Queries for Retail Sales Insights (SQLite)
-- Works across any date range, any regions/categories, and optional Profit/Discount.
-- ============================================================================

-- QUERY 1: Total Revenue, Total Profit, and Overall Profit Margin
SELECT
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND((SUM(profit) * 100.0) / SUM(sales), 2) AS profit_margin_pct,
    SUM(quantity) AS total_quantity_sold
FROM order_items;


-- QUERY 2: Total Orders and Line Items Summary
SELECT
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(oi.item_id) AS total_line_items,
    ROUND(COUNT(oi.item_id) * 1.0 / COUNT(DISTINCT o.order_id), 2) AS avg_items_per_order,
    COUNT(DISTINCT o.customer_id) AS unique_customers
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id;


-- QUERY 3: Category-Wise Sales and Profitability
SELECT
    p.category,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;


-- QUERY 4: Product-Wise Sales (Above-Average Revenue Products via Dynamic HAVING Filter)
SELECT
    p.product_name,
    p.category,
    p.sub_category,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category, p.sub_category
HAVING SUM(oi.sales) >= (SELECT AVG(sales) * 10.0 FROM order_items)
ORDER BY total_revenue DESC;


-- QUERY 5: Region-Wise Sales and Profit Performance
SELECT
    l.region,
    COUNT(DISTINCT l.country) AS countries_served,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(SUM(oi.sales) * 100.0 / (SELECT SUM(sales) FROM order_items), 2) AS revenue_share_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN locations l ON o.location_id = l.location_id
GROUP BY l.region
ORDER BY total_revenue DESC;


-- QUERY 6: Monthly Sales Performance
SELECT
    strftime('%Y-%m', o.order_date) AS year_month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS monthly_revenue,
    ROUND(SUM(oi.profit), 2) AS monthly_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY strftime('%Y-%m', o.order_date)
ORDER BY year_month ASC;


-- QUERY 7: Top 10 Products by Revenue
SELECT
    p.product_name,
    p.category,
    p.sub_category,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category, p.sub_category
ORDER BY total_revenue DESC
LIMIT 10;


-- QUERY 8: Average Order Value (Overall and by Customer Segment)
WITH order_totals AS (
    SELECT
        o.order_id,
        c.segment,
        SUM(oi.sales) AS order_revenue,
        SUM(oi.profit) AS order_profit
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY o.order_id, c.segment
)
SELECT
    segment,
    COUNT(order_id) AS total_orders,
    ROUND(SUM(order_revenue), 2) AS total_revenue,
    ROUND(AVG(order_revenue), 2) AS avg_order_value,
    ROUND(AVG(order_profit), 2) AS avg_order_profit
FROM order_totals
GROUP BY segment
UNION ALL
SELECT
    'ALL SEGMENTS (OVERALL)' AS segment,
    COUNT(order_id) AS total_orders,
    ROUND(SUM(order_revenue), 2) AS total_revenue,
    ROUND(AVG(order_revenue), 2) AS avg_order_value,
    ROUND(AVG(order_profit), 2) AS avg_order_profit
FROM order_totals;


-- QUERY 9: Highest Revenue-Generating Category
SELECT
    p.category AS top_category,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(SUM(oi.sales) * 100.0 / (SELECT SUM(sales) FROM order_items), 2) AS revenue_share_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.category
ORDER BY total_revenue DESC
LIMIT 1;


-- QUERY 10: Sales Trends Over Time (Works Across Any Date Range)
SELECT
    strftime('%Y', o.order_date) AS order_year,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT o.customer_id) AS active_customers,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS yearly_revenue,
    ROUND(SUM(oi.profit), 2) AS yearly_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    SUM(CASE WHEN oi.discount > 0.20 THEN 1 ELSE 0 END) AS high_discount_items,
    SUM(CASE WHEN oi.profit < 0 THEN 1 ELSE 0 END) AS loss_making_items
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_date IS NOT NULL
GROUP BY strftime('%Y', o.order_date)
ORDER BY order_year ASC;
