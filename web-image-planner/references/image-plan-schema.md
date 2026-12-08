# image-plan.json 欄位說明

位置：`<專案根目錄>/docs/image-plan/image-plan.json`。所有路徑都相對於專案根目錄，用 `/` 分隔。腳本預設以「目前目錄」為專案根目錄，可用 `--root` 指定。

## 頂層

| 欄位 | 必填 | 預設 | 說明 |
|---|---|---|---|
| `version` | ✅ | — | 固定 `1` |
| `project` | ✅ | — | 專案名稱 |
| `brand_source` | ✅ | — | 品牌規範檔路徑或說明，例如 `docs/brand-style.md` |
| `inbox` |  | `image-inbox` | 使用者放外部圖的資料夾 |
| `public_dir` |  | `public` | 靜態檔根目錄；純 HTML 專案填 `""` |
| `src_dirs` |  | `["src","app","components","pages","styles","content"]` | 要掃描、替換引用的程式碼資料夾；純 HTML 填 `["."]` |
| `defaults` |  | `{"quality":80,"max_kb":300,"focus":"center"}` | 每張的預設值 |
| `slots` | ✅ | — | 圖片清單 |

## slots[]

| 欄位 | 必填 | 說明 |
|---|---|---|
| `id` | ✅ | kebab-case 英文，唯一；最終檔名與 inbox 檔名都用它 |
| `page`、`section` | ✅ | 頁面路徑、區塊名稱 |
| `purpose`、`meaning` | ✅ | 用途、要傳達的意義（一句話） |
| `method` | ✅ | `A` 程式繪製／`B` 圖庫／`C` 本機模型／`D` 外部繪圖／`U` 使用者提供 |
| `reason` |  | 判斷理由 |
| `width`、`height` | B／C／D／U 必填 | 最終輸出像素 |
| `final` | B／C／D／U 必填 | 最終檔案，`.webp`，檔名必須是 `<id>.webp`，例如 `public/images/home/home-hero.webp` |
| `placeholder` | B／C／D／U 必填 | 佔位圖，與 `final` 同一個資料夾，例如 `public/images/home/home-hero.placeholder.svg` |
| `alt` | 非裝飾圖必填 | 台灣繁體中文，描述內容與意義；不要以「圖片」「照片」開頭 |
| `decorative` |  | `true` 表示純裝飾，程式碼要用 `alt=""` |
| `focus` |  | 裁切焦點：`center`／`top`／`bottom`／`left`／`right`／`top-left`／`top-right`／`bottom-left`／`bottom-right` |
| `max_kb`、`quality` |  | 覆寫預設值 |
| `status` |  | `planned` → `placeholder` → `done`（腳本會更新） |
| `source` | B 必填 | `site`、`url`、`author`、`author_url`、`license`、`license_url`、`downloaded` |
| `ingested` |  | 腳本寫入：回收日期、原始檔名、原始尺寸、輸出 KB、品質 |

A 類只需要 `id`、`page`、`section`、`purpose`、`meaning`、`method`、`reason`、`status`；實作位置可記在 `notes`。

## 建議的 max_kb

| 類型 | max_kb |
|---|---|
| 全幅 Hero（1920 寬） | 350 |
| 內容大圖（1200～1600 寬） | 250 |
| 卡片圖（800 寬以下） | 120 |
| 縮圖、頭像 | 60 |
