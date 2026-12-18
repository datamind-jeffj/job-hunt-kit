-- job-hunt-kit normalized schema
-- SQLite, written so the tables mirror cleanly to PostgreSQL:
--   * timestamps are ISO-8601 TEXT (timestamptz on Postgres)
--   * booleans are INTEGER 0/1 with CHECK constraints
--   * identifiers are quoted in sync batches
-- Views use a few SQLite date functions (strftime, date, julianday).
-- Postgres ports replace those expressions; the tables themselves stay ANSI.

PRAGMA foreign_keys = ON;

CREATE TABLE companies (
    company_id            INTEGER PRIMARY KEY,
    name                  TEXT NOT NULL UNIQUE,
    industry              TEXT,
    size                  TEXT,
    hq                    TEXT,
    website               TEXT,
    pmf_score             REAL,
    potential_score       REAL,
    credibility_score     REAL,
    composite_score       REAL,
    red_flags             TEXT,
    careers_url           TEXT,
    ats_board_type        TEXT,
    is_target             INTEGER NOT NULL DEFAULT 0 CHECK (is_target IN (0, 1)),
    program_notes         TEXT,
    profile_match_score   REAL,
    is_local              INTEGER NOT NULL DEFAULT 0 CHECK (is_local IN (0, 1)),
    has_warm_contact      INTEGER NOT NULL DEFAULT 0 CHECK (has_warm_contact IN (0, 1)),
    target_tier           TEXT CHECK (target_tier IS NULL OR target_tier IN ('A', 'B', 'C')),
    last_careers_check_at TEXT
);

CREATE TABLE opportunities (
    opportunity_id      INTEGER PRIMARY KEY,
    company_id          INTEGER NOT NULL REFERENCES companies (company_id),
    title               TEXT NOT NULL,
    location            TEXT,
    work_mode           TEXT,
    comp_listed         TEXT,
    url                 TEXT UNIQUE,
    posted_date         TEXT,
    status              TEXT NOT NULL CHECK (status IN (
                            'discovered', 'applied', 'screen', 'interview', 'final',
                            'offer', 'rejected', 'ghosted', 'withdrawn'
                        )),
    status_updated_at   TEXT,
    skills_fit          INTEGER CHECK (skills_fit IS NULL OR skills_fit BETWEEN 1 AND 5),
    experience_fit      INTEGER CHECK (experience_fit IS NULL OR experience_fit BETWEEN 1 AND 5),
    overall_fit         INTEGER CHECK (overall_fit IS NULL OR overall_fit BETWEEN 1 AND 5),
    fit_notes           TEXT,
    owner               TEXT,
    discovery_source    TEXT NOT NULL DEFAULT 'user' CHECK (discovery_source IN (
                            'user', 'bot', 'third_party', 'referral', 'inbound'
                        )),
    UNIQUE (company_id, title)
);

CREATE TABLE people (
    person_id          INTEGER PRIMARY KEY,
    company_id         INTEGER REFERENCES companies (company_id),
    full_name          TEXT NOT NULL,
    title              TEXT,
    email              TEXT,
    linkedin_url       TEXT,
    relationship_type  TEXT CHECK (relationship_type IS NULL OR relationship_type IN (
                           'recruiter', 'hiring_manager', 'interviewer', 'alumni', 'referral', 'coach'
                       )),
    warmth             INTEGER CHECK (warmth IS NULL OR warmth BETWEEN 1 AND 5),
    notes              TEXT,
    network_source     TEXT CHECK (network_source IS NULL OR network_source IN (
                           'alumni', 'family', 'friend', 'former_colleague', 'professor', 'recruiter', 'other'
                       ))
);

CREATE TABLE opportunity_people (
    opportunity_id   INTEGER NOT NULL REFERENCES opportunities (opportunity_id),
    person_id        INTEGER NOT NULL REFERENCES people (person_id),
    role_in_process  TEXT CHECK (role_in_process IS NULL OR role_in_process IN (
                         'recruiter', 'hiring_manager', 'interviewer', 'referrer', 'champion'
                     )),
    last_contact_at  TEXT,
    PRIMARY KEY (opportunity_id, person_id)
);

