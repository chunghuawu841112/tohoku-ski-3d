# 東北雪場立體圖

安比高原、雫石、夏油高原、田澤湖、網張溫泉、奧中山高原的 3D 雪道圖。可安裝到手機主畫面、離線使用、顯示 GPS 位置。

## 啟用 GitHub Pages
Settings → Pages → Source 選 Deploy from a branch → Branch 選 `main`、資料夾選 `/ (root)` → Save。

## 更新
改了任何檔案後，把 `sw.js` 第一個常數 `V` 的編號加一，手機才會抓新版（開啟兩次後生效）。

## 官方開放狀況（自動）

`.github/workflows/status.yml` 在 11–5 月啟動一個持續執行的工作：日本時間 06:00–17:59 每小時讀一次五座官網，滿 5 小時就啟動下一個接手。結果放在 `status` 分支的 `status.json`，app 直接讀那裡。

- `tools/status.py` 讀安比、夏油、田澤湖、奧中山高原；`tools/sz.py` 用瀏覽器在雫石官網照順序排隊，最多等 15 分鐘。
- 網張溫泉官網回覆 403（不接受自動讀取），所以不讀，app 放官網連結，並讓使用者自己點選當天有開的（只存在手機，隔天清空）。
- 讀不到的雪場會保留上一次的內容和時間，錯誤寫在 `log`。
- 每天第一次啟動靠 GitHub 排程，可能會晚。
- 立刻更新：Actions → Resort status → Run workflow。
- 停用：Actions → Resort status → 右上角 ⋯ → Disable workflow，再取消執行中的那一個。
- `data/status.json` 只是第一次開啟時的備用。

## 資料來源
- 地形：國土地理院「地理院タイル（標高タイル）」加工製作
- 雪道與纜車座標：© OpenStreetMap contributors，ODbL 1.0
- 山林與雪道外觀：國土地理院空拍圖（地理院タイル 全国最新写真）轉成雪季樣子，存在 `img/`；遠山與田澤湖取自同院標高タイル
- 停車場：位置取自 OpenStreetMap 與地理院空拍，費用與車位取自官網等
- 餐廳：位置取自 OpenStreetMap，菜單取自官網與媒體報導（2026-12-25、27 查詢）
- 天氣：Open-Meteo（CC BY 4.0，非商業免費）
- 3D：three.js r128（MIT）

非官方地圖。樹木與雪道寬度為示意，開放狀況與安全指示以各雪場官方和現場為準。
