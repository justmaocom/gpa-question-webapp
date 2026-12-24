# GPA Question WebAPP

政府採購法題庫練習平台。從公共工程委員會 (PCC) 公開題庫 PDF 解析題目，提供線上練習、即時回饋，以及跨練習弱項追蹤。

純靜態網站，部署在 GitHub Pages，不需要伺服器或資料庫。

## 功能

- **14 大類題庫** — 涵蓋政府採購法全生命週期，是非題與選擇題
- **隨機組卷** — 自選類別、題型與題數 (20/50/100/全部)，每次練習不重複
- **即時回饋** — 作答後立即顯示正確答案
- **弱項追蹤** — 跨練習統計各類別正確率，自動辨識弱項類別 (<80%)，一鍵針對弱項練習。記錄存在瀏覽器 localStorage，只限同一個瀏覽器
- **題目匯入** — CLI 工具解析 PDF/DOCX 格式題庫，輸出成 `docs/questions.json`，並更新首頁的類別與題數，重複執行結果不變

## 快速開始

```bash
# 1. 安裝依賴
uv sync

# 2. 把題庫 PDF 放進 data/，匯出成 docs/questions.json，並更新 docs/index.html 的類別與題數
uv run python -m src.ingestion.cli export --input ./data

# 3. 本機預覽
python3 -m http.server -d docs 8000
open http://localhost:8000
```

## 部署到 GitHub Pages

1. 匯出題庫並 commit `docs/questions.json` 和 `docs/index.html`（`data/` 不進版控，網站的題目只讀這個 JSON）
2. Push 到 `main`
3. GitHub repo → Settings → Pages → Source 選「Deploy from a branch」，Branch 選 `main`、資料夾選 `/docs`

網站會在 `https://<帳號>.github.io/<repo>/`。頁面之間都用相對路徑，放在子路徑下也能運作。

## 題目匯入

題庫來源為 PCC 公開的 PDF 檔案，放置於 `data/` 目錄。CLI 支援 PDF 與 DOCX 格式：

```bash
# 匯入 data/ 內所有檔案（依檔名裡的類別名稱對應類別，PCC 下載的原檔名即可）
python -m src.ingestion.cli export --input ./data

# 檔名不含類別名稱時，指定類別
python -m src.ingestion.cli export --input ./data/01 --category 1
```

每次匯出只取代這次匯入類別的題目，其他類別保留，所以可以一次匯入一個類別。

每個類別各自記錄 `downloaded_on`，取該類別檔案的修改時間（即下載日期）。最上層的 `downloaded_on` 是所有類別中最舊的一個：首頁頁尾會顯示「題庫於 YYYY 年 M 月 D 日下載並產出」，檢查新版也以它為基準。

### 檢查題庫是否有新版

```bash
bash scripts/check-update.sh
```

用 `downloaded_on` 去查工程會題庫的「更新日期」與「建立日期」，再比對總題數（抓刪題）。結束代碼：`0` 沒有新版、`1` 有新版、`2` 檢查本身失敗（工程會網頁改版或連不上）。

GitHub Actions（`.github/workflows/check-question-bank.yml`）每週一 09:00 自動執行一次，也可以在 Actions 頁面手動執行。有新版時會開一個標題為「題庫有新版」的 issue（已有未關閉的就不重複開），重新下載全部類別的 PDF 並 `export` 後關閉它即可（只匯入部分類別的話，基準日期不會前進，下次檢查仍會回報有新版）；檢查本身失敗時工作會失敗，GitHub 會寄信通知。repo 必須啟用 Issues 功能。

14 個類別對應的 PDF 檔案，來源為[公共工程委員會採購專業人員題庫](https://web.pcc.gov.tw/psms/plrtqdm/questionPublic/indexReadQuestion)：

| 類別 | 主題 |
|------|------|
| 01 | 政府採購全生命週期概論 |
| 02 | 政府採購法之總則、招標及決標 |
| 03 | 政府採購法之履約管理及驗收 |
| 04 | 政府採購法之罰則及附則 |
| 05 | 政府採購法之爭議處理 |
| 06 | 底價及價格分析 |
| 07 | 投標須知及招標文件製作 |
| 08 | 採購契約 |
| 09 | 最有利標及評選優勝廠商 |
| 10 | 電子採購實務 |
| 11 | 工程及技術服務採購作業 |
| 12 | 財物及勞務採購作業 |
| 13 | 道德規範及違法處置 |
| 14 | 錯誤採購態樣 |

## 架構

```
docs/                        # GitHub Pages 網站根目錄
├── index.html               # 選類別、開始練習
├── practice.html            # 作答與即時回饋
├── results.html             # 本次練習成績
├── weakness.html            # 跨練習弱項分析
├── app.js                   # 共用：練習記錄存取、GitHub 星數
├── style.css
├── avatar.svg               # 站台列與頁尾的 JustMao 頭像
└── questions.json           # 匯出的題庫（需自行產生並 commit）
src/ingestion/
├── cli.py                   # PDF/DOCX → questions.json 與首頁
├── home_page.py             # 把說明、類別與題數寫進 index.html
├── base.py                  # QuestionRecord、類別清單、合併邏輯
├── pdf_parser.py            # PDF 解析
└── doc_parser.py            # DOCX 解析
```

### 資料格式

`docs/questions.json`：

```json
{
  "categories": [{"id": 1, "name": "政府採購全生命週期概論", "downloaded_on": "2026-12-04"}],
  "questions": [
    {"category_id": 1, "question_type": "mc", "question_text": "...",
     "options": ["(1) ...", "(2) ...", "(3) ...", "(4) ..."], "correct_answer": "2"}
  ],
  "downloaded_on": "2026-12-04"
}
```

瀏覽器端儲存：

| 位置 | Key | 內容 |
|------|-----|------|
| sessionStorage | `practice_questions` | 本次練習抽到的題目 |
| sessionStorage | `practice_answers` | 本次作答 `{題目索引: {answer, correct}}` |
| localStorage | `gpa_stats` | 跨練習統計 `{sessions, categories: {id: {name, total, correct}}}` |

## 測試

```bash
uv sync --extra dev   # pytest 在 dev 這組依賴裡
uv run pytest tests/
```

測試涵蓋 PDF/DOCX 解析、`export` 匯出、四個頁面的站台列、頁尾連結與樣式表網址是否一致，以及首頁的類別、題數和 `questions.json` 是否相符。

## 技術棧

- **前端**: 靜態 HTML + Vanilla JS，部署於 GitHub Pages
- **解析**: pdfplumber, python-docx
- **Python**: 3.11+（只用於匯出題庫）

## License

MIT
