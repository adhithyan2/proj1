# DATABASE_DESIGN.md – LASAK EDU

## Entity Relationship Overview
```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : assigned_to
    USERS ||--o| STUDENT_PROFILES : extends
    USERS ||--o| STAFF_PROFILES : extends
    STAFF_PROFILES ||--o{ STAFF_ASSIGNMENTS : mentors
    STUDENT_PROFILES ||--o{ STAFF_ASSIGNMENTS : mentored_by

    COURSES ||--o{ PHASES : contains
    PHASES ||--o{ MODULES : contains
    MODULES ||--o{ TOPICS : contains
    TOPICS ||--o{ LESSONS : contains
    TOPICS ||--o{ VIDEOS : contains
    TOPICS ||--o{ QUIZZES : contains
    QUIZZES ||--o{ QUESTIONS : contains

    STUDENT_PROFILES ||--o{ LEARNING_PROGRESS : tracks
    TOPICS ||--o{ LEARNING_PROGRESS : measured_by
    STUDENT_PROFILES ||--o{ ATTEMPTS : submits
    QUIZZES ||--o{ ATTEMPTS : receives

    MODULES ||--o{ ASSIGNMENTS : requires
    ASSIGNMENTS ||--o{ SUBMISSIONS : receives
    STUDENT_PROFILES ||--o{ SUBMISSIONS : submits
    SUBMISSIONS ||--o{ REVIEWS : evaluated_by
    STAFF_PROFILES ||--o{ REVIEWS : writes

    STUDENT_PROFILES ||--o{ XP_TRANSACTIONS : earns
    STUDENT_PROFILES ||--o{ STUDENT_BADGES : unlocks
    BADGES ||--o{ STUDENT_BADGES : awarded_as
    USERS ||--o{ NOTIFICATIONS : receives

    STUDENT_PROFILES ||--o{ AI_CONVERSATIONS : starts
    STUDENT_PROFILES ||--o{ AGENT_WORKFLOWS : builds
    AGENT_WORKFLOWS ||--o{ WORKFLOW_EXECUTIONS : logs

    STUDENT_PROFILES ||--o| CAPSTONE_PROJECTS : completes
    STUDENT_PROFILES ||--o{ CERTIFICATES : earns
    USERS ||--o{ AUDIT_LOGS : triggers
```

## Key Design Constraints
- **Foreign Keys & Integrity:** Enforce referential integrity on all relationships with explicit `ON DELETE` rules.
- **Idempotent Gamification:** `xp_transactions` includes a unique constraint on `(student_id, event_type, reference_id)` so completing the same topic or challenge never double-awards XP.
- **Transaction Safety:** Score calculation, XP award, badge check, and next-node unlock run inside a single database transaction.
- **Progression Control:** `learning_progress.status` (`LOCKED`, `UNLOCKED`, `IN_PROGRESS`, `COMPLETED`) is computed and updated solely by backend rules.
- **Skill Scores:** Calculated from real `attempts` and approved `submissions` mapped to skill tags (`SEO`, `CONTENT`, `SOCIAL`, `GOOGLE_ADS`, `META_ADS`, `ANALYTICS`, `AI_AGENTS`).
- **Auditability:** `audit_logs` records actor, action, entity type/id, metadata, and timestamp for sensitive operations (grade override, approval, role change, certificate issuance).
- **Certificate Verification:** `certificates.certificate_code` is unique and indexed for public verification lookup.
