# Database Migration Plan

Phase 03 uses additive SQLite migrations.

Before changes:

- preserve existing Phase 01/02 rows
- execute migrations inside a transaction
- verify required tables/indexes
- reject duplicate table assumptions
- add no destructive foreign-key cascade for original generated ground truth

Rollback uses database backup/restore and migration reversals documented per release.
