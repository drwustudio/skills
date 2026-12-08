# 範本

## README.md

```markdown
# 接手說明：<專案名>
## 這個專案是什麼（三句內）
## 你的角色（做什麼、誰核准合併）
## 讀檔順序
## 文件索引
| 要做的事 | 先讀 |
## 絕對不能做
```

## RULES.md

```markdown
| 規則 | 內容 | 來源 |
|---|---|---|
```
分組：溝通、開發流程、審查、資料庫、資安、文件、產品。每條一句話。

## ENVIRONMENT.md

- 版本：執行環境、套件管理器、主要框架。
- 指令：安裝、開發、測試、檢查、建置。
- 環境變數：`| 變數 | 用途 | 設在哪 |`（只有名稱）。
- 部署與資料庫：誰能操作。
- 路徑對照：`| 用途 | 交出方 | 接手方 |`。

## CAPABILITIES.md

- 技能：`| 名稱 | 用途 | 來源 |`。
- 要自己安裝或登入的工具：`| 工具 | 用途 | 狀態 |`。

## HANDOFF.md

```markdown
| 日期 | 誰 | 分支 | 在做什麼 | 狀態 | 下一步 |
```

## STATUS.md

```markdown
| 階段 | 狀態 | 備註 |
|---|---|---|
## 缺少的資訊
## 卡住的事
## 下一步
```

## MANIFEST.json

```json
{
  "repo": "<owner>/<repo>",
  "commit": "<匯出時的版本>",
  "assets": [
    { "id": "rules", "type": "doc", "path": "docs/handover/RULES.md", "source": "<來源>", "status": "rewritten" }
  ],
  "notTransferred": [
    { "item": "帳號憑證與金鑰", "reason": "絕不移轉" }
  ]
}
```
`status`：copied（原樣）、rewritten（改寫）、linked（只放連結）、skipped（不移轉）。
