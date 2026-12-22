BEGIN;

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO helpdesk_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE tickets TO helpdesk_app;
GRANT USAGE ON SEQUENCE tickets_id_seq TO helpdesk_app;
GRANT SELECT ON TABLE users TO helpdesk_app;
REVOKE INSERT ON TABLE users FROM helpdesk_app;
GRANT INSERT (email, display_name, password_hash) ON TABLE users TO helpdesk_app;
GRANT USAGE ON SEQUENCE users_id_seq TO helpdesk_app;
GRANT SELECT, INSERT, DELETE ON TABLE comments TO helpdesk_app;
GRANT USAGE ON SEQUENCE comments_id_seq TO helpdesk_app;

COMMIT;
