# Cook's Collection — development checklist

## Phase 1 — foundation
- [x] Preserve existing React/TypeScript frontend and demo mode
- [x] Initial relational schema and initialization command
- [x] Shared database core with Turso HTTPS and explicit local SQLite mode
- [x] Flask routes, password hashing, revocable HTTP-only session cookies
- [x] Owner-scoped access, input validation, parameterized queries, atomic recipe writes
- [x] Development API proxy
- [ ] Execute Flask integration tests and frontend build on developer machine
- [ ] Verify Turso integration with private credentials
- [ ] Production HTTPS, distributed rate limiting, logging and deployment configuration
- [ ] Email verification, password reset, stronger deployment-specific CSRF controls

## Phase 2 — personal cookbooks
- [x] Book create/read/delete UI/API, update API
- [x] Recipe create/read/update/delete UI/API
- [x] Structured ingredients, ordered instructions, subtitles and cooking notes
- [x] Existing favorites, search, categories and ingredient checklists
- [x] Image URL support
- [ ] Cookbook edit UI, dedicated full-page editor, reorder controls
- [ ] Direct image uploads, object storage, tags and accessibility review
- [ ] Pagination, concurrent-edit protection, comprehensive tests

## Phase 3 — cooking experience
- [ ] Serving scaling, unit conversion, guided cooking and timers, grocery lists

## Phase 4 — sharing
- [ ] Book members and roles, public/unlisted links, creator profiles, saved public recipes

## Validation status
Python syntax and local SQL/database smoke checks only; full Flask and frontend builds require dependencies unavailable in the generation environment. Live Turso is not tested. This is a development baseline, not deployment-ready.
