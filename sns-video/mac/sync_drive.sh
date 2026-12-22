#!/bin/bash
# AMINOEL SNS動画:Google Drive(パソコン版)と作業フォルダの同期
#
#   取り込み:Drive「AMINOEL SNS公開用素材」 → ~/AMINOEL-SNS/01_元素材   (コピーのみ)
#   書き出し:~/AMINOEL-SNS/03_公開用        → Drive「AMINOEL SNS編集済み動画」
#
# 元素材フォルダには一切書き込みません(削除・上書き・移動なし)。
# 使い方:  bash sync_drive.sh            取り込みと書き出しの両方
#          bash sync_drive.sh pull       取り込みだけ
#          bash sync_drive.sh push       書き出しだけ
set -euo pipefail

ACCOUNT="${AMINOEL_DRIVE_ACCOUNT:-info@aminoel.com}"
SRC_NAME="AMINOEL SNS公開用素材"
OUT_NAME="AMINOEL SNS編集済み動画"
WORK="${AMINOEL_WORK:-$HOME/AMINOEL-SNS}"

DRIVE="$HOME/Library/CloudStorage/GoogleDrive-$ACCOUNT"
[ -d "$DRIVE" ] || { echo "パソコン版Google Driveが見つかりません: $DRIVE"; exit 1; }
MYDRIVE=""
for n in "マイドライブ" "My Drive"; do [ -d "$DRIVE/$n" ] && MYDRIVE="$DRIVE/$n"; done
[ -n "$MYDRIVE" ] || { echo "マイドライブが見つかりません: $DRIVE"; exit 1; }

SRC="${AMINOEL_SRC:-$MYDRIVE/$SRC_NAME}"
OUT="$MYDRIVE/$OUT_NAME"
[ -d "$SRC" ] || { echo "素材フォルダが見つかりません: $SRC"; exit 1; }
[ "$OUT" != "$SRC" ] || { echo "書き出し先が元素材フォルダと同じです。中止します。"; exit 1; }

mkdir -p "$WORK/01_元素材" "$WORK/02_編集中" "$WORK/03_公開用" "$WORK/logs"
LOG="$WORK/logs/sync_$(date +%Y%m%d).log"
mode="${1:-all}"

pull() {
  echo "[$(date '+%F %T')] 取り込み開始: $SRC" | tee -a "$LOG"
  # 画像・動画だけをコピー。--delete は使わない(Drive側で消してもローカルのコピーは残る)
  rsync -rt --include='*/' \
    --include='*.[mM][oO][vV]' --include='*.[mM][pP]4' --include='*.[mM]4[vV]' \
    --include='*.[jJ][pP][gG]' --include='*.[jJ][pP][eE][gG]' --include='*.[pP][nN][gG]' \
    --include='*.[hH][eE][iI][cC]' --include='*.[wW][eE][bB][pP]' \
    --exclude='*' "$SRC/" "$WORK/01_元素材/" 2>&1 | tee -a "$LOG"
  # ローカルのコピーも書き込み禁止にして、誤って編集しないようにする
  find "$WORK/01_元素材" -type f -exec chmod a-w {} + 2>/dev/null || true
  echo "[$(date '+%F %T')] 取り込み完了" | tee -a "$LOG"
}

push() {
  mkdir -p "$OUT"
  echo "[$(date '+%F %T')] 書き出し開始: $OUT" | tee -a "$LOG"
  rsync -rt --exclude='*_preview*' --exclude='.*' "$WORK/03_公開用/" "$OUT/" 2>&1 | tee -a "$LOG"
  echo "[$(date '+%F %T')] 書き出し完了" | tee -a "$LOG"
}

case "$mode" in
  pull) pull ;;
  push) push ;;
  all)  pull; push ;;
  *) echo "使い方: $0 [pull|push|all]"; exit 2 ;;
esac
