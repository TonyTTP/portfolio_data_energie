PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ml_experiments (
    experiment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_name TEXT NOT NULL UNIQUE,
    description TEXT,
    creation_date TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ml_runs (
    run_id TEXT PRIMARY KEY,
    experiment_id INTEGER NOT NULL,
    run_name TEXT,
    model_name TEXT,
    model_version TEXT,
    status TEXT NOT NULL DEFAULT 'RUNNING',
    start_time TEXT DEFAULT CURRENT_TIMESTAMP,
    end_time TEXT,
    FOREIGN KEY (experiment_id)
        REFERENCES ml_experiments(experiment_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ml_params (
    param_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    param_name TEXT NOT NULL,
    param_value TEXT,
    FOREIGN KEY (run_id)
        REFERENCES ml_runs(run_id)
        ON DELETE CASCADE,
    UNIQUE (run_id, param_name)
);

CREATE TABLE IF NOT EXISTS ml_metrics (
    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    step INTEGER DEFAULT 0,
    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id)
        REFERENCES ml_runs(run_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ml_artifacts (
    artifact_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    artifact_name TEXT NOT NULL,
    artifact_path TEXT,
    artifact_type TEXT,
    creation_date TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id)
        REFERENCES ml_runs(run_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_ml_runs_experiment
ON ml_runs(experiment_id);

CREATE INDEX IF NOT EXISTS idx_ml_runs_start_time
ON ml_runs(start_time);

CREATE INDEX IF NOT EXISTS idx_ml_params_run
ON ml_params(run_id);

CREATE INDEX IF NOT EXISTS idx_ml_metrics_run
ON ml_metrics(run_id);

CREATE INDEX IF NOT EXISTS idx_ml_metrics_name
ON ml_metrics(metric_name);

CREATE INDEX IF NOT EXISTS idx_ml_artifacts_run
ON ml_artifacts(run_id);
