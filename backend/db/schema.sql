PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS hospitals (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL CHECK (tier IN ('affordable', 'government', 'private')),
    commission_rate REAL NOT NULL DEFAULT 0.0 CHECK (commission_rate >= 0 AND commission_rate <= 2),
    provider_id INTEGER REFERENCES providers(id),
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    address TEXT,
    phone TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS calls (
    call_id TEXT PRIMARY KEY,
    channel TEXT NOT NULL DEFAULT 'voice' CHECK (channel IN ('voice', 'web', 'demo')),
    patient_mobile TEXT,
    patient_phone TEXT,
    from_number TEXT,
    seat_confirmed TEXT CHECK (seat_confirmed IS NULL OR seat_confirmed IN ('yes', 'no')),
    language TEXT CHECK (language IS NULL OR language IN ('bn', 'hi', 'en')),
    symptoms TEXT,
    location_text TEXT,
    preferred_tier TEXT CHECK (
        preferred_tier IS NULL OR preferred_tier IN ('affordable', 'government', 'private')
    ),
    status TEXT NOT NULL DEFAULT 'received',
    voice_provider TEXT,
    tts_status TEXT,
    audio_cache_hit INTEGER CHECK (audio_cache_hit IS NULL OR audio_cache_hit IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS providers (
    id INTEGER PRIMARY KEY,
    facility_name TEXT NOT NULL,
    provider_kind TEXT NOT NULL CHECK (provider_kind IN ('hospital', 'doctor', 'nursing_home')),
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    facility_type TEXT NOT NULL CHECK (facility_type IN ('government', 'private')),
    tier TEXT NOT NULL CHECK (tier IN ('affordable', 'government', 'private')),
    commission_rate REAL NOT NULL CHECK (commission_rate >= 0 AND commission_rate <= 2),
    verification_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (
        (facility_type = 'government' AND commission_rate = 0.0 AND tier = 'government')
        OR
        (facility_type = 'private' AND commission_rate BETWEEN 1.0 AND 2.0
            AND tier IN ('affordable', 'private'))
    )
);

CREATE TABLE IF NOT EXISTS provider_audit_logs (
    id INTEGER PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    admin_username TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('registered', 'approved', 'rejected', 'tier_updated')),
    old_tier TEXT,
    new_tier TEXT,
    old_status TEXT,
    new_status TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS call_hospital_matches (
    call_id TEXT NOT NULL REFERENCES calls(call_id) ON DELETE CASCADE,
    hospital_id INTEGER NOT NULL REFERENCES hospitals(id),
    priority INTEGER NOT NULL CHECK (priority > 0),
    distance_km REAL CHECK (distance_km IS NULL OR distance_km >= 0),
    PRIMARY KEY (call_id, hospital_id),
    UNIQUE (call_id, priority)
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    call_id TEXT NOT NULL UNIQUE REFERENCES calls(call_id) ON DELETE CASCADE,
    channel TEXT NOT NULL DEFAULT 'voice' CHECK (channel IN ('voice', 'web', 'demo', 'web_direct', 'tollfree_forwarded', 'web_call_request')),
    patient_name TEXT,
    patient_phone TEXT NOT NULL,
    urgency_level TEXT,
    language TEXT NOT NULL CHECK (language IN ('bn', 'hi', 'en')),
    symptoms TEXT NOT NULL DEFAULT '',
    location_text TEXT NOT NULL,
    preferred_tier TEXT CHECK (
        preferred_tier IS NULL OR preferred_tier IN ('affordable', 'government', 'private')
    ),
    status TEXT NOT NULL DEFAULT 'offered'
        CHECK (status IN ('offered', 'claimed', 'exhausted')),
    active_hospital_id INTEGER REFERENCES hospitals(id),
    expires_at TEXT,
    request_status TEXT CHECK (request_status IS NULL OR request_status IN ('pending_claim', 'claimed', 'passed', 'expired', 'completed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS booking_candidates (
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    hospital_id INTEGER NOT NULL REFERENCES hospitals(id),
    position INTEGER NOT NULL CHECK (position > 0),
    distance_km REAL NOT NULL CHECK (distance_km >= 0),
    status TEXT NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'offered', 'claimed', 'passed')),
    completed_at TEXT,
    PRIMARY KEY (booking_id, hospital_id),
    UNIQUE (booking_id, position)
);

CREATE TABLE IF NOT EXISTS voice_agent_sessions (
    session_id TEXT PRIMARY KEY,
    language TEXT NOT NULL CHECK (language IN ('bn', 'hi', 'en')),
    fields_json TEXT NOT NULL DEFAULT '{}',
    awaiting_field TEXT,
    conversation_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS voice_handoff_events (
    event_id TEXT PRIMARY KEY,
    call_sid TEXT NOT NULL,
    event_type TEXT NOT NULL,
    booking_id INTEGER REFERENCES bookings(id),
    processing_status TEXT NOT NULL DEFAULT 'received'
        CHECK (processing_status IN ('received', 'processed')),
    callback_summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_voice_handoff_call_sid
    ON voice_handoff_events(call_sid, created_at);

CREATE INDEX IF NOT EXISTS idx_hospitals_active_tier
    ON hospitals(is_active, tier);

CREATE INDEX IF NOT EXISTS idx_providers_verification_status
    ON providers(verification_status);

CREATE INDEX IF NOT EXISTS idx_provider_audit_logs_provider
    ON provider_audit_logs(provider_id, created_at);

CREATE INDEX IF NOT EXISTS idx_booking_candidates_offer
    ON booking_candidates(hospital_id, status, booking_id);
