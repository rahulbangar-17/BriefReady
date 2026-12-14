
# BriefReady - Database Documentation

## 1. Database Information

- Database Name: briefready
- Database System: PostgreSQL 18
- Database Developer: S. Rahul Bangar

## 2. Database Tables

The BriefReady database contains eight tables.

| Table | Purpose |
|---|---|
| users | Stores user account information |
| client_requests | Stores original client messages |
| requirement_items | Stores confirmed, unclear and missing requirements |
| briefs | Stores generated project briefs |
| brief_versions | Stores previous brief versions |
| checklist_items | Stores project deliverable checklist items |
| client_questions | Stores questions that need clarification from clients |
| projects | Stores project information for backend compatibility |

## 3. Table Relationships

- One user can have multiple client requests.
- One client request can have multiple requirement items.
- One client request can have multiple briefs.
- One brief can have multiple versions.
- One client request can have multiple checklist items.
- One client request can have multiple client questions.

## 4. Important Database Rules

### Users
- Email addresses must be unique.
- Passwords are stored in the password_hash column.

### Requirement Items
- Classification must be confirmed, unclear or missing.
- Confirmed requirements must have a non-empty supporting quote.

### Briefs
- Status must be draft or approved.
- Created and updated timestamps are stored.

### Brief Versions
- Each version belongs to a brief.
- Version numbers must be greater than zero.
- A brief cannot have duplicate version numbers.

### Client Questions
- Priority must be high, medium or low.

### Projects
- Stores project title, client request, project brief and deliverables.
- project_brief and deliverables store JSON content as TEXT.

## 5. Foreign Keys and Deletion

Foreign-key relationships maintain data consistency.

ON DELETE CASCADE is configured for dependent records.

Deleting a user deletes their client requests and related records.

Deleting a client request deletes its associated requirements, briefs, checklist items and client questions.

Deleting a brief also deletes its version history.

Permanent deletion must be handled carefully.

## 6. Database Indexes

The following seven indexes have been created:

1. idx_client_requests_user_id
2. idx_requirement_items_request_id
3. idx_briefs_request_id
4. idx_brief_versions_brief_id
5. idx_checklist_items_request_id
6. idx_client_questions_request_id
7. idx_projects_created_at

These indexes support queries that filter records using foreign-key columns and sort projects by creation date.
## 7. SQL Files

| File | Purpose |
|---|---|
| schema.sql | Master database schema |
| remaining_tables.sql | Creates the remaining tables |
| queries.sql | SQL queries for database operations |
| indexes.sql | Database index creation |
| backend_compatibility.sql | Creates the projects table for backend compatibility |
| README.md | Database documentation |

## 8. PostgreSQL Connection

Database name: briefready

Host: localhost

Port: 5432

User: postgres

The backend should use environment variables for database credentials.

Never commit database passwords or secrets to GitHub.

## 9. Backend Integration Notes

The backend is developed using FastAPI. PostgreSQL integration is planned as a future task
Important integration responsibilities:

- Register and authenticate users.
- Store original client requests.
- Save classified requirement items.
- Create and update briefs.
- Preserve brief version history.
- Manage checklist completion.
- Manage client question status and priority.
- Support permanent deletion when authorized.

The backend must ensure supporting quotes actually exist in the original client message. The database constraint only checks that the quote is non-empty.

The backend must update the briefs.updated_at field whenever a brief is edited.

## 10. Testing

The database has been tested with demo records.

Tested operations include:

- Insert and retrieve records.
- Update checklist and question status.
- Update brief status.
- Retrieve brief version history.
- JOIN queries across related tables.
- Cascade deletion using a transaction and ROLLBACK.

Demo data is fictional and must not be treated as actual client information.
## 11. Backend Compatibility

The projects table was added to support the existing
FastAPI backend developed by the backend developer.

The projects table contains:

- id
- project_title
- client_request
- project_brief
- deliverables
- created_at

The project_brief and deliverables columns store JSON
content as TEXT.

The existing seven relational tables are preserved.

Note: The current backend uses the projects table.
Integration with the seven relational tables is
a separate future task.