CREATE TABLE applications (
    application_id      INTEGER PRIMARY KEY,
    opportunity_id      INTEGER NOT NULL REFERENCES opportunities (opportunity_id),
    source              TEXT NOT NULL CHECK (source IN ('user', 'bot', 'third_party', 'referral', 'inbound')),
    source_confidence   TEXT NOT NULL CHECK (source_confidence IN ('evidenced', 'inferred')),
    applied_at          TEXT NOT NULL,
    channel             TEXT,
    applicant_email     TEXT,
    original_to_header  TEXT,
    resume_version      TEXT,
    current_stage       TEXT,
    first_response_at   TEXT,
    response_type       TEXT,
    positive_response   INTEGER CHECK (positive_response IS NULL OR positive_response IN (0, 1))
);

CREATE TABLE facts (
    fact_id             INTEGER PRIMARY KEY,
    opportunity_id      INTEGER NOT NULL REFERENCES opportunities (opportunity_id),
    fact_type           TEXT NOT NULL CHECK (fact_type IN (
                            'status', 'comp', 'offer', 'interview', 'start_date',
                            'next_step', 'next_step_date', 'other'
                        )),
    value               TEXT NOT NULL,
    said_by             TEXT NOT NULL CHECK (said_by IN ('user', 'counterparty', 'third_party', 'bot', 'system')),
    said_at             TEXT NOT NULL,
    recorded_at         TEXT NOT NULL,
    recorded_by         TEXT NOT NULL,
    source_type         TEXT NOT NULL CHECK (source_type IN (
                            'email', 'calendar', 'user_chat', 'portal', 'application', 'call_log'
                        )),
    source_ref          TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    supersedes_fact_id  INTEGER REFERENCES facts (fact_id),
    CHECK (
        NOT (
            said_by = 'counterparty'
            AND (
                fact_type = 'offer'
                OR (fact_type = 'status' AND value = 'offer')
            )
        )
        OR source_type = 'email'
    ),
    CHECK (
        NOT (
            fact_type = 'interview'
            AND lower(value) IN ('held', 'interview_held')
            AND source_type = 'email'
        )
    )
);

CREATE TABLE interactions (
    interaction_id              INTEGER PRIMARY KEY,
    opportunity_id              INTEGER REFERENCES opportunities (opportunity_id),
    person_id                   INTEGER REFERENCES people (person_id),
    occurred_at                 TEXT NOT NULL,
    channel                     TEXT NOT NULL CHECK (channel IN (
                                    'email', 'phone', 'video', 'linkedin', 'in_person', 'sms'
                                )),
    direction                   TEXT NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    summary                     TEXT NOT NULL,
    source_ref                  TEXT,
    outcome                     TEXT,
    follow_up_due               TEXT,
    counts_as_networking_touch  INTEGER NOT NULL DEFAULT 0 CHECK (counts_as_networking_touch IN (0, 1))
);

