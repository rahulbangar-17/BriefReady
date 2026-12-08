-- ==========================================
-- BRIEFREADY - DATABASE INDEXES
-- ==========================================

-- 1. Index for finding requests by user
CREATE INDEX idx_client_requests_user_id
ON client_requests(user_id);

-- 2. Index for finding requirements by request
CREATE INDEX idx_requirement_items_request_id
ON requirement_items(request_id);

-- 3. Index for finding briefs by request
CREATE INDEX idx_briefs_request_id
ON briefs(request_id);

-- 4. Index for finding versions by brief
CREATE INDEX idx_brief_versions_brief_id
ON brief_versions(brief_id);

-- 5. Index for finding checklist items by request
CREATE INDEX idx_checklist_items_request_id
ON checklist_items(request_id);

-- 6. Index for finding client questions by request
CREATE INDEX idx_client_questions_request_id
ON client_questions(request_id);
-- 7. Index for sorting projects by creation date
CREATE INDEX idx_projects_created_at
ON projects(created_at);