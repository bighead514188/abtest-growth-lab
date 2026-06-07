-- ============================================================
-- ABTestLab Platform — MySQL Database Schema Update
-- Adds support for AA experiments, time-slice playback,
-- multi-experiment orthogonal layering, multiple hash algorithms
-- ============================================================

USE abtest_platform;

-- Update experiments table with new columns
ALTER TABLE experiments
  ADD COLUMN IF NOT EXISTS start_date DATETIME DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS end_date DATETIME DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS schedule_interval VARCHAR(20) DEFAULT '1d',
  ADD COLUMN IF NOT EXISTS experiment_type VARCHAR(10) DEFAULT 'AB',
  ADD COLUMN IF NOT EXISTS split_method VARCHAR(20) DEFAULT 'single_layer',
  ADD COLUMN IF NOT EXISTS hash_algorithm VARCHAR(20) DEFAULT 'md5',
  ADD COLUMN IF NOT EXISTS layer_id VARCHAR(20) DEFAULT NULL;

-- AA experiment logs table
CREATE TABLE IF NOT EXISTS aa_experiment_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL,
  run_id INT DEFAULT 0,
  user_id VARCHAR(100) NOT NULL,
  group_name VARCHAR(20) NOT NULL,
  clicked TINYINT(1) DEFAULT 0,
  ordered TINYINT(1) DEFAULT 0,
  duration FLOAT DEFAULT 0,
  leave_10s TINYINT(1) DEFAULT 0,
  revenue FLOAT DEFAULT 0,
  p_value FLOAT DEFAULT NULL,
  is_false_positive TINYINT(1) DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_aa_exp_run (experiment_id, run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Trigger analysis records
CREATE TABLE IF NOT EXISTS trigger_analysis (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL,
  analysis_type VARCHAR(30) DEFAULT 'metric_drop',
  metric_name VARCHAR(30) DEFAULT NULL,
  segment_key VARCHAR(30) DEFAULT NULL,
  segment_value VARCHAR(50) DEFAULT NULL,
  impact FLOAT DEFAULT 0,
  detail JSON DEFAULT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_ta_exp (experiment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Daily metrics table (time-slice trend)
CREATE TABLE IF NOT EXISTS daily_metrics (
  id INT AUTO_INCREMENT PRIMARY KEY,
  experiment_id VARCHAR(20) NOT NULL,
  day INT NOT NULL,
  group_name VARCHAR(20) NOT NULL,
  users INT DEFAULT 0,
  clicks INT DEFAULT 0,
  orders INT DEFAULT 0,
  leave_10s INT DEFAULT 0,
  revenue FLOAT DEFAULT 0,
  ctr FLOAT DEFAULT 0,
  cvr FLOAT DEFAULT 0,
  total_cvr FLOAT DEFAULT 0,
  leave_10s_rate FLOAT DEFAULT 0,
  avg_duration FLOAT DEFAULT 0,
  arpu FLOAT DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_dm_exp_day (experiment_id, day)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