CREATE TABLE okr_targets (
    okr_id          INTEGER PRIMARY KEY,
    objective       TEXT NOT NULL,
    key_result      TEXT NOT NULL,
    metric_key      TEXT NOT NULL UNIQUE,
    weekly_target   REAL NOT NULL,
    overall_target  REAL,
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE okr_weekly_snapshots (
    snapshot_id    INTEGER PRIMARY KEY,
    week_start     TEXT NOT NULL,
    okr_id         INTEGER NOT NULL REFERENCES okr_targets (okr_id),
    actual_value   REAL NOT NULL,
    target_value   REAL NOT NULL,
    notes          TEXT,
    UNIQUE (week_start, okr_id)
);

CREATE TABLE sync_queue (
    queue_id       INTEGER PRIMARY KEY,
    entity_type    TEXT NOT NULL,
    entity_id      TEXT NOT NULL,
    content_hash   TEXT,
    queued_at      TEXT NOT NULL,
    synced_at      TEXT,
    status         TEXT NOT NULL CHECK (status IN ('pending', 'synced', 'failed'))
);

-- Persona expectations live here so views do not hardcode a career stage.
CREATE TABLE archive_expectations (
    expectation_id  INTEGER PRIMARY KEY,
    archetype       TEXT NOT NULL,
    evidence_type   TEXT NOT NULL CHECK (evidence_type IN (
                        'job_history', 'education', 'project', 'paper', 'recommendation',
                        'certification', 'portfolio', 'award', 'resume', 'other'
                    )),
    notes           TEXT,
    UNIQUE (archetype, evidence_type)
);

CREATE TABLE evidence (
    evidence_id     INTEGER PRIMARY KEY,
    archive_path    TEXT NOT NULL,
    file_sha256     TEXT NOT NULL,
    evidence_type   TEXT NOT NULL CHECK (evidence_type IN (
                        'job_history', 'education', 'project', 'paper', 'recommendation',
                        'certification', 'portfolio', 'award', 'resume', 'other'
                    )),
    title           TEXT,
    item_date       TEXT,
    claim_text      TEXT,
    verification    TEXT NOT NULL CHECK (verification IN (
                        'verified_by_document', 'user_confirmed', 'unverified'
                    )),
    indexed_at      TEXT NOT NULL
);

CREATE TABLE claim_evidence (
    claim_id      INTEGER PRIMARY KEY,
    evidence_id   INTEGER REFERENCES evidence (evidence_id),
    used_in       TEXT NOT NULL CHECK (used_in IN (
                      'resume', 'cover_letter', 'application', 'interview_story', 'search_profile'
                  )),
    context_ref   TEXT NOT NULL
);

CREATE TABLE saved_searches (
    search_id          INTEGER PRIMARY KEY,
    name               TEXT NOT NULL,
    boolean_query      TEXT NOT NULL,
    channels           TEXT,
    level_filter       TEXT,
    exclude_terms      TEXT,
    rubric_json        TEXT,
    locked_at          TEXT,
    approved_by_user   INTEGER NOT NULL DEFAULT 0 CHECK (approved_by_user IN (0, 1)),
    active             INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0, 1))
);

CREATE TABLE search_queue (
    id                   INTEGER PRIMARY KEY,
    label                TEXT NOT NULL,
    source_type          TEXT NOT NULL CHECK (source_type IN (
                             'boolean_query', 'saved_board_search', 'company_careers',
                             'niche_board', 'ats_board', 'university_portal', 'recruiter_listing'
                         )),
    query_or_url         TEXT NOT NULL,
    test_status          TEXT NOT NULL DEFAULT 'untested' CHECK (test_status IN (
                             'untested', 'passed', 'failed', 'blocked'
                         )),
    last_tested_at       TEXT,
    last_run_at          TEXT,
    enabled              INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0, 1)),
    notes                TEXT,
    archetype            TEXT,
    supplied_by          TEXT CHECK (supplied_by IS NULL OR supplied_by IN ('user', 'wizard', 'agent')),
    query_spec           TEXT,
    last_run_found       INTEGER,
    last_run_fit4_share  REAL
);

CREATE TABLE search_calibration (
    sample_id             INTEGER PRIMARY KEY,
    search_id             INTEGER REFERENCES saved_searches (search_id),
    title                 TEXT NOT NULL,
    company               TEXT,
    url                   TEXT,
    required_experience   TEXT,
    level_trap            INTEGER NOT NULL DEFAULT 0 CHECK (level_trap IN (0, 1)),
    user_vote             TEXT CHECK (user_vote IS NULL OR user_vote IN ('up', 'down')),
    vote_reason           TEXT,
    reviewed_at           TEXT,
    skills_fit            INTEGER CHECK (skills_fit IS NULL OR skills_fit BETWEEN 1 AND 5),
    experience_fit        INTEGER CHECK (experience_fit IS NULL OR experience_fit BETWEEN 1 AND 5)
);

