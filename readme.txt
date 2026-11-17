App: reading_pipeline (2P Reading)
Chức năng: Gom kiến thức → chunk 1-5 phút → gửi đều đặn qua Telegram → track progress + streak
Trạng thái: active (Phase 1 — DB schema + ingest; n8n delivery anh tự build)
Path: ~/docker/reading_pipeline/ (docs) + ~/docker/reading_contract.md + ~/docker/postgres/initdb/
Cách chạy: Không có container riêng — dùng Postgres chung (schema `reading`), Hermes skill, n8n delivery
URL: gửi qua Telegram bot hiện có (delivery do n8n lo)
DB: schema `reading` trong Postgres chung (user admin, db main) — không thêm container

Components:
  - Schema: ~/docker/postgres/initdb/001_reading_schema.sql (6 bảng + view next_chunk + trigger touch_streak)
  - Contract: ~/docker/reading_contract.md — queue/mark_read/ingest/chunk_generate cho n8n
  - Bridge: Hermes API server platform — 127.0.0.1:8642 (env API_SERVER_ENABLED=true, API_SERVER_PORT=8642).
    Chỉ chat completions (OpenAI-compatible), KHÔNG có route /ingest/* — skill ghi DB trực tiếp.
  - Skill: hermes-agent/skills/productivity/knowledge_ingest — psycopg2 ghi DB trực tiếp → 172.18.0.8:5432
  - e2e test: ~/docker/postgres/initdb/003_reading_e2e_test.sql — đã verify, DB sạch

Dependencies:
  - hermes reach postgres qua 172.18.0.8:5432 (trên 9router_default)
  - n8n reach postgres qua 172.21.0.5:5432 (chỉ trong n8n_default — không reach hermes/9router_default)
  - Host gateway 172.18.0.1 KHÔNG reachable từ container — không dùng

Ghi chú:
  - Nguồn sự thật duy nhất là DB; n8n chỉ SELECT next_chunk + ghi progress; streak tự đúng qua trigger touch_streak.
  - Chỉ source 'callback'/'reply' kích hoạt streak — auto-mark không phá streak.
  - .env (nếu tạo) phải chmod 600; POSTGRES_PASSWORD config từ env.
Known issues:
  - 9router 401 issue (tồn đọng, chưa fix): mọi LLM calls (chunking, scoring, topic-ingest) bị ảnh hưởng.
  - n8n delivery + Telegram interaction chưa build (anh tự build theo contract).
