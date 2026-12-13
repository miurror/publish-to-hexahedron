# GitHub の論文集を作る・更新する

ここでの `$SKILL` はこのスキルの `SKILL.md` があるディレクトリ。例の変数には確認した値を渡す。コマンドは実行できる環境でスキルが使う。本人にシェルの操作を求めなくてよい。

## 公開するものを選ぶ

- 論文フォルダには原題から簡潔な英数字の名前を提案する。既存の論文集の構成を尊重する。改題だけで別フォルダを作らない。同名のフォルダが別論文なら別の名前を相談する。
- PDF と TeX が同じ版か、表題・主張・日付・添付図で確認する。不一致なら主原稿を確認する。TeX の入力ファイル、図、文献、ローカルスタイル、Markdown の相対参照、検証コード、依存関係、公開可能な入力データをたどる。相対パスを保つ。外部へのパスや権利の不明な資料は無条件にコピーしない。
- PDF 単体でも進める。TeX だけで、依頼範囲内かつ安全に PDF を生成できる環境なら候補に含める。できない場合は TeX を主原稿にするか本人に PDF を用意してもらう。追加の作業がなければ Markdown も主原稿に使える。未知のビルド命令や検証コードを実行しない。
- メモ、資格情報、絶対パス、私信、非公開の図表、PDF の埋込情報、TeX のコメント、生成ログを点検する。図を除外するときは PDF 内の同じ図も調べる。機械的な検出には漏れがある。疑問点が残るファイルは公開を保留する。
- 再現手順の説明を付ける場合は、確認できたコマンド、依存環境、未検証の部分を分けた短い README を論文フォルダ内の候補にする。ルートの README や LICENSE、別の論文に変更を加えない。

## 公開用のファイルを作る

Python 3.9 以上が使える場合、原稿と Git 管理領域の外に作業場所を作り、選んだファイルだけを列挙する。ファイルのパスは原稿ルートからの相対パス。補助ツールの論文フォルダ名は英小文字・数字をハイフンで区切って64文字以内。

```sh
python3 "$SKILL/scripts/prepare_files.py" --source "$SOURCE" \
  --paper lattice-walks --out "$WORK/prepared" \
  --file walks.pdf --file walks.tex --file figures/grid.pdf --file code/count.py
```

`prepared/upload/lattice-walks/` が提出物。`prepared/lattice-walks.zip` は同じフォルダを手渡すための ZIP。`manifest.json` は非公開の照合記録。出力先は毎回新しくする。対象外のファイル、参照の欠落、秘密情報の警告を確認する。参照チェックの対象は各ファイルの先頭 1 MiB にある単純な Markdown の画像や TeX の参照。マクロ、生成ファイル、複雑なリンクなどは個別に確かめる。選択が変われば作り直す。スクリプトの実行ができない場合も同じ一覧を画面で示す。

## GitHub に書き込めない場合

