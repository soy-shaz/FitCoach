PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workouts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    day_label TEXT NOT NULL DEFAULT 'Día 1',
    goal TEXT NOT NULL DEFAULT 'Personalizado',
    muscle TEXT NOT NULL DEFAULT '',
    equipment TEXT NOT NULL DEFAULT '',
    duration_minutes INTEGER NOT NULL DEFAULT 45,
    cycle TEXT NOT NULL DEFAULT 'Normal',
    source TEXT NOT NULL CHECK (source IN ('manual', 'api')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS workout_exercises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workout_id INTEGER NOT NULL,
    external_id TEXT,
    name TEXT NOT NULL,
    muscles TEXT NOT NULL DEFAULT '',
    equipment TEXT NOT NULL DEFAULT '',
    sets INTEGER NOT NULL DEFAULT 3,
    repetitions TEXT NOT NULL DEFAULT '10-12',
    rest_seconds INTEGER NOT NULL DEFAULT 60,
    position INTEGER NOT NULL,
    FOREIGN KEY (workout_id) REFERENCES workouts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS training_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    workout_id INTEGER,
    workout_name TEXT NOT NULL,
    training_date TEXT NOT NULL,
    exercise_name TEXT NOT NULL,
    weight_kg REAL NOT NULL CHECK (weight_kg >= 0),
    repetitions INTEGER NOT NULL CHECK (repetitions > 0),
    duration_minutes INTEGER NOT NULL DEFAULT 0 CHECK (duration_minutes >= 0),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (workout_id) REFERENCES workouts(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_workouts_user ON workouts(user_id);
CREATE INDEX IF NOT EXISTS idx_training_logs_user_date ON training_logs(user_id, training_date);
CREATE INDEX IF NOT EXISTS idx_training_logs_exercise ON training_logs(user_id, exercise_name);
