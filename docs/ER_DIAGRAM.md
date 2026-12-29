# Gather entity relationship diagram

The diagram represents the eight SQLAlchemy tables in `src/gather_api/models.py`.

```mermaid
erDiagram
    USERS ||--o{ MINISTRIES : leads
    USERS ||--o{ POLLS : creates
    MINISTRIES ||--o{ MINISTRY_MEMBERS : has
    PEOPLE ||--o{ MINISTRY_MEMBERS : joins
    MINISTRIES ||--o{ POLLS : owns
    POLLS ||--o{ POLL_OPTIONS : offers
    POLLS ||--o{ POLL_RECIPIENTS : snapshots
    PEOPLE ||--o{ POLL_RECIPIENTS : receives
    POLLS ||--o{ POLL_RESPONSES : collects
    PEOPLE ||--o{ POLL_RESPONSES : submits
    POLL_OPTIONS ||--o{ POLL_RESPONSES : selected

    USERS {
        int id PK
        string email UK
        string hashed_password
        string role
        boolean is_active
    }
    PEOPLE {
        int id PK
        string name
        string phone_e164 UK
        string status
    }
    MINISTRIES {
        int id PK
        string name UK
        string description
        int leader_user_id FK
    }
    MINISTRY_MEMBERS {
        int ministry_id PK,FK
        int person_id PK,FK
        string ministry_role
        boolean is_active
        datetime joined_at
    }
    POLLS {
        int id PK
        int ministry_id FK
        string question
        string status
        int created_by FK
        datetime created_at
    }
    POLL_OPTIONS {
        int id PK
        int poll_id FK
        string label
        int sort_order
    }
    POLL_RECIPIENTS {
        int poll_id PK,FK
        int person_id PK,FK
    }
    POLL_RESPONSES {
        int poll_id PK,FK
        int person_id PK,FK
        int option_id FK
        datetime responded_at
    }
```

## Relationship notes

- Users are login accounts; people are volunteer records. They are intentionally separate.
- Ministry membership is many-to-many through `ministry_members`. The composite primary key prevents duplicate membership rows.
- `poll_recipients` records the recipient snapshot at poll creation.
- `poll_responses` uses `(poll_id, person_id)` as its composite primary key, ensuring each recipient has at most one current answer per poll.
