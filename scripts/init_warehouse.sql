-- =============================================================
-- ShopGraph Data Warehouse - Star Schema (PostgreSQL)
-- Real-time e-commerce recommendation & ranking platform
-- Author: Nitin Reddy Bommidi
-- =============================================================

-- Staging table for raw clickstream events
CREATE TABLE IF NOT EXISTS stg_interactions (
    event_id VARCHAR(64) PRIMARY KEY,
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    session_id VARCHAR(64),
    event_type VARCHAR(30) NOT NULL,
    search_query VARCHAR(255),
    event_timestamp TIMESTAMP NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================
-- DIMENSION TABLES
-- =============================================================

CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id INT UNIQUE NOT NULL,
    email VARCHAR(150),
    first_name VARCHAR(80),
    last_name VARCHAR(80),
    customer_segment VARCHAR(50) DEFAULT 'Standard',
    registration_date TIMESTAMP,
    effective_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    effective_to TIMESTAMP DEFAULT '9999-12-31',
    is_current BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id INT UNIQUE NOT NULL,
    product_name VARCHAR(200),
    category_key INT,
    brand_key INT,
    unit_price DECIMAL(10,2),
    is_active BOOLEAN DEFAULT TRUE,
    effective_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_category (
    category_key SERIAL PRIMARY KEY,
    category_id INT UNIQUE NOT NULL,
    category_name VARCHAR(100) NOT NULL,
    parent_category_id INT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS dim_brand (
    brand_key SERIAL PRIMARY KEY,
    brand_id INT UNIQUE NOT NULL,
    brand_name VARCHAR(100) NOT NULL,
    country_of_origin VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day_of_week INT,
    day_name VARCHAR(10),
    day_of_month INT,
    day_of_year INT,
    week_of_year INT,
    month_num INT,
    month_name VARCHAR(10),
    quarter INT,
    year INT,
    is_weekend BOOLEAN,
    is_holiday BOOLEAN DEFAULT FALSE
);

-- =============================================================
-- FACT TABLES
-- =============================================================

CREATE TABLE IF NOT EXISTS fct_interactions (
    interaction_key BIGSERIAL PRIMARY KEY,
    customer_key INT REFERENCES dim_customer(customer_key),
    product_key INT REFERENCES dim_product(product_key),
    date_key INT REFERENCES dim_date(date_key),
    event_id VARCHAR(64) UNIQUE NOT NULL,
    event_type VARCHAR(30) NOT NULL,
    interaction_weight INT DEFAULT 1,
    session_id VARCHAR(64),
    search_query VARCHAR(255),
    event_timestamp TIMESTAMP NOT NULL,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fct_orders (
    order_key BIGSERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    customer_key INT REFERENCES dim_customer(customer_key),
    product_key INT REFERENCES dim_product(product_key),
    date_key INT REFERENCES dim_date(date_key),
    order_amount DECIMAL(10,2) NOT NULL,
    quantity INT DEFAULT 1,
    order_status VARCHAR(30),
    order_timestamp TIMESTAMP NOT NULL,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fct_recommendations (
    recommendation_key BIGSERIAL PRIMARY KEY,
    customer_key INT REFERENCES dim_customer(customer_key),
    product_key INT REFERENCES dim_product(product_key),
    date_key INT REFERENCES dim_date(date_key),
    recommendation_score DECIMAL(8,6) NOT NULL,
    recommendation_rank INT NOT NULL,
    model_version VARCHAR(50),
    model_type VARCHAR(50) DEFAULT 'collaborative_filtering',
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fct_rankings (
    ranking_key BIGSERIAL PRIMARY KEY,
    product_key INT REFERENCES dim_product(product_key),
    category_key INT REFERENCES dim_category(category_key),
    date_key INT REFERENCES dim_date(date_key),
    ranking_score DECIMAL(8,6) NOT NULL,
    ranking_position INT NOT NULL,
    popularity_score DECIMAL(8,6),
    affinity_score DECIMAL(8,6),
    recency_score DECIMAL(8,6),
    model_version VARCHAR(50),
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================
-- ANALYTICS MARTS
-- =============================================================

CREATE TABLE IF NOT EXISTS mart_recommendation_quality (
    quality_key SERIAL PRIMARY KEY,
    evaluation_date DATE NOT NULL,
    model_version VARCHAR(50),
    recall_at_5 DECIMAL(8,6),
    recall_at_10 DECIMAL(8,6),
    precision_at_5 DECIMAL(8,6),
    precision_at_10 DECIMAL(8,6),
    map_score DECIMAL(8,6),
    ndcg_at_10 DECIMAL(8,6),
    coverage DECIMAL(8,6),
    diversity DECIMAL(8,6),
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mart_customer_preferences (
    preference_key SERIAL PRIMARY KEY,
    customer_key INT REFERENCES dim_customer(customer_key),
    preferred_category VARCHAR(100),
    preferred_brand VARCHAR(100),
    purchase_frequency DECIMAL(8,4),
    avg_order_value DECIMAL(10,2),
    engagement_score DECIMAL(8,6),
    recency_days INT,
    top_product_affinity DECIMAL(8,6),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mart_product_affinity (
    affinity_key SERIAL PRIMARY KEY,
    product_key_a INT REFERENCES dim_product(product_key),
    product_key_b INT REFERENCES dim_product(product_key),
    co_occurrence_count INT DEFAULT 0,
    affinity_score DECIMAL(8,6) NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(product_key_a, product_key_b)
);

CREATE TABLE IF NOT EXISTS mart_recommendation_opportunities (
    opportunity_key SERIAL PRIMARY KEY,
    customer_segment VARCHAR(50),
    opportunity_category VARCHAR(100) NOT NULL,
    opportunity_type VARCHAR(50) NOT NULL,
    priority VARCHAR(20) DEFAULT 'medium',
    explanation TEXT,
    estimated_revenue_impact DECIMAL(12,2),
    target_product_count INT,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================
-- POPULATE dim_date (2024-2027)
-- =============================================================

INSERT INTO dim_date (date_key, full_date, day_of_week, day_name, day_of_month, day_of_year, week_of_year, month_num, month_name, quarter, year, is_weekend)
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INT AS date_key,
    d AS full_date,
    EXTRACT(DOW FROM d)::INT AS day_of_week,
    TO_CHAR(d, 'Day') AS day_name,
    EXTRACT(DAY FROM d)::INT AS day_of_month,
    EXTRACT(DOY FROM d)::INT AS day_of_year,
    EXTRACT(WEEK FROM d)::INT AS week_of_year,
    EXTRACT(MONTH FROM d)::INT AS month_num,
    TO_CHAR(d, 'Month') AS month_name,
    EXTRACT(QUARTER FROM d)::INT AS quarter,
    EXTRACT(YEAR FROM d)::INT AS year,
    EXTRACT(DOW FROM d) IN (0, 6) AS is_weekend
FROM generate_series('2024-01-01'::date, '2027-12-31'::date, '1 day'::interval) AS d
ON CONFLICT (date_key) DO NOTHING;

-- =============================================================
-- INDEXES
-- =============================================================

CREATE INDEX IF NOT EXISTS idx_stg_interactions_customer ON stg_interactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_stg_interactions_product ON stg_interactions(product_id);
CREATE INDEX IF NOT EXISTS idx_stg_interactions_type ON stg_interactions(event_type);
CREATE INDEX IF NOT EXISTS idx_fct_interactions_customer ON fct_interactions(customer_key);
CREATE INDEX IF NOT EXISTS idx_fct_interactions_product ON fct_interactions(product_key);
CREATE INDEX IF NOT EXISTS idx_fct_interactions_date ON fct_interactions(date_key);
CREATE INDEX IF NOT EXISTS idx_fct_orders_customer ON fct_orders(customer_key);
CREATE INDEX IF NOT EXISTS idx_fct_recommendations_customer ON fct_recommendations(customer_key);
CREATE INDEX IF NOT EXISTS idx_fct_recommendations_score ON fct_recommendations(recommendation_score DESC);
CREATE INDEX IF NOT EXISTS idx_fct_rankings_category ON fct_rankings(category_key, ranking_position);
CREATE INDEX IF NOT EXISTS idx_mart_preferences_customer ON mart_customer_preferences(customer_key);
CREATE INDEX IF NOT EXISTS idx_mart_affinity_products ON mart_product_affinity(product_key_a, product_key_b);
