
-- ==========================================
-- BRIEFREADY - DATABASE QUERIES
-- PostgreSQL 18
-- ==========================================

-- DEMO USER DETAILS
-- The email identifies the demo user.
-- Do not use this demo password hash for real authentication.

-- 1. Insert a demo user
INSERT INTO users (name, email, password_hash)
VALUES ('Rahul Demo', 'rahul.demo@example.com', 'demo_hash')
ON CONFLICT (email) DO NOTHING;


-- 2. View all users
SELECT id, name, email, created_at
FROM users
ORDER BY created_at DESC;


-- 3. Find the demo user by email
SELECT id, name, email
FROM users
WHERE email = 'rahul.demo@example.com';


-- 4. View all client requests
SELECT *
FROM client_requests
ORDER BY created_at DESC;


-- 5. Insert a demo client request
INSERT INTO client_requests (user_id, original_text)
SELECT
    u.id,
    'I need a website for my small business with a homepage and contact form.'
FROM users u
WHERE u.email = 'rahul.demo@example.com'
AND NOT EXISTS (
    SELECT 1
    FROM client_requests cr
    WHERE cr.user_id = u.id
      AND cr.original_text =
          'I need a website for my small business with a homepage and contact form.'
);


-- 6. View the demo client request
SELECT cr.*
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.';


-- 7. Insert confirmed requirements
INSERT INTO requirement_items
(request_id, requirement_text, classification, supporting_quote)
SELECT
    cr.id,
    req.requirement_text,
    'confirmed',
    req.supporting_quote
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
CROSS JOIN (
    VALUES
        ('The website must have a homepage', 'with a homepage'),
        ('The website must have a contact form', 'contact form')
) AS req(requirement_text, supporting_quote)
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND NOT EXISTS (
    SELECT 1
    FROM requirement_items ri
    WHERE ri.request_id = cr.id
      AND ri.requirement_text = req.requirement_text
);


-- 8. View requirement items
SELECT
    ri.id,
    ri.requirement_text,
    ri.classification,
    ri.supporting_quote,
    ri.created_at
FROM requirement_items ri
JOIN client_requests cr ON ri.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.';


-- 9. Insert a demo brief
INSERT INTO briefs (request_id, title, content, status)
SELECT
    cr.id,
    'Small Business Website',
    'Project requirements:
1. Create a homepage.
2. Create a contact form.

Note: Other project details still need clarification.',
    'draft'
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND NOT EXISTS (
    SELECT 1
    FROM briefs b
    WHERE b.request_id = cr.id
      AND b.title = 'Small Business Website'
);


-- 10. View the demo brief
SELECT
    b.id,
    b.title,
    b.content,
    b.status,
    b.created_at,
    b.updated_at
FROM briefs b
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website';


-- 11. Save the first brief version
INSERT INTO brief_versions (brief_id, version_number, content)
SELECT
    b.id,
    1,
    b.content
FROM briefs b
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
AND NOT EXISTS (
    SELECT 1
    FROM brief_versions bv
    WHERE bv.brief_id = b.id
      AND bv.version_number = 1
);


-- 12. View brief version history
SELECT
    bv.version_number,
    bv.content,
    bv.created_at
FROM brief_versions bv
JOIN briefs b ON bv.brief_id = b.id
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
ORDER BY bv.version_number;


-- 13. Update the brief content
UPDATE briefs b
SET content = 'Project requirements:
1. Create a homepage.
2. Create a contact form.
3. Add a business introduction section.

Note: Other project details still need clarification.',
    updated_at = CURRENT_TIMESTAMP
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE b.request_id = cr.id
AND u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
AND b.content NOT LIKE '%Add a business introduction section%';


-- 14. Save the updated brief as Version 2
INSERT INTO brief_versions (brief_id, version_number, content)
SELECT
    b.id,
    2,
    b.content
FROM briefs b
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
AND NOT EXISTS (
    SELECT 1
    FROM brief_versions bv
    WHERE bv.brief_id = b.id
      AND bv.version_number = 2
);


-- 15. View all saved brief versions
SELECT
    bv.version_number,
    bv.content,
    bv.created_at
FROM brief_versions bv
JOIN briefs b ON bv.brief_id = b.id
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
ORDER BY bv.version_number;


-- 16. Insert checklist items
INSERT INTO checklist_items (request_id, item_text)
SELECT cr.id, items.item_text
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
CROSS JOIN (
    VALUES
        ('Create the homepage'),
        ('Build the contact form'),
        ('Add business introduction section')
) AS items(item_text)
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND NOT EXISTS (
    SELECT 1
    FROM checklist_items ci
    WHERE ci.request_id = cr.id
      AND ci.item_text = items.item_text
);


