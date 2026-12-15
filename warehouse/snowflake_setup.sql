-- Snowflake setup for the Job Market Intelligence Platform
-- Safe to re-run: every statement is idempotent (IF NOT EXISTS)

-- 1. Compute: smallest warehouse, auto-suspends after 60s idle
CREATE WAREHOUSE IF NOT EXISTS JOB_MARKET_WH
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

-- 2. Storage: database + one schema per medallion layer
CREATE DATABASE IF NOT EXISTS JOB_MARKET;
CREATE SCHEMA IF NOT EXISTS JOB_MARKET.BRONZE;
CREATE SCHEMA IF NOT EXISTS JOB_MARKET.SILVER;
CREATE SCHEMA IF NOT EXISTS JOB_MARKET.GOLD;

-- 3. Session context: use our own warehouse and database
USE WAREHOUSE JOB_MARKET_WH;
USE DATABASE JOB_MARKET;

-- 4. Check
SHOW SCHEMAS IN DATABASE JOB_MARKET;