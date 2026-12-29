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

-- 5. Bronze layer objects: file format, stage, raw table
-- How Snowflake should read our files: JSON (one object per line)
CREATE FILE FORMAT IF NOT EXISTS BRONZE.JSON_FORMAT
  TYPE = JSON;

-- Internal stage: Snowflake's "loading dock" for uploaded files
CREATE STAGE IF NOT EXISTS BRONZE.RAW_STAGE
  FILE_FORMAT = BRONZE.JSON_FORMAT;

-- Bronze table: one row per job, raw JSON + lineage columns
CREATE TABLE IF NOT EXISTS BRONZE.RAW_JOB_POSTINGS (
    source       STRING,
    company      STRING,
    ingest_date  DATE,
    file_name    STRING,
    raw          VARIANT,
    loaded_at    TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

SHOW TABLES IN SCHEMA BRONZE;

CREATE TABLE IF NOT EXISTS JOB_MARKET.BRONZE.JOB_ENRICHMENT (
    job_key      STRING,
    skills       VARIANT,
    model        STRING,
    enriched_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);