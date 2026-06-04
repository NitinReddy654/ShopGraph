-- =============================================================
-- ShopGraph Source Database (MySQL)
-- E-commerce OLTP seed data for recommendation platform
-- Author: Nitin Reddy Bommidi
-- =============================================================

CREATE TABLE IF NOT EXISTS categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,
    parent_category_id INT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS brands (
    brand_id INT PRIMARY KEY AUTO_INCREMENT,
    brand_name VARCHAR(100) NOT NULL,
    country_of_origin VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    product_name VARCHAR(200) NOT NULL,
    category_id INT NOT NULL,
    brand_id INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(150) NOT NULL UNIQUE,
    first_name VARCHAR(80) NOT NULL,
    last_name VARCHAR(80) NOT NULL,
    customer_segment VARCHAR(50) DEFAULT 'Standard',
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    order_amount DECIMAL(10,2) NOT NULL,
    quantity INT DEFAULT 1,
    order_status VARCHAR(30) DEFAULT 'completed',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Seed categories
INSERT INTO categories (category_id, category_name, description) VALUES
(1, 'Electronics', 'Consumer electronics and gadgets'),
(2, 'Accessories', 'Device accessories and peripherals'),
(3, 'Home & Kitchen', 'Home appliances and kitchenware'),
(4, 'Fashion', 'Clothing and apparel'),
(5, 'Sports', 'Sports and fitness equipment')
ON DUPLICATE KEY UPDATE category_name=VALUES(category_name);

-- Seed brands
INSERT INTO brands (brand_id, brand_name, country_of_origin) VALUES
(1, 'TechNova', 'USA'),
(2, 'HomeCraft', 'Germany'),
(3, 'StyleLine', 'Italy'),
(4, 'ActivePeak', 'Japan'),
(5, 'SmartEdge', 'South Korea')
ON DUPLICATE KEY UPDATE brand_name=VALUES(brand_name);

-- Seed products
INSERT INTO products (product_id, product_name, category_id, brand_id, unit_price, description) VALUES
(101, 'Wireless Earbuds Pro', 1, 1, 79.99, 'Premium noise-cancelling earbuds'),
(102, 'USB-C Hub Adapter', 2, 5, 34.99, 'Multi-port USB-C hub'),
(103, 'Smart Coffee Maker', 3, 2, 129.99, 'WiFi-enabled coffee machine'),
(104, 'Running Shoes Elite', 5, 4, 119.99, 'Lightweight performance running shoes'),
(105, 'Leather Crossbody Bag', 4, 3, 89.99, 'Handcrafted Italian leather bag'),
(106, '4K Webcam', 1, 1, 99.99, 'Ultra HD streaming webcam'),
(107, 'Yoga Mat Premium', 5, 4, 49.99, 'Non-slip eco-friendly yoga mat'),
(108, 'Bluetooth Speaker', 1, 5, 59.99, 'Portable waterproof speaker'),
(109, 'Ceramic Cookware Set', 3, 2, 199.99, '10-piece non-stick cookware'),
(110, 'Silk Scarf Collection', 4, 3, 45.99, 'Hand-printed silk scarves'),
(111, 'Fitness Tracker Band', 1, 4, 69.99, 'Heart rate and sleep tracking'),
(112, 'Laptop Stand Ergonomic', 2, 5, 39.99, 'Adjustable aluminum laptop stand'),
(113, 'Trail Running Backpack', 5, 4, 74.99, 'Hydration-ready trail pack'),
(114, 'Smart LED Desk Lamp', 3, 2, 54.99, 'App-controlled dimmable lamp'),
(115, 'Denim Jacket Classic', 4, 3, 95.99, 'Vintage wash denim jacket')
ON DUPLICATE KEY UPDATE product_name=VALUES(product_name);

-- Seed customers
INSERT INTO customers (customer_id, email, first_name, last_name, customer_segment) VALUES
(1001, 'alice.chen@email.com', 'Alice', 'Chen', 'Premium'),
(1002, 'bob.martinez@email.com', 'Bob', 'Martinez', 'Standard'),
(1003, 'carol.williams@email.com', 'Carol', 'Williams', 'Premium'),
(1004, 'david.kim@email.com', 'David', 'Kim', 'Standard'),
(1005, 'emma.johnson@email.com', 'Emma', 'Johnson', 'VIP'),
(1006, 'frank.lee@email.com', 'Frank', 'Lee', 'Standard'),
(1007, 'grace.patel@email.com', 'Grace', 'Patel', 'Premium'),
(1008, 'henry.brown@email.com', 'Henry', 'Brown', 'Standard'),
(1009, 'iris.garcia@email.com', 'Iris', 'Garcia', 'VIP'),
(1010, 'jack.taylor@email.com', 'Jack', 'Taylor', 'Standard')
ON DUPLICATE KEY UPDATE email=VALUES(email);

-- Seed orders
INSERT INTO orders (order_id, customer_id, product_id, order_amount, quantity, order_date) VALUES
(5001, 1001, 101, 79.99, 1, '2025-01-15 10:30:00'),
(5002, 1001, 102, 34.99, 1, '2025-01-20 14:22:00'),
(5003, 1002, 104, 119.99, 1, '2025-02-03 09:15:00'),
(5004, 1003, 103, 129.99, 1, '2025-02-10 16:45:00'),
(5005, 1003, 109, 199.99, 1, '2025-02-12 11:00:00'),
(5006, 1004, 108, 59.99, 1, '2025-02-18 08:30:00'),
(5007, 1005, 105, 89.99, 1, '2025-03-01 13:20:00'),
(5008, 1005, 110, 45.99, 2, '2025-03-05 17:00:00'),
(5009, 1006, 107, 49.99, 1, '2025-03-10 10:10:00'),
(5010, 1007, 106, 99.99, 1, '2025-03-15 15:30:00'),
(5011, 1007, 111, 69.99, 1, '2025-03-18 12:00:00'),
(5012, 1008, 112, 39.99, 1, '2025-03-22 09:45:00'),
(5013, 1009, 113, 74.99, 1, '2025-04-01 14:00:00'),
(5014, 1009, 104, 119.99, 1, '2025-04-05 11:30:00'),
(5015, 1010, 114, 54.99, 1, '2025-04-10 16:15:00')
ON DUPLICATE KEY UPDATE order_amount=VALUES(order_amount);
