---
name: next-milestone
description: 自律フェーズ。docs/milestones.md の次のマイルストーンを実装し、試験項目書を作成して gate:milestone の PR を出すところまで進める。
---

# マイルストーンの実装

人間には確認を求めずに進める。止まってよいのは CLAUDE.md の「必ず止まること」に当たる場合と、
最後に G3 の PR を出したときだけである。

## 手順

1. **着手の確認**
   - `docs/milestones.md` を読み、状態が `未着手` の最初のマイルストーン M{n} を選ぶ
   - `gate:*` ラベルの付いた未マージの PR があれば着手しない（`/resume` に切り替える）
   - main を最新にし、ブランチ `m{n}-{短い英語名}` を作る。M{n} の状態を `実装中` にする

2. **実装**
   - 対象仕様の節を読み直す。仕様の記述を正とし、既存コードの都合で仕様を曲げない
   - 画面・UI を作るときは `docs/ui/README.md` と `docs/ui/snapshot/` を参考にする。仕様書と食い違う場合は仕様書に従い、違いを `仕様の解釈` に書く
   - 小さな単位でコミットする。ロジックは描画から分離し、自動テストを書く
   - 仕様に書かれていない判断をした箇所は、`仕様の解釈` として控えておく（PR 本文に書く）
   - `.claude/project.env` の `TEST_CMD` と `BUILD_CMD` が成功する状態を保つ
   - このマイルストーンで遊べるようになった操作・ルールを、`README.md` の「遊び方」に追記する

3. **自己点検**（CLAUDE.md の禁止事項に触れていないことも確認する）
   - 完了条件のうち、自動で確認できるものがすべてテストで確認されていること
   - 警告が増えていないこと
   - 可能なら、実行してスクリーンショットやログで起動と基本動作を確認する

4. **試験項目書**
   - `test-plan-writer` サブエージェントに M{n} を指定して `docs/test-plans/M{n}.md` を作成させる
   - 作成された項目のうち、自動テストで確認済みのものが「自動確認済み」に分けられていることを確認する
   - 下の「記入用シートの作成」に従って記入用シートを用意し、試験項目書の「記入用シート」に URL か `TSV` を書く

5. **G3 の PR**
   - `docs/milestones.md` の M{n} の状態を `確認待ち` にし、PR 番号と試験項目書へのリンクを記入する
   - push して PR を作成する（本文は `templates/github/pull_request_template.md` の形式に従う。`.github/` に配置済みならそちらを使う）
   - PR 本文には次を必ず書く
     - 遊び方（操作。入手と起動は「最新の確認依頼コメントのコマンドを実行する」と書く）
     - 試験項目書へのリンクと、結果の報告方法の要約（試験項目書は編集しない。
       シートが URL のときは、シートに記入して `/approve` か `/revise` だけをコメントする。
       TSV のときは、TSV を Google Sheets に貼り付けて記入し、K 列の文面をコメントする。
       どちらの場合も、シートを使わずに `×` と `-` の項目だけを直接書いてもよい。書き方の例を 1 つ載せる）
     - 仕様の解釈（Claude が仮に決めた点の一覧）
     - 既知の問題
   - `gate:milestone` ラベルを付ける
   - 人間に通知が届くよう、PR に下の「確認依頼コメント」を投稿する（ラベルが存在しない場合は通知コメントのみ）
   - 試験項目書の「対象ビルド」に、コメントに書いたコミット SHA を記入する

6. **終了**
   ここで作業を終える。次のマイルストーンには着手しない。

## 確認依頼コメント
人間はテスト用PCでこのコメントのコマンドをそのまま貼り付けて実行し、ビルドして遊ぶ。
手入力の誤りや、別のブランチ・古いコミットをビルドする誤りを防ぐため、次を守る。

- 対象はブランチ名ではなく、push 済みの**コミット SHA（完全な 40 桁）**で指定する
- 提出のたびに新しいコメントとして投稿する（PR 本文のコマンドは再提出のたびに古くなるため、本文には書かない）
- コマンドは `.claude/project.env` の `PLAY_SHELL` で動く書き方にする。1 行に 1 コマンドとし、`&&` で繋がない
  （Windows PowerShell 5.1 は `&&` を使えないため）
