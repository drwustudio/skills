# A 類：程式繪製

## 共同規則

- 顏色只用品牌規範的 CSS 變數，例如 `var(--brand-primary)`；專案還沒有變數就先在全域 CSS `:root` 建好（色碼抄自品牌規範），再引用。
- 深色模式：有深色主題的專案，在對應的變數區塊重新定義，圖形自動跟著換。
- 裝飾性圖形：`aria-hidden="true"`、SVG 加 `focusable="false"`、`<img>` 用 `alt=""`。
- 放在文字後面的背景，確認文字對比仍達 WCAG AA（一般文字 4.5:1）；不夠就加半透明遮罩。
- 先選最輕的技術：CSS > SVG > Canvas > 向量動畫檔。

| 需求 | 技術 |
|---|---|
| 漸層、光暈、網格、斜線底紋 | CSS（`linear-gradient`、`radial-gradient`、`repeating-linear-gradient`） |
| 波浪分隔、品牌圖形、圖示、網點／幾何 pattern | SVG（inline 或 `.svg` 檔） |
| 粒子、流動波紋、跟滑鼠互動、大量物件動畫 | Canvas 2D（`requestAnimationFrame`） |
| 設計師已做好的動畫 | 向量動畫檔（需要播放器套件，先做安全審查並問使用者） |

## 動態底圖必守

1. `prefers-reduced-motion: reduce` 時停在靜止畫面（只畫一格）。
2. 元素不在畫面內（`IntersectionObserver`）或分頁隱藏（`document.visibilityState === 'hidden'`）時暫停。
3. Canvas 依 `devicePixelRatio` 設定解析度，上限 2，避免手機過熱。
4. 視窗大小改變時重新計算尺寸（`ResizeObserver` 或節流過的 `resize`）。
5. 手機上粒子數量、動畫幅度減半；目標 60fps，低階機不掉到 30 以下。
6. 動畫只讀 CSS 變數取色（`getComputedStyle(el).getPropertyValue('--brand-primary')`），主題切換時重讀。
7. 不要讓動態背景搶走內容的注意力：速度慢、對比低、只用 1～2 個品牌色。

## 範本

### CSS 品牌漸層＋光暈

```css
.hero-bg {
  background:
    radial-gradient(60% 50% at 80% 20%, color-mix(in srgb, var(--brand-accent) 35%, transparent), transparent 70%),
    linear-gradient(135deg, var(--brand-primary), color-mix(in srgb, var(--brand-primary) 70%, black));
}
```

### SVG 波浪分隔

```html
<svg class="divider" viewBox="0 0 1440 80" preserveAspectRatio="none" aria-hidden="true" focusable="false">
  <path d="M0,40 C240,80 480,0 720,40 C960,80 1200,0 1440,40 L1440,80 L0,80 Z" fill="var(--brand-surface)"/>
</svg>
```

### SVG 網點底紋

```html
<svg width="0" height="0" aria-hidden="true" focusable="false">
  <defs>
    <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.5" fill="var(--brand-primary)" opacity=".15"/>
    </pattern>
  </defs>
</svg>
<svg class="bg-dots" aria-hidden="true" focusable="false"><rect width="100%" height="100%" fill="url(#dots)"/></svg>
```

### Canvas 動態底圖骨架

```js
export function mountWaveBg(canvas) {
  const ctx = canvas.getContext('2d');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let w = 0, h = 0, t = 0, raf = 0, visible = true, color = '';

  const readColor = () => { color = getComputedStyle(canvas).getPropertyValue('--brand-primary').trim(); };
  const resize = () => {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  };
  const draw = () => {
    ctx.clearRect(0, 0, w, h);
    ctx.globalAlpha = 0.18; ctx.fillStyle = color;
    for (let k = 0; k < 3; k++) {
      ctx.beginPath(); ctx.moveTo(0, h);
      for (let x = 0; x <= w; x += 8) ctx.lineTo(x, h * 0.6 + Math.sin(x / 180 + t + k) * 24 * (k + 1));
      ctx.lineTo(w, h); ctx.closePath(); ctx.fill();
    }
  };
  const loop = () => { t += 0.006; draw(); raf = requestAnimationFrame(loop); };
  const start = () => { if (!raf && visible && !reduce.matches && document.visibilityState === 'visible') loop(); };
  const stop = () => { cancelAnimationFrame(raf); raf = 0; };

  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? start() : stop(); });
  const ro = new ResizeObserver(resize);
  const onVis = () => (document.visibilityState === 'visible' ? start() : stop());
  const onMotion = () => (reduce.matches ? (stop(), draw()) : start());

  readColor(); resize(); io.observe(canvas); ro.observe(canvas);
  document.addEventListener('visibilitychange', onVis);
  reduce.addEventListener('change', onMotion);
  start();

  return () => { stop(); io.disconnect(); ro.disconnect();
    document.removeEventListener('visibilitychange', onVis); reduce.removeEventListener('change', onMotion); };
}
```

在前端框架裡於元件掛載時呼叫 `mountWaveBg`，卸載時執行回傳的函式；`<canvas>` 加 `aria-hidden="true"`，用 CSS 鋪滿父層並放在內容後面（`position:absolute; inset:0; z-index:-1`）。主題切換時呼叫 `readColor()`。

### 向量動畫檔

- 專案已有播放器才直接用；沒有就先問使用者並看套件來源。
- 顏色改成品牌色；檔案太大先簡化。
- 一樣要尊重 `prefers-reduced-motion`。

## 驗收

- 桌機（1440 寬）與手機（375 寬）都看過，沒有破圖、溢出、文字看不清。
- 開啟「減少動態效果」時動畫停止。
- 用瀏覽器效能工具看動態底圖不會持續吃滿主執行緒。
- 色碼全部來自 CSS 變數（搜尋程式碼裡有沒有寫死的 `#` 色碼）。