CREATE INDEX idx_opportunities_company ON opportunities (company_id);
CREATE INDEX idx_facts_opportunity ON facts (opportunity_id, fact_type);
CREATE INDEX idx_interactions_opportunity ON interactions (opportunity_id, occurred_at);
CREATE INDEX idx_sync_queue_status ON sync_queue (status);
CREATE INDEX idx_evidence_path ON evidence (archive_path);

-- ---------------------------------------------------------------------------
-- Views
-- ---------------------------------------------------------------------------

CREATE VIEW v_active_pipeline AS
SELECT
    o.opportunity_id,
    c.company_id,
    c.name AS company,
    o.title AS role,
    o.status AS stage,
    o.skills_fit,
    o.experience_fit,
    o.overall_fit,
    o.location,
    o.work_mode,
    o.comp_listed,
    o.url,
    o.fit_notes,
    o.discovery_source,
    c.industry,
    c.hq,
    c.careers_url,
    c.ats_board_type,
    c.is_target,
    c.is_local,
    c.has_warm_contact,
    c.target_tier,
    c.program_notes,
    c.profile_match_score,
    c.composite_score,
    ROUND(o.overall_fit * COALESCE(c.composite_score, 3.0), 2) AS priority_score,
    (
        SELECT f.value
        FROM facts f
        WHERE f.opportunity_id = o.opportunity_id
          AND f.fact_type = 'next_step'
          AND f.fact_id NOT IN (
              SELECT supersedes_fact_id FROM facts WHERE supersedes_fact_id IS NOT NULL
          )
        ORDER BY f.fact_id DESC
        LIMIT 1
    ) AS next_step,
    (
        SELECT f.value
        FROM facts f
        WHERE f.opportunity_id = o.opportunity_id
          AND f.fact_type = 'next_step_date'
          AND f.fact_id NOT IN (
              SELECT supersedes_fact_id FROM facts WHERE supersedes_fact_id IS NOT NULL
          )
        ORDER BY f.fact_id DESC
        LIMIT 1
    ) AS next_step_date,
    (
        SELECT COUNT(*)
        FROM opportunity_people op
        WHERE op.opportunity_id = o.opportunity_id
    ) AS warm_contacts
FROM opportunities o
JOIN companies c ON c.company_id = o.company_id
WHERE o.status NOT IN ('rejected', 'ghosted', 'withdrawn');

CREATE VIEW v_application_funnel AS
WITH opp_src AS (
    SELECT
        o.opportunity_id,
        o.status AS current_status,
        COALESCE(
            (
                SELECT a.source
                FROM applications a
                WHERE a.opportunity_id = o.opportunity_id
                ORDER BY a.application_id
                LIMIT 1
            ),
            o.discovery_source,
            'user'
        ) AS source,
        COALESCE((
            SELECT MAX(
                CASE f.value
                    WHEN 'discovered' THEN 1
                    WHEN 'applied' THEN 2
                    WHEN 'screen' THEN 3
                    WHEN 'interview' THEN 4
                    WHEN 'final' THEN 5
                    WHEN 'offer' THEN 6
                    ELSE 0
                END
            )
            FROM facts f
            WHERE f.opportunity_id = o.opportunity_id
              AND f.fact_type = 'status'
        ), 0) AS progress_rank
    FROM opportunities o
),
stages (stage, stage_order, min_rank, outcome) AS (
    SELECT 'discovered', 1, 1, NULL UNION ALL
    SELECT 'applied',    2, 2, NULL UNION ALL
    SELECT 'screen',     3, 3, NULL UNION ALL
    SELECT 'interview',  4, 4, NULL UNION ALL
    SELECT 'final',      5, 5, NULL UNION ALL
    SELECT 'offer',      6, 6, NULL UNION ALL
    SELECT 'rejected',   7, NULL, 'rejected' UNION ALL
    SELECT 'ghosted',    8, NULL, 'ghosted'
),
scopes (source_scope) AS (
    SELECT 'all' UNION ALL
    SELECT 'user' UNION ALL
    SELECT 'bot' UNION ALL
    SELECT 'referral' UNION ALL
    SELECT 'third_party'
),
counted AS (
    SELECT
        s.source_scope,
        st.stage,
        st.stage_order,
        (
            SELECT COUNT(*)
            FROM opp_src o
            WHERE (s.source_scope = 'all' OR o.source = s.source_scope)
              AND (
                    (st.outcome IS NULL AND o.progress_rank >= st.min_rank)
                    OR (st.outcome IS NOT NULL AND o.current_status = st.outcome)
                  )
        ) AS opportunity_count
    FROM scopes s
    CROSS JOIN stages st
)
SELECT
    c.source_scope,
    c.stage,
    c.stage_order,
    c.opportunity_count,
    p.opportunity_count AS prior_count,
    CASE
        WHEN p.opportunity_count IS NULL OR p.opportunity_count = 0 THEN NULL
        ELSE ROUND(100.0 * c.opportunity_count / p.opportunity_count, 1)
    END AS conversion_pct
