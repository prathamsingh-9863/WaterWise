CREATE DATABASE IF NOT EXISTS waterwise_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE waterwise_db;

CREATE TABLE IF NOT EXISTS usage_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  usage_date DATE NOT NULL,
  category VARCHAR(50) NOT NULL,
  usage_litres DECIMAL(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS wastage_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  wastage_date DATE NOT NULL,
  reason VARCHAR(80) NOT NULL,
  wastage_litres DECIMAL(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_targets (
  id INT AUTO_INCREMENT PRIMARY KEY,
  target_litres DECIMAL(10,2) NOT NULL
);
