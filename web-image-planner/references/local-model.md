# C 類：本機繪圖模型

## 前提
- 確認有足夠的顯示卡，且本機已有可用的繪圖介面。沒有就改 D 或 A；不替使用者下載或安裝。
- 請使用者確認所用模型的授權允許商用。

## 產出

```
docs/image-plan/c-batch/
├── README.md      環境、模型、授權、怎麼跑、跑完放哪
├── prompts.json   每張的指令
└── 批次指令檔      只呼叫本機介面
```

## prompts.json

所有圖共用一段「風格錨點」，畫風才一致：

```json
{
  "model": "使用者指定的模型",
  "style_anchor": "flat vector illustration, soft grain texture, rounded shapes, limited palette",
  "negative": "text, letters, watermark, logo, signature, cluttered background",
  "defaults": { "seed": 12345 },
  "items": [
    { "id": "step-01", "width": 1024, "height": 768, "prompt": "a person filling a simple form on a phone" }
  ]
}
```

- 固定 seed 方便重跑；每張出幾個版本讓使用者挑。
- 挑好的那張改名成 `<id>.png` 放進 `image-inbox/`。
