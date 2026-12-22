# SNS縦型動画の制作の仕組み(AMINOEL BEAUTY ACADEMY)

TikTok・Instagramリール・YouTube Shorts向けの縦型動画(1080×1920、15〜30秒、BGMなし)を、
**公開許諾済みの素材だけ**から作るための仕組みです。

## 全体の流れ

1. **素材を置く**(人):Google Driveの「AMINOEL SNS公開用素材」に、公開してよい写真・動画だけを入れる。
   あわせて素材台帳(下記)に1行ずつ記入する。
2. **素材を集める**(Claude):Google Driveのコネクタで台帳を読み、「公開許諾:済」の素材だけを
   `projects/<案件>/media/` に取り込む。許諾が「済」でない素材は取り込まない。
3. **台本を作る**(Claude):`projects/<案件>/manifest.json` に場面ごとの文字(日本語・英語・スペイン語)と、
   使う素材・出典を書く。日程・締切・LINEのURLは、確認が取れたものだけを使う。
4. **確認用を書き出す**(Claude):`python3 sns-video/render.py <manifest>`
   → 未確認の項目があると、画面に「確認用・公開不可」の透かしと、未確認の内容が表示される。
5. **確認する**(人):確認用の動画を見て、OKか修正かを伝える。
6. **公開用を書き出す**(Claude):`python3 sns-video/render.py <manifest> --publish`
   → 次のどれかが残っていると止まって、書き出さない。
   - 素材の公開許諾が未確認、または出典が未記入
   - 公式LINEのURLが未確認
   - 日程などの情報が未確認
   - 長さが15〜30秒の範囲外
7. **予約する**(Claude):Metricoolで既存の予約と重ならない日時を確認し、日時と本文の確認をもらってから予約する。

## 素材台帳(Google スプレッドシートを推奨)

Driveの同じフォルダに置き、1素材1行で記入します。

| ファイル名 | 講座 | 部位・内容 | 公開許諾 | 許諾の確認者・日付 | 写っている人の同意 | 使ってよいSNS | 備考 |
|---|---|---|---|---|---|---|---|
| abdomen_01.mp4 | BODY SCULPTING | 腹部・手の密着 | 済 | Amy 2026/12/xx | 済 | 全SNS | 全工程は映さない |

## 制作ルール

- デザイン:黒地にシャンパンゴールド(明朝体:Shippori Mincho、本文:Noto Sans JP。どちらもSIL OFLで商用利用可)
- 文字はSNSの操作ボタンに隠れない範囲にだけ配置する
- 音声トラックは入れない(BGMなし)。音源を使う場合は、権利確認済みのものを別途決めてから
- 施術の全工程は見せない
- 最後の場面は公式LINEへの受講相談の案内にする
- 天空睡眠®・ストレスリリーブ®の「®」は消さない(`AMY_BRAND_RULES.md` を参照)

## 天空睡眠® 2027年1月講習(確定情報)

| 会場 | 申込締切 | 定員 |
|---|---|---|
| 東京・目黒 | 2026年12月29日 | 6名 |
| 熊本 | 2026年12月31日 | 6名 |

旧締切の「1月5日」は使わない。

## Mac + パソコン版Google Drive での自動化

パソコン版Google Driveのファイルは `~/Library/CloudStorage/` の中にあり、この場所はClaudeに直接共有できません。
そこでMac上の `sync_drive.sh` が、元素材を作業フォルダへ**コピー**します。

```
Google Drive「AMINOEL SNS公開用素材」   ← 元素材(読むだけ。変更・削除しない)
        │ sync_drive.sh pull(コピー)
        ▼
~/AMINOEL-SNS/
  ├─ 01_元素材/   コピー(書き込み禁止にしてある)
  ├─ 02_編集中/   確認用の動画など
  ├─ 03_公開用/   OKが出た公開用の動画
  ├─ projects/    台本(manifest.json)
  ├─ tools/       render.py・sync_drive.sh
  └─ logs/
        │ sync_drive.sh push(確認用 *_preview は送らない)
        ▼
Google Drive「AMINOEL SNS編集済み動画」 ← 公開用だけを保存する別フォルダ
```

- `mac/sync_drive.sh`:取り込み(pull)と書き出し(push)。10MBを超える動画もそのまま扱える
- `mac/com.aminoel.sns-sync.plist`:30分ごとに同期する設定(launchd)
- 共有設定は変えない。Metricoolへの動画の受け渡しは、MetricoolにGoogle Driveを連携して行う

## 4講座の自動化の段階

1. 素材の取り込み(Mac同期)… 今回
2. 講座ごとの台本テンプレート(天空睡眠®/ストレスリリーブ®/フェイシャル/BODY SCULPTING)
3. 確認用の書き出し → 人の確認 → 公開用の書き出し
4. Metricoolで既存の予約と重ならない日時を割り当て(TikTok 週4/リール 週3/Shorts 週3)
5. 日時と本文の確認を受けてから予約

予約は、どの段階になっても人の確認を受けてから行う。
