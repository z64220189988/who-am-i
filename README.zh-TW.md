# who-am-i

[English](README.md) · **繁體中文**

心理測驗問的是你「以為」自己是誰；**`who-am-i` 讀的是你平常對 AI 講過的每一句真話**——把這幾個月在 Claude、ChatGPT、Gemini、Codex、Cursor 留下的紀錄撈出來，還原你真實的思考方式、決策節奏跟說話語氣。

整個流程全在自己電腦上跑，除了你本來就在用的那個 AI，不會把資料傳去任何地方。

👉 **[線上展示頁（繁體中文）](https://z64220189988.github.io/who-am-i/zh-TW.html)** · **[Live Demo (English)](https://z64220189988.github.io/who-am-i/)**

![紫色星系首頁預覽](docs/hero.zh-TW.png)

## 安裝

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.sh | sh
```

**Windows（PowerShell）**

```powershell
irm https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.ps1 | iex
```

只要有 Python 3.8 以上就能跑，不用另外裝任何套件。支援 **Claude Code、Codex CLI、Gemini CLI、Google Antigravity、Cursor、GitHub Copilot CLI**。

## 使用方式

```text
/who-am-i
```

*（Codex CLI 請輸入 `$who-am-i`。）*

啟動後一次問兩題：要直接掃電腦裡全部本機對話，還是順便匯入 Claude／ChatGPT／Gemini 網頁版紀錄或指定資料夾；「最常講的詞」要不要略過髒話、語助詞、快捷指令（預設三個都略過）。跑完幾分鐘後，瀏覽器會自動打開成品頁。

之後累積了新對話，想只補讀新增的部分：

```text
/who-am-i-sync
```

## 產出內容

- **零 AI 額度本機統計**：純 Python 先算出 24 小時出沒曲線、夜貓比例、主題分布，以及跨整句與空白切詞的真實高頻口頭禪；髒話、語助詞、快捷指令預設不放上頁面；想改就跟 AI 講一聲，它用本機資料重新產生頁面，不用重跑。
- **哲理金句牆**：讀過所有對話後，只挑你對事情的主張（表態、下定義、取捨、因果站哪邊），改寫成講給訪客聽的一句話；候選每句附上你的原話，你自己挑要放哪幾句。中文、英文各有一份語言包放好壞例子。

![情境與哲理金句牆](docs/quotes.zh-TW.png)

- **五大人格 × 看行為的 MBTI**：五大人格 30 題照公開的 IPIP-NEO 人格面向、MBTI 24 題照四組偏好，都改寫成對話裡看得到的行為；對話裡看不出來的題目標「看不出來」、不計分，不會被當成低分。

![五大人格與 MBTI 卡片](docs/mbti.zh-TW.png)

- **4:5 分享海報圖**：一鍵存成適合傳群組、發限動或放進個人主頁的圖檔。

<img src="docs/card.zh-TW.png" alt="分享海報卡" width="360">


## 支援來源

| 來源 | 讀取方式 |
|---|---|
| Claude Code、Codex CLI、Cursor、Gemini CLI、Google Antigravity | 自動掃描本機紀錄 |
| Claude、ChatGPT、Gemini 網頁版 | 匯入官方匯出壓縮檔 |
| 個人筆記或專案資料夾 | 你有指定才讀 |

## 隱私

- 全部在本機執行，產出都存在 `~/who-am-i/`。
- **只抓你的發言**：AI 回覆、工具輸出與貼上的大段 log 都會在進分析前被濾掉。
- API 金鑰、密碼、token、email、卡號會先自動遮罩。
- 哪些來源或專案不想算進去，開跑前隨時排除。

## 運作方式

1. `whoami.py`（純 Python 標準函式庫）抽出使用者的對話、過濾敏感字詞、本機算好統計數據，按月份整理成純文字檔。
2. AI 從頭讀過每一份紀錄，整理出 `data.json` 並核對原話出處。
3. 單一靜態樣板把資料直接渲染成 `profile.html`。每跑一次都另存一份在 `runs/`（資料夾用日期時間命名），舊的不會被蓋掉，頁面名字旁邊的日期選單可以切回之前的版本。

## 測試

```bash
python tests/test_readers.py
```

## 授權

MIT
