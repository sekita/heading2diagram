# Changelog / 変更履歴

## 2.2.0 — 2026-12-15

### 日本語

#### 互換性のない変更

- `genogram` の記法を全面的に改訂した。夫婦は `人物=関係テキスト=人物`（点線の関係は `人物=.関係テキスト=人物`）で記述し、関係テキストを2人の間の関係ブロックに表示する。2.1.0 の `&結婚`・`&離婚`・`亡`・`＊` は使用できない。
- 性識別子 `m` / `f` / `q` の形状を、男性は四角、女性は円形、不定は台形とした。

#### 追加

- `genogram` に、本人（`本人` / `Client`。枠の太さ 8px）、黒塗り（`黒塗り;` / `Black-filled;`）、同居人（`(同)` / `(H)`）、多胎児（`I数字;` / `M数字;`）、点線で親と結ぶ子（`点線;` / `dotted;`）、無枠の人物（`無枠;` / `borderless;`）の記法を追加した。
- `genogram` の第1階層を複数記述できるようにし、同じ階層の同じ人物を1人にまとめるようにした。これにより、再婚や配偶者の家系を1つの図に描ける。
- `genogram` のレイアウトを、兄弟姉妹を記述順に左から並べ、夫婦の横線に他のブロックが入らず、親子の線をできるだけ垂直にする手順とした。

#### 変更

- 警告・エラーのメッセージを英語とした（例 `error: line 1: pie: input condition not satisfied: ...`）。
- エラーが生じた場合は、最初のエラーを出力して終了するようにした（出力ファイルは作成しない）。

#### 例・テスト

- 例9（日本語・英語）を新しい記法で書き直し、変換結果を更新した。
- `tests/test_examples.py` の複数エラーのテストを、最初のエラーで終了することを確認するテストに変更した。

### English

#### Breaking changes

- The notation of `genogram` has been completely revised. A couple is written as `person=relation text=person` (`person=.relation text=person` for a dotted relation), and the relation text is shown in the relation block between the two. The 2.1.0 markers `&結婚`, `&離婚`, `亡`, and `＊` are no longer accepted.
- The shapes for the sex identifiers `m` / `f` / `q` are now rectangle (male), circle (female), and trapezoid (unspecified).

#### Added

- `genogram` adds notation for the self (`本人` / `Client`, 8px border), black-filled persons (`黒塗り;` / `Black-filled;`), persons living together (`(同)` / `(H)`), multiple births (`I<number>;` / `M<number>;`), children connected to the parents with a dotted line (`点線;` / `dotted;`), and borderless persons (`無枠;` / `borderless;`).
- Several first-level elements may be written in `genogram`, and the same person at the same level is merged into one, so remarriage and a spouse's family line can be drawn in one diagram.
- The `genogram` layout places siblings from left to right in the order written, keeps other blocks out of a couple's horizontal line, and makes parent-child lines vertical where possible.

#### Changed

- Warning and error messages are now in English (for example `error: line 1: pie: input condition not satisfied: ...`).
- When an error occurs, the program reports the first error and exits (no output file is created).

#### Examples and tests

- Example 9 (Japanese and English) has been rewritten in the new notation, and its converted results have been updated.
- The test for reporting several errors in `tests/test_examples.py` has been changed to a test that checks the program exits at the first error.

## 2.1.0 — 2026-11-30

### 日本語

#### 変更