FROM counted c
LEFT JOIN counted p
    ON p.source_scope = c.source_scope
   AND (
        (c.stage NOT IN ('discovered', 'rejected', 'ghosted') AND p.stage_order = c.stage_order - 1)
        OR (c.stage IN ('rejected', 'ghosted') AND p.stage = 'applied')
   );

CREATE VIEW v_company_people_network AS
SELECT
    c.company_id,
    c.name AS company,
    c.is_local,
    c.has_warm_contact,
    c.target_tier,
    o.opportunity_id,
    o.title AS role,
    o.status AS stage,
    p.person_id,
    p.full_name,
    p.title AS person_title,
    p.email,
    p.relationship_type,
    p.network_source,
    p.warmth,
    op.role_in_process,
    op.last_contact_at
FROM companies c
LEFT JOIN opportunities o ON o.company_id = c.company_id
LEFT JOIN opportunity_people op ON op.opportunity_id = o.opportunity_id
LEFT JOIN people p ON p.person_id = op.person_id;

CREATE VIEW v_unsourced_status_audit AS
SELECT
    o.opportunity_id,
    c.name AS company,
    o.title,
    o.status,
    NULL AS fact_id,
    'current_status_not_backed' AS issue,
    (
        SELECT f.said_at
        FROM facts f
        WHERE f.opportunity_id = o.opportunity_id AND f.fact_type = 'status'
        ORDER BY f.fact_id DESC
        LIMIT 1
    ) AS said_at,
    (
        SELECT f.recorded_at
        FROM facts f
        WHERE f.opportunity_id = o.opportunity_id AND f.fact_type = 'status'
        ORDER BY f.fact_id DESC
        LIMIT 1
    ) AS recorded_at,
    o.status_updated_at,
    NULL AS source_type,
    NULL AS source_ref
FROM opportunities o
JOIN companies c ON c.company_id = o.company_id
WHERE NOT EXISTS (
    SELECT 1
    FROM facts f
    WHERE f.opportunity_id = o.opportunity_id
      AND f.fact_type = 'status'
      AND f.value = o.status
      AND f.source_ref IS NOT NULL
      AND length(trim(f.source_ref)) > 0
      AND f.source_type IN ('email', 'calendar', 'user_chat', 'portal', 'application', 'call_log')
      AND f.said_by IN ('user', 'counterparty', 'third_party', 'bot', 'system')
      AND f.fact_id NOT IN (
          SELECT supersedes_fact_id FROM facts WHERE supersedes_fact_id IS NOT NULL
      )
)
UNION ALL
SELECT
    f.opportunity_id,
    c.name AS company,
    o.title,
    o.status,
    f.fact_id,
    'counterparty_offer_without_email' AS issue,
    f.said_at,
    f.recorded_at,
    o.status_updated_at,
    f.source_type,
    f.source_ref
