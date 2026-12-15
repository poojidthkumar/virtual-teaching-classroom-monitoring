# M1-K01: ER Diagram (users, courses, lessons)

```mermaid
erDiagram
    users ||--o{ courses : "teaches"
    courses ||--o{ lessons : "contains"

    users {
        int id PK
        varchar name
        varchar email UK
        varchar password_hash
        varchar role "teacher, student, admin"
        boolean is_active
        datetime created_at
        datetime updated_at

    }

    courses {
        int id PK
        varchar title
        text description
        int teacher_id FK
        datetime created_at
        datetime updated_at
    }

    lessons {
        int id PK
        int course_id FK
        varchar title
        text content

        datetime created_at
        datetime updated_at
    }
```

## Relationships
- One teacher (users) can create many courses (one-to-many).
- One course contains many lessons (one-to-many).