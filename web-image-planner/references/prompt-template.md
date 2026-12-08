# D 類：外部繪圖 prompt

## 原則

- 每張一份完整 prompt，使用者可以直接整段貼上，不需要再補。
- 先寫中文規格（給使用者看懂、方便改），再附英文 prompt（貼給繪圖工具用；英文對多數繪圖模型比較穩定）。兩者內容要一致。
- 色碼、字體氣質、圖像風格全部抄品牌規範，並註明出處。
- 一定寫「留白位置」：網頁要在哪裡疊標題、按鈕，那裡就要乾淨、低對比。
- 一定寫「不要出現的東西」：至少包含文字、字母、浮水印、商標、簽名。
- 吉祥物、系列插圖：第一張定稿後，之後每張都請使用者附上定稿圖當參考，並在 prompt 寫「與參考圖同一角色、同一畫風」。
- 繪圖工具可輸出的比例有限：寫明目標尺寸，並請使用者選最接近的比例；回收時腳本會依 `focus` 裁切、縮放。

## 範本（prompts.md 裡每張一段）

```markdown
## home-hero｜首頁 Hero 主視覺

- 頁面／區塊：首頁 `/`｜Hero
- 要傳達的意義：專業但親切的在地品牌，第一眼覺得「可以信任、想多了解」
- 目標尺寸：1920×1080（16:9）；請選 16:9 或最接近的橫式比例，越大越好
- 留白位置：畫面左側 45% 留給標題與按鈕，保持乾淨的淺色背景；主體放右側 1/3
- 回收檔名：`image-inbox/home-hero.png`（或 .jpg／.webp）
- 品牌依據：docs/brand-style.md（主色 #1F4E79、輔色 #F2A541、背景 #FAF7F2；風格「溫暖、扁平、圓潤」）

### 中文規格
| 項目 | 內容 |
|---|---|
| 主體 | 一位年輕店主在明亮的小店櫃檯後微笑整理花束 |
| 構圖 | 橫式，主體在右側三分之一，視線朝左（帶向文字）；中景，腰部以上 |
| 風格 | 扁平向量插畫，柔和顆粒質感，圓潤造型，線條乾淨 |
| 色彩 | 主色 #1F4E79（深藍），輔色 #F2A541（琥珀），背景 #FAF7F2（暖白）；整體只用這三色與其深淺 |
| 光線／氛圍 | 柔和自然光，溫暖、平靜 |
| 留白 | 左側 45% 為乾淨的暖白背景，無物件 |
| 不要出現 | 任何文字、字母、數字、浮水印、商標、簽名；寫實照片感；雜亂背景；多餘手指 |

### English prompt（直接貼）
Flat vector illustration with soft grain texture and rounded shapes. A young shop owner smiling while arranging a bouquet behind the counter of a bright small shop, waist-up, positioned in the right third of the frame, looking toward the left. Wide 16:9 horizontal composition. The left 45% of the image is clean, empty warm off-white background (#FAF7F2) reserved for headline text. Limited color palette: deep navy #1F4E79, amber #F2A541, warm off-white #FAF7F2, plus their tints and shades only. Soft natural light, warm and calm mood, clean lines.
Avoid: any text, letters, numbers, watermark, logo, signature, photorealism, cluttered background, extra fingers.
```

## 給使用者的小提醒（寫在 prompts.md 開頭）

- 一次只生一張，滿意再生下一張；不滿意就直接回覆修改點（例如「主體再往右」「背景更乾淨」）。
- 系列圖：把已定稿的圖一起上傳，說「同一角色、同一畫風」。
- 下載原尺寸（不要截圖），檔名改成上面寫的 id，放進 `image-inbox/`。
- 若使用的方案需要另外付費，先停下來，不要自己升級。

## 佔位圖

Step 4 跑 `image_slots.py placeholders` 產生灰色 SVG 佔位圖，上面寫 id、目標尺寸、做法，例如「home-hero｜1920×1080｜D 外部繪圖」。頁面程式碼先引用佔位圖路徑（`placeholder` 欄位），並照最終規格寫好寬高與 alt，回收時只會換路徑。