FROM facts f
JOIN opportunities o ON o.opportunity_id = f.opportunity_id
JOIN companies c ON c.company_id = o.company_id
WHERE f.said_by = 'counterparty'
  AND (f.fact_type = 'offer' OR (f.fact_type = 'status' AND f.value = 'offer'))
  AND f.source_type <> 'email'
UNION ALL
SELECT
    f.opportunity_id,
    c.name AS company,
    o.title,
    o.status,
    f.fact_id,
    'status_fact_missing_source' AS issue,
    f.said_at,
    f.recorded_at,
    o.status_updated_at,
    f.source_type,
    f.source_ref
FROM facts f
JOIN opportunities o ON o.opportunity_id = f.opportunity_id
JOIN companies c ON c.company_id = o.company_id
WHERE f.fact_type = 'status'
  AND (
        f.source_ref IS NULL
        OR length(trim(f.source_ref)) = 0
        OR f.source_type IS NULL
        OR f.said_by IS NULL
        OR f.said_by NOT IN ('user', 'counterparty', 'third_party', 'bot', 'system')
      );

CREATE VIEW v_weekly_okr_progress AS
WITH params AS (
    SELECT date(
        'now',
        '-' || ((CAST(strftime('%w', 'now') AS INTEGER) + 6) % 7) || ' days'
    ) AS week_start
),
live AS (
    SELECT
        t.okr_id,
        t.metric_key,
        t.objective,
        t.key_result,
        t.weekly_target,
        p.week_start,
        CASE t.metric_key
            WHEN 'applications' THEN (
                SELECT COUNT(*)
                FROM applications a, params p2
                WHERE date(a.applied_at) >= p2.week_start
                  AND date(a.applied_at) < date(p2.week_start, '+7 day')
            )
            WHEN 'networking_touches' THEN (
                SELECT COUNT(*)
                FROM interactions i, params p2
                WHERE i.counts_as_networking_touch = 1
                  AND date(i.occurred_at) >= p2.week_start
                  AND date(i.occurred_at) < date(p2.week_start, '+7 day')
            )
            WHEN 'prep_sessions' THEN (
                SELECT COUNT(*)
                FROM interactions i, params p2
                WHERE i.outcome = 'prep_session'
                  AND date(i.occurred_at) >= p2.week_start
                  AND date(i.occurred_at) < date(p2.week_start, '+7 day')
            )
            ELSE (
                SELECT COUNT(*)
                FROM interactions i, params p2
                WHERE i.outcome = t.metric_key
                  AND date(i.occurred_at) >= p2.week_start
                  AND date(i.occurred_at) < date(p2.week_start, '+7 day')
            )
        END AS actual_value
    FROM okr_targets t
    JOIN params p
    WHERE t.active = 1
)
SELECT
    'live' AS series,
    week_start,
    okr_id,
    metric_key,
    objective,
    key_result,
    weekly_target,
    actual_value,
    ROUND(100.0 * actual_value / NULLIF(weekly_target, 0), 1) AS pct_of_target,
    NULL AS notes
FROM live
UNION ALL
SELECT
    'snapshot' AS series,
    s.week_start,
    s.okr_id,
    t.metric_key,
    t.objective,
    t.key_result,
    s.target_value AS weekly_target,
    s.actual_value,
    ROUND(100.0 * s.actual_value / NULLIF(s.target_value, 0), 1) AS pct_of_target,
    s.notes
FROM okr_weekly_snapshots s
JOIN okr_targets t ON t.okr_id = s.okr_id
WHERE t.active = 1;

CREATE VIEW v_evidence_gaps AS
SELECT
    'unsupported_claim' AS gap_type,
    ce.used_in,
    ce.context_ref AS detail,
    NULL AS evidence_type
FROM claim_evidence ce
WHERE ce.evidence_id IS NULL
UNION ALL
SELECT
    'unverified_evidence' AS gap_type,
    NULL AS used_in,
    COALESCE(e.claim_text, e.title, e.archive_path) AS detail,
    e.evidence_type
