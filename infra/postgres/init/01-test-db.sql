-- Database terpisah untuk pytest (skemanya dihapus & dibuat ulang setiap sesi test).
CREATE DATABASE usk_test OWNER usk;
-- Database terpisah untuk Playwright e2e (skemanya dibuat ulang setiap run, lihat apps/web/playwright.config.ts).
CREATE DATABASE usk_e2e OWNER usk;
