-- ============================================================================
-- 開帳（每個資料庫只做一次）
-- 給誰貼：<專案>（代號 <ref>）的 SQL 執行介面，整段一次貼
-- 做什麼：建 db_identity（這個庫是誰）與 module_migrations（模組遷移帳本），登錄已經跑過的舊遷移
-- ============================================================================
BEGIN;

DO $$
BEGIN
  IF to_regclass('public.db_identity') IS NOT NULL THEN
    RAISE EXCEPTION '這個庫已經開過帳（db_identity 已存在），不用再貼';
  END IF;
  -- 用一張這個專案一定有、別的專案沒有的表確認沒貼錯庫
  IF to_regclass('public.<這個專案特有的表>') IS NULL THEN
    RAISE EXCEPTION '貼錯資料庫：找不到 <這個專案特有的表>';
  END IF;
END $$;

CREATE TABLE public.db_identity (
  project    TEXT PRIMARY KEY,
  only_row   BOOLEAN NOT NULL DEFAULT true UNIQUE CHECK (only_row),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE public.db_identity ENABLE ROW LEVEL SECURITY;
INSERT INTO public.db_identity (project) VALUES ('<專案代號>');

CREATE TABLE public.module_migrations (
  id         TEXT PRIMARY KEY CHECK (id ~ '^[a-z][a-z0-9]*_[0-9]{4}$'),
  module     TEXT NOT NULL CHECK (module ~ '^[a-z][a-z0-9]*$'),
  applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  adopted    BOOLEAN NOT NULL DEFAULT false,
  note       TEXT
);
ALTER TABLE public.module_migrations ENABLE ROW LEVEL SECURITY;

-- 已經跑過的舊遷移（舊檔名照原樣記在 note，之後新檔一律用 <模組>_NNNN 命名）
INSERT INTO public.module_migrations (id, module, adopted, note) VALUES
  ('<模組>_0001', '<模組>', true, '<舊檔名>')
  -- , ('<模組>_0002', '<模組>', true, '<舊檔名>')
;

COMMIT;

SELECT '✅ 開帳完成' AS 結果,
       (SELECT project FROM public.db_identity) AS 專案,
       (SELECT count(*) FROM public.module_migrations) AS 已登錄遷移數;