FROM evidence e
WHERE e.verification = 'unverified'
UNION ALL
SELECT
    'empty_category' AS gap_type,
    NULL AS used_in,
    COALESCE(x.notes, 'No archive evidence in this category yet.') AS detail,
    x.evidence_type
FROM archive_expectations x
WHERE NOT EXISTS (
    SELECT 1 FROM evidence e WHERE e.evidence_type = x.evidence_type
);

CREATE VIEW v_target_companies AS
SELECT
    c.company_id,
    c.name,
    c.industry,
    c.hq,
    c.careers_url,
    c.ats_board_type,
    c.program_notes,
    c.profile_match_score,
    c.is_local,
    c.has_warm_contact,
    c.target_tier,
    c.last_careers_check_at,
    (
        SELECT COUNT(*)
        FROM opportunities o
        WHERE o.company_id = c.company_id
          AND o.status NOT IN ('rejected', 'ghosted', 'withdrawn')
    ) AS open_opportunities,
    (
        SELECT COUNT(DISTINCT p.person_id)
        FROM people p
        WHERE p.network_source IN ('alumni', 'family', 'friend', 'former_colleague', 'professor')
          AND (
                p.company_id = c.company_id
                OR p.person_id IN (
                    SELECT op.person_id
                    FROM opportunity_people op
                    JOIN opportunities o ON o.opportunity_id = op.opportunity_id
                    WHERE o.company_id = c.company_id
                )
              )
    ) AS warm_contacts
FROM companies c
WHERE c.is_target = 1;

CREATE VIEW v_saved_search_health AS
SELECT
    s.search_id,
    s.name,
    s.active,
    s.approved_by_user,
    COUNT(c.sample_id) AS postings_found,
    ROUND(AVG(c.level_trap) * 100.0, 1) AS level_trap_pct,
    ROUND(
        AVG(CASE WHEN c.skills_fit >= 4 AND c.experience_fit >= 4 THEN 1.0 ELSE 0.0 END) * 100.0,
        1
    ) AS fit4_pct,
    (
        SELECT COUNT(*)
        FROM applications a
        JOIN opportunities o ON o.opportunity_id = a.opportunity_id
        WHERE lower(o.title) IN (
            SELECT lower(c2.title) FROM search_calibration c2 WHERE c2.search_id = s.search_id
        )
    ) AS applications,
    (
        SELECT COUNT(*)
        FROM applications a
        JOIN opportunities o ON o.opportunity_id = a.opportunity_id
        WHERE a.positive_response = 1
          AND lower(o.title) IN (
              SELECT lower(c2.title) FROM search_calibration c2 WHERE c2.search_id = s.search_id
          )
    ) AS positive_responses
FROM saved_searches s
LEFT JOIN search_calibration c ON c.search_id = s.search_id
GROUP BY s.search_id, s.name, s.active, s.approved_by_user;

CREATE VIEW v_local_warm_targets AS
SELECT
    c.company_id,
    c.name,
    c.hq,
    c.is_local,
    c.has_warm_contact,
    c.target_tier,
    c.careers_url,
    c.ats_board_type,
    c.is_target,
    c.last_careers_check_at,
    (
        SELECT COUNT(*)
        FROM opportunities o
        WHERE o.company_id = c.company_id
          AND o.status NOT IN ('rejected', 'ghosted', 'withdrawn')
    ) AS open_opportunities,
    (
        SELECT COUNT(DISTINCT p.person_id)
        FROM people p
        WHERE p.network_source IN ('alumni', 'family', 'friend', 'former_colleague', 'professor')
          AND (
                p.company_id = c.company_id
                OR p.person_id IN (
                    SELECT op.person_id
                    FROM opportunity_people op
                    JOIN opportunities o ON o.opportunity_id = op.opportunity_id
                    WHERE o.company_id = c.company_id
                )
              )
    ) AS warm_contacts,
    (
        SELECT MAX(i.occurred_at)
        FROM interactions i
        JOIN opportunities o ON o.opportunity_id = i.opportunity_id
        WHERE o.company_id = c.company_id
          AND i.counts_as_networking_touch = 1
    ) AS latest_outreach_at,
    (
        SELECT MIN(i.follow_up_due)
        FROM interactions i
        JOIN opportunities o ON o.opportunity_id = i.opportunity_id
        WHERE o.company_id = c.company_id
          AND i.follow_up_due IS NOT NULL
          AND COALESCE(i.outcome, '') NOT IN ('closed', 'done')
    ) AS next_follow_up_due
