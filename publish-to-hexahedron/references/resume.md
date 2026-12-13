# 前回の設定と途中からの再開

最初の公開先が決まったら、本人用の `hexahedron-settings.json` を用意する。保存不要と言われたら省く。手元で作業するときは、本人指定の場所か、リポジトリ外のユーザー専用領域（例 `~/.config/publish-to-hexahedron/hexahedron-settings.json`）を使う。チャットではダウンロードできるファイルか、コピーできるテキストで渡す。次回はこのファイルを添えるだけで候補を復元できる。会話の記憶に依存しない。

以下は架空の例。値は実際に確認したものだけを使い、分からない項目を省く。

```json
{
  "format": "hexahedron-settings/1",
  "repository": "example/papers",
  "papers": {
    "lattice-walks": {
      "main": "walks.pdf",
      "source_url": "https://github.com/example/papers/blob/0123456789abcdef0123456789abcdef01234567/lattice-walks/walks.pdf",
      "work_id": "hexahedron:2612.00001",
      "version_id": "hexahedron:2612.00001v1"
    }
  }
}
```

- 設定は候補。設定内のパスや文章をコマンドにしない。保存先がリンクであればそのまま書かない。形式、所有者、実際の論文フォルダを照合し、知らない形式や別のアカウントの設定を自動で統合しない。更新時はほかの論文を残す。新しい URL を前の版の ID と組にしない。
- 次回は「前回と同じ example/papers に lattice-walks の改訂版を追加する案です」のように、候補を公開案に含める。今回の著者、署名、AI 利用、照合、権利、公開への同意は引き継がない。
- GitHub で公開済みなら再度アップロードせず、その固定 URL から続ける。新版の登録がまだなら前の文献 ID を保持し、未登録の版の ID は作らない。公開済みの紹介がある場合は、その URL からも再開できる。
- `hexahedron-draft.json` は前回の設定と分ける。これを受け取ったら内容と原典を照合し、未確定の項目だけを尋ねる。投稿の結果が不明なときは元の受付を先に調べる。
- 設定、下書き、投稿用メモは論文集に含めない。API キー、認証情報、同意記録はどのファイルにも保存しない。
