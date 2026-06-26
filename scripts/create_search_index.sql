-- Creates a full-text search index on entity_name in DS-AI_mock.
-- Run once in the BigQuery console before using the chatbot in production.
-- Enables SEARCH() queries instead of LIKE, avoiding full table scans.

CREATE SEARCH INDEX IF NOT EXISTS entity_name_idx
ON `data-ai-mentorship-2026.movies.DS-AI_mock`(entity_name);
