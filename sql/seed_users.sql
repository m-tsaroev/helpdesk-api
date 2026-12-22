BEGIN;

INSERT INTO users (email, display_name) VALUES
    ('requester@example.com', 'Тестовый заявитель'),
    ('support@example.com', 'Тестовый специалист')
ON CONFLICT (email) DO NOTHING;

COMMIT;

SELECT id, email, display_name FROM users
WHERE email IN ('requester@example.com', 'support@example.com')
ORDER BY id;
