# ゲート駆動・自律開発テンプレート（Claude Code × GitHub）

Claude Code にゲーム開発を任せるためのテンプレートです。
人間の判断が必要な箇所（ゲート）以外は Claude が自律で進め、人間は GitHub の通知が来たときだけ確認します。

- 進め方・はじめ方・人間がすること: [docs/PROCESS.md](docs/PROCESS.md)
- Claude が従うルール: [CLAUDE.md](CLAUDE.md)

> この README はテンプレートの説明です。ゲーム開発を始めて `/kickoff` で仕様が承認されると、
> `templates/README.game.md` をもとにしたゲームの説明に差し替わり、以降は開発の進行に合わせて Claude が更新します。

## ライセンス
このテンプレートは [MIT-0](LICENSE) で公開しています。商用を含めて自由に使え、著作権表示を残す必要もありません。

このテンプレートで作ったゲームには、このライセンスは及びません。ゲームのライセンスは、ゲームの作者が決められます。
`/kickoff` で仕様が承認されると、`LICENSE` は `templates/LICENSE` に移り、ゲームの README に
「テンプレート由来の部分とゲーム本体は別のライセンスである」ことが記載されます。
