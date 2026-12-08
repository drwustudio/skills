-- ============================================================================
-- <模組>_<NNNN>_<name>（等級 A／B／C 擇一）
-- 給誰貼：<專案>（代號 <ref>）的 SQL 執行介面，整段一次貼
-- 做什麼：<一句話>
-- 前置：<上一號，例 shop_0007；沒有寫「無」>
-- ============================================================================
BEGIN;

-- ── 檢查區：任何一項不對就整份停下，不會改到東西 ──────────────────────────
DO $$
BEGIN
  IF to_regclass('public.db_identity') IS NULL
     OR (SELECT project FROM public.db_identity) IS DISTINCT FROM '<專案代號>' THEN
    RAISE EXCEPTION '貼錯資料庫：這份是給 <專案代號> 的';
  END IF;
  -- A、B 級才要下面兩段；C 級刪掉
  IF EXISTS (SELECT 1 FROM public.module_migrations WHERE id = '<模組>_<NNNN>') THEN
    RAISE EXCEPTION '<模組>_<NNNN> 已經執行過，不用再貼';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.module_migrations WHERE id = '<前置編號>') THEN
    RAISE EXCEPTION '要先執行 <前置編號>';
  END IF;
END $$;

-- ── B 級才要：先備份會被改到的表 ────────────────────────────────────────
-- CREATE TABLE public.backup_<YYYYMMDD>_<表名> AS SELECT * FROM public.<表名>;

-- ── 本體 ────────────────────────────────────────────────────────────────
-- <SQL 本體；模組只能動自己前綴的表>
-- C 級的 DELETE／UPDATE 加 RETURNING，讓結果看得到動了哪幾筆

-- ── 寫帳本（A、B 級；C 級刪掉）──────────────────────────────────────────
INSERT INTO public.module_migrations (id, module, note)
VALUES ('<模組>_<NNNN>', '<模組>', '<一句話>');

COMMIT;

-- ── 最後一列：給使用者截圖 ───────────────────────────────────────────────
SELECT '✅ <模組>_<NNNN> 完成' AS 結果
     -- , (SELECT count(*) FROM public.<表名>) AS <驗證數字>
;
