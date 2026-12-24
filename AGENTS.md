# GPA Question Parser

政府採購法題庫練習平台 — 純靜態網站（`docs/`，部署於 GitHub Pages），題庫由 Python CLI 從 PDF 匯出成 JSON。不需要伺服器或資料庫。

## 常用指令

```bash
uv sync --extra dev                                      # 安裝依賴，包含測試用的 pytest（建立 .venv）
uv run python -m src.ingestion.cli export --input ./data # 解析 PDF/DOCX → docs/questions.json、index.html 的類別與題數
python3 -m http.server -d docs 8000                      # 本機預覽（:8000）
uv run pytest tests/                                     # 執行測試
bash scripts/check-update.sh                             # 檢查工程會題庫是否有新版（0 沒有、1 有、2 檢查失敗）
```

## 架構

- `docs/` — GitHub Pages 網站：4 個 HTML 頁面、共用 `app.js`、`style.css`、`questions.json`
- `src/ingestion/` — PDF/DOCX 解析、`export` CLI、類別清單（`base.py` 的 `CATEGORIES`）
- `tests/` — pytest 測試（解析、匯出、四個頁面的共用標記）；`.github/workflows/test.yml` 在開 PR 和 push 到 `main` 時自動執行
- `scripts/check-update.sh` — 以 `downloaded_on` 查工程會題庫有無異動；`.github/workflows/check-question-bank.yml` 每週一排程執行，有新版時開 issue、檢查失敗時工作失敗

## 關鍵慣例

- 網站內所有連結與 fetch 都用相對路徑，因為 GitHub Pages 會把網站放在 `/<repo>/` 子路徑；例外是 `index.html` 的 canonical，用 https 絕對網址，Google 建議 canonical 用絕對路徑
- 題目以 `source_hash`（SHA256 of category + type + text，選擇題再加上 options）去重
- `export` 只取代本次匯入類別的題目，其他類別保留
- `index.html` 裡 `<!-- export:… -->` 標記之間的說明、類別和題數由 `export` 產生，要改就改 `src/ingestion/home_page.py` 再重跑，並和 `questions.json` 一起 commit；兩邊對不上時 `tests/test_site.py` 會失敗
- `export` 依檔名裡的類別名稱（`CATEGORIES` 的 `name`）對應類別，PCC 下載的原檔名不用改；每個類別記錄自己的 `downloaded_on`（檔案的修改時間），最上層的 `downloaded_on` 取各類別中最舊的，檢查新版以它為基準
- 題型代碼：`"tf"`（是非題）、`"mc"`（選擇題）
- 答案格式：`"O"/"X"`（是非）、`"1"/"2"/"3"/"4"`（選擇，選項文字為 `"(1) ..."`）
- 作答評分在瀏覽器端進行；本次練習存 sessionStorage，跨練習統計存 localStorage 的 `gpa_stats`
- 站台列（`.site-nav`）與頁尾（`.site-footer`）手抄自部落格 justmao.com，四個頁面要保持一致；部落格改版時只跟進連結，不跟進樣式
- 改 `style.css` 時把四個頁面的 `style.css?v=` 加一，因為它會被快取 4 小時

## Skill routing

When the user's request matches an available skill, ALWAYS invoke it using the Skill
tool as your FIRST action. Do NOT answer directly, do NOT use other tools first.
The skill has specialized workflows that produce better results than ad-hoc answers.

Key routing rules:
- Product ideas, "is this worth building", brainstorming → invoke office-hours
- Bugs, errors, "why is this broken", 500 errors → invoke investigate
- Ship, deploy, push, create PR → invoke ship
- QA, test the site, find bugs → invoke qa
- Code review, check my diff → invoke review
- Update docs after shipping → invoke document-release
- Weekly retro → invoke retro
- Design system, brand → invoke design-consultation
- Visual audit, design polish → invoke design-review
- Architecture review → invoke plan-eng-review
- Save progress, checkpoint, resume → invoke checkpoint
- Code quality, health check → invoke health
