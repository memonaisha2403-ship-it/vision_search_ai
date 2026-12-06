# Database Migration Guide

Phase 03 migrations are additive and execute at application startup through `database/db.py`.

Before migration:

1. Stop the application.
2. Back up `database/visionsearch.db`.
3. Start the API or Streamlit app.
4. Verify `init_db()` completes successfully.
5. Verify existing Phase 01/02 counts before and after migration.

Rollback: restore the SQLite backup. Phase 03 tables are additive and existing rows are not deleted.
