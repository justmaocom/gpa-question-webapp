#!/usr/bin/env bash
# 檢查工程會題庫在 docs/questions.json 的 downloaded_on 之後是否有異動。
# 結束代碼：0 沒有新版、1 有新版、2 檢查本身失敗（工程會網頁改版或連不上）。
#
# shortcut: 日期條件含下載當天，當天下載前的修改會一直被算成新版；隔天重新下載並匯出即可。
# shortcut: 以總題數比對抓刪題，工程會若出現重複題（本站會去重）會一直誤報；到時改記錄工程會總題數。
set -uo pipefail
cd "$(dirname "$0")/.."

U=https://web.pcc.gov.tw/psms/plrtqdm/questionPublic
E=${GITHUB_ACTIONS:+::error::}  # 在 Actions 裡把訊息標成錯誤註記
J=$(mktemp); trap 'rm -f "$J"' EXIT

read -r SINCE LOCAL < <(python3 -c "
import json; d = json.load(open('docs/questions.json'))
print(d['downloaded_on'].replace('-', '/'), len(d['questions']))") ||
    { echo "${E}讀不到 docs/questions.json 的 downloaded_on"; exit 2; }

H=$(curl -sS --fail -m 60 --retry 2 -A Mozilla/5.0 -c "$J" "$U/indexReadQuestion")
tok() { grep -o "name=\"$1\" value=\"[^\"]*\"" <<<"$H" | head -1 | cut -d'"' -f4; }
count() {
    curl -sS --fail -m 60 --retry 2 -A Mozilla/5.0 -b "$J" \
        -d "_csrf=$(tok _csrf)&randSesion=$(tok randSesion)&publicSearch=publicSearch&process=public&$1" \
        "$U/readQuestionForPublic" |
        grep -oE '共有<span[^>]*>[^<]*</span>筆資料' | sed 's/<[^>]*>//g' | tr -dc 0-9
}

MODIFIED=$(count "modifyDateStart=$SINCE")
CREATED=$(count "creatorDateStart=$SINCE")
REMOTE=$(count "question_yn=true&question_choose=true")

for n in "$MODIFIED" "$CREATED" "$REMOTE"; do
    [[ $n =~ ^[0-9]+$ ]] || { echo "${E}讀不到工程會的查詢筆數，網頁可能改版或擋了這個來源"; exit 2; }
done

echo "自 $SINCE 起：更新 $MODIFIED 題、新增 $CREATED 題；工程會總題數 ${REMOTE}／本站 $LOCAL"
if (( MODIFIED || CREATED || REMOTE != LOCAL )); then
    echo "題庫有新版"
    exit 1
fi
echo "題庫沒有新版"