FROM companies c
WHERE c.is_local = 1 OR c.has_warm_contact = 1
ORDER BY
    CASE c.target_tier WHEN 'A' THEN 0 WHEN 'B' THEN 1 WHEN 'C' THEN 2 ELSE 3 END,
    c.last_careers_check_at IS NOT NULL,
    c.last_careers_check_at;

CREATE VIEW v_networking_activity AS
WITH touches AS (
    SELECT
        date(
            i.occurred_at,
            '-' || ((CAST(strftime('%w', i.occurred_at) AS INTEGER) + 6) % 7) || ' days'
        ) AS week_start,
        i.channel,
        COALESCE(i.outcome, 'unspecified') AS outcome,
        i.interaction_id
    FROM interactions i
    WHERE i.counts_as_networking_touch = 1
),
warm_apps AS (
    SELECT a.application_id, a.applied_at, o.company_id
    FROM applications a
    JOIN opportunities o ON o.opportunity_id = a.opportunity_id
    JOIN companies c ON c.company_id = o.company_id
    WHERE c.has_warm_contact = 1
),
paired AS (
    SELECT wa.application_id
    FROM warm_apps wa
    WHERE EXISTS (
        SELECT 1
        FROM interactions i
        JOIN opportunities o2 ON o2.opportunity_id = i.opportunity_id
        WHERE o2.company_id = wa.company_id
          AND i.counts_as_networking_touch = 1
          AND i.direction = 'outbound'
          AND julianday(i.occurred_at) >= julianday(wa.applied_at)
          AND julianday(i.occurred_at) <= julianday(wa.applied_at) + 2
    )
)
SELECT
    t.week_start,
    t.channel,
    t.outcome,
    COUNT(*) AS touches,
    (
        SELECT COUNT(*)
        FROM interactions i
        WHERE i.follow_up_due IS NOT NULL
          AND date(i.follow_up_due) < date('now')
          AND COALESCE(i.outcome, '') NOT IN ('closed', 'done')
    ) AS overdue_followups,
    (SELECT COUNT(*) FROM warm_apps) AS warm_applications,
    (SELECT COUNT(*) FROM paired) AS paired_within_48h,
    CASE
        WHEN (SELECT COUNT(*) FROM warm_apps) = 0 THEN NULL
        ELSE ROUND(
            100.0 * (SELECT COUNT(*) FROM paired) / (SELECT COUNT(*) FROM warm_apps),
            1
        )
    END AS paired_outreach_pct
FROM touches t
GROUP BY t.week_start, t.channel, t.outcome;

CREATE VIEW v_search_queue_status AS
SELECT
    q.id,
    q.label,
    q.source_type,
    q.query_or_url,
    q.test_status,
    q.last_tested_at,
    q.last_run_at,
    q.enabled,
    q.notes,
    q.archetype,
    q.supplied_by,
    q.last_run_found AS postings_found,
    q.last_run_fit4_share AS fit4_share,
    CASE
        WHEN q.test_status = 'blocked' THEN 'blocked'
        WHEN q.test_status = 'failed' THEN 'failed'
        WHEN q.enabled = 0 THEN 'disabled'
        WHEN q.last_run_at IS NULL THEN 'never_run'
        ELSE 'ok'
    END AS health
FROM search_queue q;
