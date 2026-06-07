-- ============================================================
-- ABTestLab Platform — MySQL Database Init Script
-- Run this in Navicat (or any MySQL client) to create the DB
-- and tables before starting the backend.
-- ============================================================

CREATE DATABASE IF NOT EXISTS abtest_platform
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE abtest_platform;

-- Experiment table
CREATE TABLE IF NOT EXISTS experiments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL UNIQUE,
  name VARCHAR(80) NOT NULL,
  description TEXT,
  sample_size INT DEFAULT 10000,
  control_ratio FLOAT DEFAULT 0.5,
  treatment_ratio FLOAT DEFAULT 0.5,
  primary_metric VARCHAR(30) DEFAULT 'ctr',
  guardrail_metric VARCHAR(30) DEFAULT 'leave_10s_rate',
  baseline_ctr FLOAT DEFAULT 0.10,
  treatment_ctr_lift FLOAT DEFAULT 0.10,
  baseline_cvr FLOAT DEFAULT 0.06,
  treatment_cvr_lift FLOAT DEFAULT 0.05,
  baseline_duration FLOAT DEFAULT 35.0,
  treatment_duration_lift FLOAT DEFAULT 0.05,
  enable_srm_bug TINYINT(1) DEFAULT 0,
  enable_segment_effect TINYINT(1) DEFAULT 1,
  status VARCHAR(20) DEFAULT 'created',
  result JSON DEFAULT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_experiment_id (experiment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Assignment log table
CREATE TABLE IF NOT EXISTS assignment_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL,
  user_id VARCHAR(100) NOT NULL,
  group_name VARCHAR(20) NOT NULL,
  bucket_hash INT NOT NULL,
  assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_exp_user (experiment_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Event records table
CREATE TABLE IF NOT EXISTS event_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL,
  user_id VARCHAR(100) NOT NULL,
  group_name VARCHAR(20) NOT NULL,
  gender VARCHAR(10),
  device VARCHAR(20),
  active_level VARCHAR(20),
  is_new_user TINYINT(1) DEFAULT 0,
  clicked TINYINT(1) DEFAULT 0,
  ordered TINYINT(1) DEFAULT 0,
  duration FLOAT DEFAULT 0,
  leave_10s TINYINT(1) DEFAULT 0,
  revenue FLOAT DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_exp_group (experiment_id, group_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
