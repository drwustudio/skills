# skills

AI 助理技能（Skill），以繁體中文撰寫。

| Skill | 做什麼 |
|---|---|
| [project-transfer](project-transfer/) | 換電腦或換人接手時，把專案知識整理進 repo，讓另一邊接得下去 |
| [db-migration](db-migration/) | 資料庫改動只用一種做法：一個需求一份 SQL，貼錯庫會自己停 |
| [web-image-planner](web-image-planner/) | 盤點網站每張圖、挑做法，圖放回來後自動裁切、壓縮、換路徑 |

## 使用方式

把要用的資料夾放進你的 AI 助理讀取技能的位置。使用前請先讀過內容與腳本。

## 注意

- `db-migration` 的範本要先填好自己的專案代號與資料表名稱，執行前請自行確認並備份。
- `web-image-planner` 的腳本需要 Python，處理圖片時另需影像處理套件。腳本會改寫專案裡的圖片引用路徑，請先用 `--dry-run` 預覽。