- `star` の配置を、`--layout` の値によらず、各ブロックが格子の1列を占める格子状の配置に統一した。周囲の要素を中心からの角度に沿って格子上に置き、ブロックの無い行・列を詰める。2.0.0 の `--layout tight` の配置を基にしており、`--layout normal` と `tight` は同じ配置となる。
- `star` の線ラベル用の空きを見直した。ラベルのある線が主に上下方向に伸びる（中心からの行の差が列の差以上である）場合にのみ、その側のラベルのある行より中心側に空き行を1つ設ける。ラベルのある線が中心と同じ行にある場合は、その側に空き列を1つ設ける。
- `star` の `--layout spacyX` / `spacyY` / `spacyXY` で、ブロックのある列どうし（中心を含む）の間に空き列を、行どうしの間に空き行を、それぞれ1つずつ挿入するようにした。`spacyPadding` は配置を `normal` と同じとし、枠と要素名との間の余白を広げる。
- `genogram` の「本人」を、二重枠の図形（サブ・六角・重円）ではなく、性別ごとの図形（四角・台形・円形）のまま極太枠（`stroke-width:9px`）で表すようにした。`＊` を付けた場合は黄色の塗りつぶしも加える。故人（`亡`）の表現は本人の表現より優先する。
- 警告・エラーのブロックの表記を `N行目のブロック` から `N行目のheading2diagramブロック` に変更し、メッセージの文言を整理した。
- エラーが複数のブロックや図種で生じた場合は、最初のエラーで終了せず、すべてのエラーを出力してから終了するようにした（従来どおり、出力ファイルは作成しない）。
- 要素ごとの属性（`|ラベル|`、線種名、形状名）は、記述順が前後しても解釈するようにした。推奨する書式は従来どおり `[|ラベル|][線種;][形状;]テキスト[:#色]` である。

#### 削除

- `star` のブロックオプション `--span`、`--radius`、`--blockWidth` を廃止した。これらを記述するとブロックオプションのエラーとなるため、開始フェンス行から削除すること。ブロック間の間隔は `--layout spacyX` / `spacyY` / `spacyXY` で調整する。

#### 例・テスト

- 例8の3番目のブロックを `--layout tight` から `--layout spacyXY` に変更し、例8・例9・例10の変換結果（日本語・英語）を更新した。
- `tests/test_examples.py` に、廃止したオプションのエラー終了と、複数のエラーの出力を確認するテストを追加した。

### English

#### Changed

- `star` now always uses a grid layout in which each block occupies one grid column, regardless of `--layout`. The surrounding elements are placed on the grid along their angles from the center, and grid rows and columns without blocks are removed. The layout is based on the 2.0.0 `--layout tight`, and `--layout normal` and `tight` give the same layout.
- The space for line labels in `star` has been revised. An empty row is inserted on the center side of the labeled rows only when a labeled line runs mainly vertically (the row difference from the center is at least the column difference). When a labeled line is in the same row as the center, an empty column is kept on that side.
- With `--layout spacyX` / `spacyY` / `spacyXY`, `star` inserts one empty column between adjacent occupied columns (including the center column) and one empty row between adjacent occupied rows, respectively. `spacyPadding` keeps the same placement as `normal` and increases the padding between the frame and the element name.
- The self (`本人`) in `genogram` is now drawn with a very thick border (`stroke-width:9px`) on the gender-specific shape (rectangle, trapezoid, or circle) instead of a double-frame shape (`fr-rect`, `hex`, or `dbl-circ`). With `＊`, a yellow fill is added. The deceased (`亡`) style takes precedence over the self style.
- Blocks in warnings and errors are now written as `N行目のheading2diagramブロック` instead of `N行目のブロック`, and the message wording has been revised.
- When errors occur in several blocks or diagram types, all of them are reported before the program exits, instead of stopping at the first error (as before, no output file is created).
- Element attributes (`|label|`, line type, and shape) are now recognized even if they are written in a different order. The recommended syntax remains `[|label|][lineType;][shape;]text[:#color]`.

#### Removed

- The `star` block options `--span`, `--radius`, and `--blockWidth` have been removed. They now cause a block option error, so delete them from the opening fence line. Use `--layout spacyX` / `spacyY` / `spacyXY` to adjust the spacing between blocks.

#### Examples and tests

- The third block of Example 8 now uses `--layout spacyXY` instead of `--layout tight`, and the converted results of Examples 8, 9, and 10 (Japanese and English) have been updated.
- `tests/test_examples.py` adds tests for the error exit on removed options and for reporting several errors.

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
