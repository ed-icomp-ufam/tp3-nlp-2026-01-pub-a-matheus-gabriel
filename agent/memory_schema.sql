PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS students (
    user_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES students(user_id) ON DELETE CASCADE,
    active_server TEXT,
    discipline TEXT,
    corpus_hash TEXT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    message_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    skill TEXT,
    content TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS topic_mastery (
    user_id TEXT NOT NULL REFERENCES students(user_id) ON DELETE CASCADE,
    discipline TEXT NOT NULL DEFAULT '',
    topic TEXT NOT NULL,
    mastery_level TEXT NOT NULL DEFAULT 'unknown'
        CHECK (mastery_level IN ('unknown', 'low', 'medium', 'high')),
    evidence TEXT,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, discipline, topic)
);

CREATE TABLE IF NOT EXISTS frequent_doubts (
    user_id TEXT NOT NULL REFERENCES students(user_id) ON DELETE CASCADE,
    discipline TEXT NOT NULL DEFAULT '',
    topic TEXT NOT NULL,
    doubt_summary TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 1 CHECK (count >= 1),
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, discipline, topic, doubt_summary)
);

CREATE TABLE IF NOT EXISTS answer_sources (
    answer_source_id TEXT PRIMARY KEY,
    answer_message_id TEXT NOT NULL REFERENCES messages(message_id) ON DELETE CASCADE,
    source_id TEXT NOT NULL,
    chunk_id TEXT NOT NULL,
    source_url TEXT,
    corpus_hash TEXT,
    evaluator_score REAL,
    topic TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS review_state (
    session_id TEXT PRIMARY KEY REFERENCES sessions(session_id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES students(user_id) ON DELETE CASCADE,
    topic TEXT NOT NULL,
    question TEXT NOT NULL,
    evidence_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'completed', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_session_created
    ON messages(session_id, created_at);

CREATE INDEX IF NOT EXISTS idx_topic_mastery_user
    ON topic_mastery(user_id, discipline, topic);

CREATE INDEX IF NOT EXISTS idx_frequent_doubts_user
    ON frequent_doubts(user_id, discipline, topic);

CREATE INDEX IF NOT EXISTS idx_review_state_user_status
    ON review_state(user_id, status, updated_at);
