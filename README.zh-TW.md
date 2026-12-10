# who-am-i

[English](README.md) · **繁體中文**

人格測驗問的是你「覺得」自己是誰。**who-am-i 讀的是你真的講過的話**：你這幾個月跟 Claude、ChatGPT、Gemini、Codex、Cursor 講過的每一句，從裡面看出你實際上是怎樣的人。

打一個指令。除了你本來就在用的那個 AI，資料不會傳到任何地方。做出來長這樣：

![範例網頁：人格畫像、內在驅動力、真實張力](docs/hero.zh-TW.png)

最多人截圖的是這一塊：從對話推出來的 MBTI，每個面向都附上你自己講過的原話，還能跟你測驗測出來的結果對照：

![從對話推出的 MBTI 跟測驗結果對照](docs/mbti.zh-TW.png)

*（上面是虛構人物的範例資料。下載後可以打開[完整範例網頁](examples/demo.zh-TW.html)。）*

## 會得到什麼

- **人格畫像**：推動你的是什麼、你身上互相拉扯的兩股力量、你實際上一步一步怎麼做決定。
- **五大人格雷達圖**：心理學界最常用的人格模型。
- **看行為、不看自評的 MBTI**：每個面向偏哪邊、偏多少，附上你講過的原話。點一下你測出來的型，就會顯示兩邊差在哪。
- **主題和編年史**：你最常聊什麼，人生和想法在哪裡轉彎。
- **`for-ai.md`**：一頁的自我介紹，新開 AI 對話時丟給它，它就知道怎麼跟你合作。
- **主題筆記**：照主題整理的時間軸，記錄你試過什麼、哪裡出問題、後來改變了什麼想法，以後要查「之前討論過什麼」就從這裡找。

## 安裝

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.sh | sh
```

**Windows（PowerShell）**

```powershell
irm https://raw.githubusercontent.com/z64220189988/who-am-i/main/install.ps1 | iex
```

也可以直接跟你的 AI 說：「幫我從 github.com/z64220189988/who-am-i 安裝 who-am-i 的 skill」。

需要 Python 3.8 以上，不用另外裝套件。可以在 **Claude Code、Codex CLI、Gemini CLI、Google Antigravity、Cursor、GitHub Copilot CLI** 裡當 skill 用。

## 使用

```
/who-am-i
```

（Codex 裡打 `$who-am-i`。）它只問一題：

1. **直接開始**：讀電腦裡找得到的全部 AI 對話，幾分鐘後自動打開你的網頁。
2. **自己選範圍**：選要讀哪些來源、加入 Claude／ChatGPT／Gemini 網頁版的對話、加一個筆記資料夾，或排除不想被讀的專案。

加網頁版對話的時候，AI 會自己打開匯出頁面幫你按。按不下去的地方，像是要登入、要去信箱點下載連結，它會停下來告訴你接下來要按哪裡。

之後想把新講的話補進去：

```
/who-am-i-sync
```

它會列出每個來源多了幾則新訊息，你把這陣子沒用的取消勾選，它只讀新增的部分；你這個人真的有變，才會更新網頁。

## 讀哪些地方

| 來源 | 怎麼讀 |
|---|---|
| Claude Code、Codex CLI、Cursor、Gemini CLI、Google Antigravity | 自動在電腦裡找 |
| Claude、ChatGPT、Gemini 網頁版 | 官方的「匯出資料」檔案，AI 會帶你做完 |
| 你自己的資料夾（筆記、履歷、日記） | 你有加才讀 |

## 隱私

- 全部在你的電腦上跑，存在 `~/who-am-i/`。這個工具不會上傳任何東西。
- 只讀**你**講的話，不讀 AI 的回答、工具輸出或你貼上的長篇內容。
- 看起來像密碼、API 金鑰、token、email、卡號的內容，在 AI 讀之前就先刪掉。
- 網頁上會列出這次讀了哪些來源。選「自己選範圍」就能把任何來源或專案排除在外。
- 執行這個 skill 的 AI 會讀你的訊息來寫畫像，請用你本來就放心讓它看這些對話的那個 AI。

## 怎麼做到的

1. `whoami.py`（純 Python，不用裝套件）從各家工具的紀錄和匯出檔裡只抽出你講的話，修掉貼上的長文和機密，切成一個月一份。
2. 你的 AI 讀完每一份、做筆記，寫出 `data.json`：畫像、分數、原話。每一句原話都會逐字比對，確定真的是你講的。
3. 固定的網頁樣板把 `data.json` 變成 `profile.html`。AI 只負責填資料，所以每個人的網頁長得一樣，版面也不會壞。

## 測試

```bash
python tests/test_readers.py
```

## 授權

MIT
