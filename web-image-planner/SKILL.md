---
name: web-image-planner
description: |
  網站圖片規劃：盤點每個需要圖的位置，逐張判斷做法（A 程式繪製、B 免費圖庫、C 本機繪圖模型、D 外部繪圖工具），使用者確認後執行，最後回收圖片，替換佔位圖並檢查尺寸、檔名、壓縮與 alt。
  網站需要圖片、背景、動態底圖、插畫、主視覺時使用。
---

# 網站圖片規劃（web-image-planner）

## 定位

網站裡所有「圖」的總管：先盤點，再替每張圖挑最省錢、最一致、最好維護的做法，確認後才動手，圖回來後收尾驗收。

- 不負責：網站架構與版型、建立品牌規範（只讀、不自創）、影片製作。
- 加入任何新套件或外部程式前先做安全審查，使用者同意前不安裝。

## 工作資料夾

```
<專案根目錄>/
├── docs/image-plan/
│   ├── image-plan.json   圖片清單（腳本讀它）
│   ├── inventory.md      盤點表與判斷理由
│   ├── prompts.md        D 類繪圖指令
│   ├── c-batch/          C 類批次指令
│   └── CREDITS.md        圖庫來源與授權（腳本產生）
├── image-inbox/          做好的圖放這裡，檔名＝圖片 id
└── public/images/...     最終 WebP
```

格式見 `assets/image-plan.example.json` 與 `references/image-plan-schema.md`。

## 流程

### 0. 讀品牌規範與專案慣例
整理主色、字體、圖像風格、禁用元素，確認框架與靜態檔目錄。找不到品牌規範就停下來請使用者提供，不自己編色。檢查有沒有可用的顯示卡（決定 C 類可不可行）。

### 1. 盤點
逐頁逐區塊列出需要圖的位置：id（英文 kebab-case）、頁面、區塊、尺寸、用途、要傳達的意義。寫不出意義的位置，先問需不需要圖。⚠️ 使用者確認沒漏沒多才繼續。

### 2. 判斷
逐張判斷並寫一行理由，標準見 `references/decision-guide.md`。品牌自己的產品、店面、人物請使用者提供，不用別的圖冒充。

### 3. 詢問
先問整體：全部照建議／逐張選／只改幾張。要花錢的做法先說明費用並取得同意。⚠️ 全部確認後才執行。

### 4. 執行
- A：直接做完接進頁面（`references/program-drawn.md`）。
- B：給搜尋關鍵字、構圖要求、放置規格（`references/stock-photos.md`）。
- C：產出批次指令交給使用者執行（`references/local-model.md`）。
- D：寫完整繪圖指令（`references/prompt-template.md`）。

B、C、D 先放佔位圖讓版面成立：

```bash
python "<本技能資料夾>/scripts/image_slots.py" placeholders --plan docs/image-plan/image-plan.json
```

### 5. 回收
先加 `--dry-run` 預覽，有裁切或解析度不足的⚠️等使用者確認，再正式執行：

```bash
python "<本技能資料夾>/scripts/image_slots.py" ingest --plan docs/image-plan/image-plan.json --dry-run
```

腳本會依 id 對應檔案、裁切縮放（不放大）、轉 WebP、去除照片中繼資料、換掉程式碼裡的佔位圖路徑、檢查 alt、把原檔移到 `_processed/`、產生報告。有圖庫照片再跑 `credits`，最後跑 `audit`。

腳本需要影像處理套件；沒裝時會停下來，不自動安裝。

## 規則

- 顏色與字體照品牌規範。
- 圖庫照片記錄來源、作者、授權。
- alt 用台灣繁體中文描述內容與意義，由人審過；純裝飾圖用 `alt=""`。
- 檔名全小寫英文、`.webp`、與 id 一致。
- 首屏主視覺不延遲載入，其他圖延遲載入；每張圖給寬高。
- 圖裡不放要讀的文字，文字用網頁疊上去。
- AI 生成的圖依適用的規定標示；不用它冒充實拍或真實案例。
- 不刪除使用者的原始圖檔。