- `PLAY_DIR` が空のときは `cd` の行を省き、「テスト用の clone のフォルダで実行してください」と書く

````markdown
【Claude】確認をお願いします（M{n} / コミット {短い SHA}）

テスト用PCで、次をそのまま貼り付けて実行してください。
テスト用の clone で手元に加えた変更は破棄されます。

```{PLAY_SHELL}
cd {PLAY_DIR}
git fetch origin {ブランチ名}
git switch --detach --discard-changes {完全な SHA}
git log -1 --oneline
{PLAY_CMD}
```

`git log` の行に `{短い SHA}` と表示されることを確認してください。
試験項目書: {docs/test-plans/M{n}.md へのリンク}
{記入用シートの行}
````

記入用シートの行は、試験項目書の「記入用シート」に合わせて次のどちらかにする。
再試験の確認依頼では、再試験のタブ名（URL のとき）か `M{n}-retest{k}.tsv`（TSV のとき）を案内する。

- URL のとき: `記入用シート: {URL}（タブ「{タブ名}」に記入したら、この PR に /approve か /revise だけをコメントしてください）`
- TSV のとき: `記入用シート: {M{n}.tsv へのリンク}（「Copy raw file」でコピーし、Google Sheets の A1 に貼り付けて記入。K 列の文面をこの PR にコメントしてください）`

GitHub 上のファイルへのリンクは、コメントに書いたコミット SHA を使った `https://github.com/{owner}/{repo}/blob/{完全な SHA}/...` の形にする。

## 記入用シートの作成
人間が試験結果を記入するシートを用意する。`/review-results` で再試験の回を作るときも、この手順を使う。

1. **TSV を作る（常に行う）**
   `python3 scripts/test-plan-tsv.py docs/test-plans/M{n}.md`（再試験は `--retest {k}` を付ける）で
   `docs/test-plans/M{n}.tsv`（再試験は `M{n}-retest{k}.tsv`）を作り、試験項目書と一緒にコミットする。
   python3 が使えない場合は、スクリプト冒頭の「TSV の決まり」に従って同じ形式で作る。
2. **Google Sheets に接続できるかを確かめる**
   このセッションで Google Drive の `create_file` と Google Sheets の `update_spreadsheet`・`update_formulas`・`get_values`、
   Google Drive の `get_file_permissions` のツールが使えるかを確かめる（ツールが遅延読み込みなら ToolSearch で `google sheets` などを検索する）。
   使えない場合（GitHub Actions 上など）は、試験項目書の「記入用シート」に `TSV` と書いて終える。
3. **シートを作る（接続できる場合）**
   - 初回: Google Drive の `create_file` で、タイトル `{リポジトリ名} M{n} 試験項目書`、`contentMimeType: application/vnd.google-apps.spreadsheet` の空のスプレッドシートを作る。最初のタブの sheetId は 0 とする
   - 再試験: 試験項目書の「記入用シート」の URL のスプレッドシートに、`update_spreadsheet` の `addSheet` で sheetId `100 + k` のタブを足す
   - `python3 scripts/test-plan-tsv.py docs/test-plans/M{n}.md --sheet-json {sheetId}`（再試験は `--retest {k}` も付ける）を実行する。
     出力の JSON はリポジトリに置かない（スクラッチ領域に保存する）
   - JSON の `requests` を `update_spreadsheet` で適用し（タブ名・書式・結果のプルダウン）、続けて `values` を `update_formulas` で `range` に書き込む
   - `get_values` で `report_range` を読み、`※ 結果が空の項目` の注意書きが出ていることを確かめる（数式が動いている確認）
   - `get_file_permissions` で、オーナー以外に権限がないことを確かめる。シートを共有しない
4. **記録する**
   試験項目書の「記入用シート」にスプレッドシートの URL を書く（再試験は「再試験の記録」のその回に、タブ名を書く）。
   URL は秘密情報ではないが、閲覧はオーナーに限られる。
