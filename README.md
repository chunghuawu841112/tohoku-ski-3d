# 東北雪場立體圖

安比高原、雫石、夏油高原、田澤湖的 3D 雪道圖。可安裝到手機主畫面、離線使用、顯示 GPS 位置。

## 啟用 GitHub Pages
Settings → Pages → Source 選 Deploy from a branch → Branch 選 `main`、資料夾選 `/ (root)` → Save。

## 更新
改了任何檔案後，把 `sw.js` 第一個常數 `V` 的編號加一，手機才會抓新版（開啟兩次後生效）。

`data/status.json` 是官方開放狀況的人工快照，改它不用動 `V`。

## 資料來源
- 地形：國土地理院「地理院タイル（標高タイル）」加工製作
- 雪道與纜車座標：© OpenStreetMap contributors，ODbL 1.0
- 天氣：Open-Meteo（CC BY 4.0，非商業免費）
- 3D：three.js r128（MIT）

非官方地圖。樹木與雪道寬度為示意，開放狀況與安全指示以各雪場官方和現場為準。
