# Mac上のClaude Codeセッションへの引き継ぎ

## 今回の作業
BODY SCULPTING MASSAGE 腹部・ウエスト編の**確認用動画**を作る。

- 使う動画:Google Drive「AMINOEL SNS公開用素材」の `E6B14ADF-C43A-4A66-A80A-81BE46B31EBC.mp4`(約22MB)
  - パソコン版Google Driveの場所:`~/Library/CloudStorage/GoogleDrive-info@aminoel.com/マイドライブ/AMINOEL SNS公開用素材/`
- 使ってよい画像:同じフォルダの `2027_Body_Sculpting_腹部_予告画像_縦型9x16.png`
- 台本:`sns-video/projects/body-sculpting-abdomen/manifest.json`(施術の動画を入れる場面を追加する)
- 書き出し:`sns-video/render.py`(確認用モード。`--publish` は使わない)

## 手順
1. `bash sns-video/mac/sync_drive.sh pull` で、元素材を `~/AMINOEL-SNS/01_元素材/` にコピーする(push は実行しない)
2. 動画の中身をコマ画像で確認し、次の点を報告する
   - 何が映っているか(腹部・ウエストの施術か)
   - 施術の全工程が映っていないか → 映っている場合は一部だけを切り出す
   - 顔など、写っている人が特定できる部分がないか
3. 動画の一部(数秒ずつ)を台本の場面に入れて、20〜30秒の確認用を書き出す
4. 書き出した動画は `~/AMINOEL-SNS/02_編集中/` に保存し、人に見せる

## 守ること
- Google Driveの元素材は**読むだけ**。変更・削除・移動しない。Driveの共有設定も変えない
- 動画・素材をGitHubに上げない(`sns-video/.gitignore` で media・output は除外済み)
- BGMなし(音声トラックを入れない。元動画の音声も外す)
- 黒×シャンパンゴールド、日本語・英語・スペイン語、「AMINOEL BEAUTY ACADEMY」の表記
- 公式LINEのURLは未確定なので入れない
- 開催日程は未確定なので入れない
- 自動同期の常時稼働(launchd)は設定しない
- Metricoolの投稿予約はしない(のちに予約するときは、既存の予約と重ならない日時にし、人の確認を受けてから)

## 確定情報(天空睡眠® 2027年1月講習)
- 東京・目黒:申込締切 2026年12月29日、定員6名
- 熊本:申込締切 2026年12月31日、定員6名
- 旧締切「1月5日」は使わない
