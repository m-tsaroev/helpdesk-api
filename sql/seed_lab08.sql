BEGIN;

INSERT INTO users (email, display_name) VALUES
    ('lab08-1@example.com', 'Лабораторный пользователь 1'),
    ('lab08-2@example.com', 'Лабораторный пользователь 2'),
    ('lab08-3@example.com', 'Лабораторный пользователь 3'),
    ('lab08-4@example.com', 'Лабораторный пользователь 4'),
    ('lab08-5@example.com', 'Лабораторный пользователь 5'),
    ('lab08-6@example.com', 'Лабораторный пользователь 6')
ON CONFLICT (email) DO NOTHING;

WITH seed AS (
    SELECT n,
        'ЛР8-' || lpad(n::text, 3, '0') || ' ' ||
            (ARRAY['Принтер', 'Сеть', 'Почта', 'Учётная запись', 'Монитор'])[1 + (n - 1) % 5] AS title,
        'Учебная заявка для поиска и фильтрации, номер ' || n AS description,
        (ARRAY['new', 'in_progress', 'resolved', 'closed'])[1 + (n - 1) % 4] AS status,
        (ARRAY['low', 'normal', 'high'])[1 + (n - 1) % 3] AS priority,
        TIMESTAMPTZ '2026-01-01 09:00:00+00' + ((n - 1) / 2) * INTERVAL '1 day' AS created_at,
        'lab08-' || (1 + (n - 1) % 6) || '@example.com' AS email
    FROM generate_series(1, 60) AS n
)
INSERT INTO tickets (title, description, status, priority, created_at, updated_at, owner_id)
SELECT seed.title, seed.description, seed.status, seed.priority, seed.created_at,
       seed.created_at, users.id
FROM seed JOIN users ON users.email = seed.email
WHERE NOT EXISTS (SELECT 1 FROM tickets WHERE tickets.title = seed.title);

-- Six authors on each of the first three tickets for the SQL query comparison.
INSERT INTO comments (ticket_id, author_id, text)
SELECT tickets.id, users.id, 'ЛР8: проверка комментария ' || users.email
FROM tickets CROSS JOIN users
WHERE tickets.title IN ('ЛР8-001 Принтер', 'ЛР8-002 Сеть', 'ЛР8-003 Почта')
  AND users.email LIKE 'lab08-%@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM comments
      WHERE comments.ticket_id = tickets.id
        AND comments.author_id = users.id
        AND comments.text = 'ЛР8: проверка комментария ' || users.email
  );

COMMIT;