-- 17. View checklist items
SELECT ci.*
FROM checklist_items ci
JOIN client_requests cr ON ci.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
ORDER BY ci.id;


-- 18. Insert questions for the client
INSERT INTO client_questions (request_id, question_text, priority)
SELECT cr.id, questions.question_text, questions.priority
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
CROSS JOIN (
    VALUES
        ('What is the name of your business?', 'high'),
        ('What colour scheme would you prefer?', 'medium'),
        ('Do you need additional website pages?', 'low')
) AS questions(question_text, priority)
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND NOT EXISTS (
    SELECT 1
    FROM client_questions cq
    WHERE cq.request_id = cr.id
      AND cq.question_text = questions.question_text
);


-- 19. View client questions by priority
SELECT cq.*
FROM client_questions cq
JOIN client_requests cr ON cq.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
ORDER BY
    CASE cq.priority
        WHEN 'high' THEN 1
        WHEN 'medium' THEN 2
        WHEN 'low' THEN 3
    END;


-- 20. Update a checklist item
UPDATE checklist_items ci
SET is_completed = TRUE
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE ci.request_id = cr.id
AND u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND ci.item_text = 'Create the homepage';


-- 21. Mark a client question as answered
UPDATE client_questions cq
SET is_answered = TRUE
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE cq.request_id = cr.id
AND u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND cq.question_text = 'What is the name of your business?';


-- 22. Update brief status
UPDATE briefs b
SET status = 'approved',
    updated_at = CURRENT_TIMESTAMP
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
WHERE b.request_id = cr.id
AND u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website';


-- 23. View complete brief details with original request
SELECT
    b.id AS brief_id,
    b.title,
    b.status,
    cr.original_text
FROM briefs b
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website';


-- 24. View requirements with their supporting quotes
SELECT
    ri.requirement_text,
    ri.classification,
    ri.supporting_quote
FROM requirement_items ri
JOIN client_requests cr ON ri.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.';


-- 25. View brief version history
SELECT
    b.id AS brief_id,
    bv.version_number,
    bv.content,
    bv.created_at
FROM brief_versions bv
JOIN briefs b ON bv.brief_id = b.id
JOIN client_requests cr ON b.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND b.title = 'Small Business Website'
ORDER BY bv.version_number;


-- 26. Count checklist items
SELECT
    COUNT(*) AS total_items,
    COUNT(*) FILTER (WHERE ci.is_completed = TRUE) AS completed_items,
    COUNT(*) FILTER (WHERE ci.is_completed = FALSE) AS pending_items
FROM checklist_items ci
JOIN client_requests cr ON ci.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.';


-- 27. Count unanswered client questions
SELECT COUNT(*) AS unanswered_questions
FROM client_questions cq
JOIN client_requests cr ON cq.request_id = cr.id
JOIN users u ON cr.user_id = u.id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
AND cq.is_answered = FALSE;


-- 28. View summary of all data related to the demo request
SELECT
    cr.id AS request_id,
    u.name AS user_name,
    COUNT(DISTINCT ri.id) AS total_requirements,
    COUNT(DISTINCT b.id) AS total_briefs,
    COUNT(DISTINCT ci.id) AS total_checklist_items,
    COUNT(DISTINCT cq.id) AS total_questions
FROM client_requests cr
JOIN users u ON cr.user_id = u.id
LEFT JOIN requirement_items ri ON cr.id = ri.request_id
LEFT JOIN briefs b ON cr.id = b.request_id
LEFT JOIN checklist_items ci ON cr.id = ci.request_id
LEFT JOIN client_questions cq ON cr.id = cq.request_id
WHERE u.email = 'rahul.demo@example.com'
AND cr.original_text =
    'I need a website for my small business with a homepage and contact form.'
GROUP BY cr.id, u.name;


-- 29. PERMANENT DELETION - USE WITH CAUTION
-- This permanently deletes the demo request and its
-- related requirements, briefs, versions, checklist items
-- and client questions through ON DELETE CASCADE.
--
-- Uncomment and execute ONLY when you intentionally
-- want to permanently delete this demo request.

-- DELETE FROM client_requests cr
-- USING users u
-- WHERE cr.user_id = u.id
-- AND u.email = 'rahul.demo@example.com'
-- AND cr.original_text =
--     'I need a website for my small business with a homepage and contact form.';
