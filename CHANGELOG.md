# Changelog / 変更履歴

## 2.0.0 — 2026-11-29

### 日本語

コマンドラインの仕様と入力ファイルの形式に互換性のない変更を含むため、メジャーバージョンを上げた。

#### 互換性のない変更

- 見出し形式は Markdown 文書中の ```` ```heading2diagram ```` コードフェンスで囲んで記述するようにした。1つの Markdown ファイルに複数のダイアグラムを記述でき、各ブロックは生成した図定義（```` ```mermaid ```` / ```` ```plantuml ````）に置き換えられる。ブロック以外の本文や他のコードブロックはそのまま出力される。
- 図種やオプション（`-t`、`--direction`、`--layout`、`--line`、`--arrowDirection`、`--curve`、`--degree`、`--span`、`--radius`、`--blockWidth`）は、コマンドラインではなく開始フェンス行（ブロックオプション）に記述するようにした。コマンドラインで指定できるのは入力ファイルと `-o` のみである。
- 出力の各図の前に付けていた `## 図種ID (オプション)` 形式の見出し行を出力しないようにした。
- `star` の `--radius` と `--blockWidth` を、推定ピクセル値から自動計算値に対する倍率（正の数）に変更した。
- 1.1.0 形式の入力ファイル（見出しのみのファイル）を変換するには、内容を ```` ```heading2diagram ```` ブロックで囲み、従来コマンドラインに指定していたオプションを開始フェンス行に移す。

#### 追加

- 図種 `genogram`（家系図）を追加した。性別記号 `m` / `f` / `q`、`&結婚` / `&離婚` による夫婦、`亡`（故人）、`本人`、末尾の `＊`（強調）を指定できる。既定の図種には含まれないため、`-t genogram` で指定する。
- 線種に逆矢印（`実線逆矢印` / `solidReverseArrow` など）と双方向矢印（`実線双方向矢印` / `solidBidirectionalArrow` など）の6種を追加した。`hier-block` と `star` で表現できる。`hier-flow` と `struct-flow` では警告を出して矢印のない線として描く。
- 1つのブロックオプションで `-t` に複数の図種を並べると、それぞれの図を連続して出力する。

#### 改善

- `star` の `--layout tight` を、格子の行・列を詰めた放射状の配置として作り直した（`--span`、`--radius`、`--blockWidth` は使用しない）。
- 警告・エラーの行番号を Markdown ファイル全体での `N行目` 形式とし、図種ごとの警告には `N行目のブロック`（開始フェンス行の行番号）を付けて、どのブロックの警告かを特定できるようにした。終了フェンス行のないブロックには警告を出し、ファイル末尾までを本文とする。

#### 例・テスト

- `examples/` を、コードフェンスを含む Markdown 文書の入力例 `exampleN.md` と、その変換結果 `outN.md` の組（日本語・英語各10組）に作り直した。例9（`genogram`）と例10（逆矢印・双方向矢印）を追加し、例8に `star --layout tight` を追加した。
- `tests/test_examples.py` を新しい例の構成に合わせ、ブロック以外の部分の保持とエラー終了のテストを追加した。

### English

This release changes the command-line interface and the input file format in incompatible ways, so the major version has been incremented.

#### Breaking changes

- The heading format is now written inside ```` ```heading2diagram ```` code fences in a Markdown document. A single Markdown file can contain several diagrams; each block is replaced with the generated diagram source (```` ```mermaid ```` / ```` ```plantuml ````). Text outside the blocks and other code blocks are copied unchanged.
- Diagram types and options (`-t`, `--direction`, `--layout`, `--line`, `--arrowDirection`, `--curve`, `--degree`, `--span`, `--radius`, `--blockWidth`) are now written on the opening fence line (block options) instead of the command line. The command line accepts only the input file and `-o`.
- The `## typeId (options)` heading that preceded each diagram in the output is no longer emitted.
- `--radius` and `--blockWidth` of `star` are now ratios (positive numbers) applied to the automatically computed values, instead of estimated pixel values.
- To convert a 1.1.0-style input file (a file containing only headings), wrap its content in a ```` ```heading2diagram ```` block and move the former command-line options to the opening fence line.

#### Added

- New diagram type `genogram` (family diagram), with gender symbols `m` / `f` / `q`, couples joined by `&結婚` (married) or `&離婚` (divorced), `亡` (deceased), `本人` (self), and a trailing `＊` (emphasis). It is not a default type; request it with `-t genogram`.
- Six new line types: reverse arrows (`solidReverseArrow`, etc.) and bidirectional arrows (`solidBidirectionalArrow`, etc.). They are drawn in `hier-block` and `star`; `hier-flow` and `struct-flow` issue a warning and draw the line without arrowheads.
- Listing several types after `-t` in one block emits each diagram in turn.

#### Improved

- `--layout tight` of `star` has been redesigned as a compact radial placement with empty grid rows and columns removed (`--span`, `--radius`, and `--blockWidth` are not used).
- Warnings and errors now give line numbers of the whole Markdown file in the form `N行目`, and diagram-level warnings are prefixed with `N行目のブロック` (the line number of the opening fence) so that the block concerned can be identified. A block without a closing fence produces a warning and extends to the end of the file.

#### Examples and tests

- `examples/` now consists of pairs of a Markdown input document with code fences, `exampleN.md`, and its converted result, `outN.md` (ten pairs each in Japanese and English). Example 9 (`genogram`) and Example 10 (reverse and bidirectional arrows) were added, and `star --layout tight` was added to Example 8.
- `tests/test_examples.py` follows the new example layout and adds tests for preserving non-block content and for error exits.

## 1.1.0 — 2026-11-21

- 図種 `star`（放射状の図）を追加した。 / Added the `star` (radial) diagram type.