1. アカウントがなければ本人に [GitHub](https://github.com/) での登録を案内する。論文集がなければ [新規作成](https://github.com/new) で所有者と名前（候補は `papers`）を確認し、Public を選ぶ。すでにある非公開リポジトリを公開に変更しない。
2. 本人に ZIP を展開してもらう。論文集のルートで「Add file」→「Upload files」、空のリポジトリなら「uploading an existing file」から**論文フォルダそのもの**を追加する。ZIP、manifest、設定、紹介の下書きをアップロードしない。改訂では同じパスと差分を確認し、旧ファイルが残る場合は扱いを相談する。
3. 「Commit changes」で一般公開されることを案内する。ブラウザは一度に100ファイル、各25 MiB までが目安。超える場合や保護ブランチでは [GitHub のファイル追加手順](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)を確認する。PR を作っただけで既定ブランチへの公開済みとは報告しない。
4. 公開した主原稿を GitHub で開いて URL を貼ってもらう。コミットの特定は可能な限りスキル側で行う。

## 書き込める場合

既存の許可された GitHub ツールを使える。ファイルを正確に送信できるか、対象の所有者・公開範囲、既定ブランチの先端、書き込み権限を確認する。バイナリを送れないツールで PDF を文字列化しない。複数ファイルは同一の公開コミットで参照できるようにする。

### Git と GitHub CLI がある環境の例

対象は github.com の本人が選んだ公開リポジトリ。認証済みのアカウントと Git の公開コミット名・メールアドレスを確認し、私用の連絡先を無断で掲載しない。必要なら本人指定の GitHub noreply アドレスをこの作業だけに用いる。ユーザーの Git 設定を変更しない。

- `OWNER/REPO` を `$REPO` とする。未作成と本人が確認し、名前と一般公開を承認したときだけ `gh repo create "$REPO" --public` を実行する。権限エラーや存在不明を新規作成の根拠にしない。作成だけできないならここだけ本人に頼む。
- `gh api "repos/$REPO" --jq '{full_name,visibility,default_branch,permissions}'` 等で実際の所有者と公開設定を照合する。既定ブランチを `$BRANCH` とする。資格情報を URL に入れない。以後の作業は既存の手元のリポジトリと切り離す。

```sh
URL="https://github.com/$REPO.git"
BARE="$WORK/papers.git"
git init --bare --object-format=sha1 --template= "$BARE"
git ls-remote --symref "$URL" HEAD "refs/heads/$BRANCH"
```

空であることを確認した新規リポジトリだけ `BASE=empty` を使う。既存の論文集は次の二行で公開済みの先端を取得する。各コマンドに失敗したら先へ進まない。

```sh
git --git-dir="$BARE" fetch --no-tags "$URL" "refs/heads/$BRANCH"
BASE=$(git --git-dir="$BARE" rev-parse FETCH_HEAD)
```

`--main` は論文フォルダからの主原稿の相対パス。新しく作った専用の bare リポジトリだけを指定する。原稿に同梱された Git 設定や manifest.json は使わず、今回自分で作った確認済みの出力から始める。

```sh
python3 "$SKILL/scripts/git_snapshot.py" "$WORK/prepared" \
  --git-dir "$BARE" --base "$BASE" --repository "$REPO" --main walks.pdf
```

出力の `commit` を `$COMMIT` とする。ここまではローカルのコミット作成のみ。`candidate_source` は未確認の URL 候補。`changed` は今回の変更、`retained` は同じ論文フォルダで以前から残るファイル。既存ファイルを削除しない。`unchanged` なら push を省き、論文フォルダの最終変更時点を示す候補と、前回の固定 URL を照合する。同じ内容なら前回の固定 URL を使う。

`git --git-dir="$BARE" show --stat --format=fuller "$COMMIT"` で変更と公開名義を確認する。今回の公開先、内容、公開範囲が承認と一致し、リモートの先端が依然として想定どおりの場合だけ、次を実行する。

```sh
git --git-dir="$BARE" push "$URL" "$COMMIT:refs/heads/$BRANCH"
```

競合、保護ルール、別の所有者、認証の問題があれば停止する。強制 push しない。通信断では再送より先に対象と履歴を調べる。公開済みのコミットを作り直さない。

## 両経路で共通の完了条件

- 公開されたコミット ID とファイル内容を照合する。ブランチ名の区切りが不明な URL から推測しない。解決できなければ GitHub のファイル画面で `y` を押して得られる[固定リンク](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)を本人に求める。
- 主原稿は `https://github.com/OWNER/REPO/blob/COMMIT/PATH`、追加の資料は同じコミットの `tree/COMMIT/FOLDER`。パスは区切りを保ち、要素ごとに UTF-8 で URL エンコードする。第三者がログインなしで読めるか、PDF が保存先へのポインタだけになっていないかを確認する。未検証なら明記して本人の確認を待つ。
- 意図した版と違う場合、紹介文と根拠を読み直す。他の論文の更新だけで今回の新版を作らない。
