# GitHub から Hexahedron へ

数学・理論計算機科学の研究ノート、論文、解説を GitHub で公開し、[Hexahedron](https://hexahedron.jp/) に日本語で紹介するためのスキルです。PDF、TeX、Markdown などの原稿から始められます。GitHub に論文集をまだ作っていない人にも、最初の公開から案内します。

[スキルをダウンロード（ZIP）](publish-to-hexahedron.zip)　｜　[チャットに貼って使う](chat-prompt.md)　｜　[スキルの中身を読む](publish-to-hexahedron/SKILL.md)

## 使ってみる

スキルを導入して原稿を添え、次のように依頼してください。

> この研究ノートを GitHub で公開し、Hexahedron にも載せたいです。まず、公開するファイルと日本語の紹介案をまとめて見せてください。

公開前に、PDF、TeX、図、検証コードなどの候補が一覧になります。すでに書いた紹介文があれば、そのまま渡してください。原案がないときは、AI が短い案と、原典のどこを読めば確認できるかを示します。

| こんなとき | 依頼の例 |
| --- | --- |
| 公開はまだ先 | 「紹介の下書きだけ作って。外部には何も送らないで」 |
| 同じ論文の改訂 | 「前回と同じ論文集の lattice-walks を更新したい。前の文献 ID はこれです」 |
| 原稿はすでに公開した | 「この GitHub の PDF を Hexahedron で紹介したい。原稿の再公開は不要です」 |
| 途中から続ける | 「前回の設定と下書きを添えます。原稿は GitHub に載せました。ここから続けて」 |

## 導入方法

| 利用環境 | 手順 |
| --- | --- |
| ChatGPT | [スキルを追加できる環境](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)では、プラグインのスキル一覧からパソコン上のスキルをアップロードします。ZIP を選べない場合や追加機能がない場合は、[貼り付け用の手順](chat-prompt.md)を使えます。 |
| Claude | [スキルの追加画面](https://support.claude.com/en/articles/12512180-use-skills-in-claude)で `publish-to-hexahedron.zip` を選び、有効にします。コード実行とファイル作成の設定を確認してください。 |
| Codex | ZIP を展開し、[個人用スキルの場所](https://developers.openai.com/codex/skills/)に `~/.agents/skills/publish-to-hexahedron/SKILL.md` が来るようフォルダごと配置します。`$publish-to-hexahedron` で指定できます。 |
| Claude Code | ZIP を展開し、[個人用スキルの場所](https://code.claude.com/docs/en/skills)に `~/.claude/skills/publish-to-hexahedron/SKILL.md` が来るようフォルダごと配置します。`/publish-to-hexahedron` で呼び出せます。 |

契約プランや組織の設定によって利用できる操作が異なります。貼り付け用の手順はスキルの導入なしで使えます。同梱プログラムは付かないので、ファイル処理の範囲はチャットの機能によります。

## 公開までの流れ

1. **論文集を決める。** 個人の公開リポジトリを一つ使い、論文ごとにフォルダを分けます。例えば `papers/lattice-walks/` です。二度目からは前回の設定を候補にできます。
2. **公開物を選ぶ。** 読者に渡すファイルと紹介文を確認します。既存のライセンス表示は保ちます。論文・図・コードのライセンスを追加したいときは、その旨を伝えてください。
3. **GitHub に公開する。** ここで原稿が一般公開されます。書き込みが許可された環境では、本人が承認したファイルだけをスキルが公開します。書き込めない環境では、用意した ZIP を展開し、論文フォルダを [GitHub へアップロード](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)してください。ファイルの URL をチャットに戻すと、版を特定する作業に進めます。
4. **紹介を確認する。** 公開した版を開き、日本語タイトル・概要・名義を本人が確認します。[投稿画面](https://hexahedron.jp/submit)で公開するには、自分の ORCID iD と[投稿規約](https://hexahedron.jp/terms/submission)への同意が必要です。紹介文のうち本人が許諾できる部分は CC BY 4.0 で公開します。GitHub 上の原稿には個別の条件が適用されます。

## どこまで任せられるか

- **投稿用メモを受け取る**　どの環境でも使える基本の方法です。メモの内容を投稿画面に転記します。再開用 JSON は後でスキルに渡せます。現行の投稿画面に直接取り込む機能はありません。
- **記入済みの画面で確認する**　ブラウザを操作できる環境では、スキルが投稿画面の入力を補助します。最後の確認と公開は本人が行います。
- **チャット内で承認して投稿する**　本人確認付きの投稿連携が必要です。この配布版には含まれていません。

GitHub と Hexahedron の公開は別々に進みます。紹介の投稿を取りやめても、公開した原稿は GitHub に残ります。公開の前に、個人情報、共同研究者の資料、図の利用条件、PDF のプロパティ、ソースのコメントも確認してください。認証情報をチャットに貼る必要はありません。

## 同梱するプログラム

補助プログラムは Python 3.9 以上の標準ライブラリを使います。追加の Python パッケージや API キーは不要です。三つとも単独ではネットワークに接続せず、アップロードや投稿をしません。外部への操作は、スキルが利用できるツールと本人の承認に従います。

| プログラム | 扱うもの |
| --- | --- |
| [prepare_files.py](publish-to-hexahedron/scripts/prepare_files.py) | 指定ファイルから論文フォルダ、手渡し用 ZIP、内容照合用の一覧を作ります。秘密情報の検出には限界があります。 |
| [git_snapshot.py](publish-to-hexahedron/scripts/git_snapshot.py) | Git が使える場合、公開するファイルだけでローカルにコミットを作り、固定 URL の候補を返します。 |
| [prepare_draft.py](publish-to-hexahedron/scripts/prepare_draft.py) | [下書き例](publish-to-hexahedron/references/draft.example.json)の形式を検査し、転記用メモと再開用 JSON を作ります。 |

公開するのは論文フォルダの中身です。次回の設定、下書き、照合用の一覧、投稿用メモは手元に残してください。
