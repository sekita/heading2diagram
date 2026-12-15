# 使用例

このディレクトリには、`heading2diagram` の日本語の入力例と変換結果を収録している。

[メイン README に戻る](../README_jp.md)

各入力例 `exampleN.md` は、1つ以上の `heading2diagram` ブロックを含む Markdown 文書である。図種とオプションは各ブロックの開始フェンス行（ブロックオプション）に記述しているため、変換のコマンドはどの例でも同じ形になる。以下のコマンドは、この `examples/` ディレクトリをカレントディレクトリとして実行する想定である。

```sh
python ../heading2diagram.py example1.md -o out1.md
```

すべての例をまとめて変換する場合は、次のようにする（POSIX シェルの例）。

```sh
for number in 1 2 3 4 5 6 7 8 9 10; do
  python ../heading2diagram.py example$number.md -o out$number.md
done
```

## 例1 — 基本的な階層

入力: `example1.md` / 変換結果: `out1.md`

1つ目のブロックでは `-t` に3つの図種を並べ、1つのブロックから3つの図を生成している。

````markdown
## hier-block・hier-flow・hier-mind（既定の設定）

```heading2diagram -t hier-block hier-flow hier-mind
# 会議の準備
## 議題の確定
## 資料作成
### 前回議事録
### 実績データ
### 提案書
## 会場手配
### 日程調整
### 備品確認
```

## struct-flow（--layout tight）

```heading2diagram -t struct-flow --layout tight
（同じ見出し形式）
```
````

| ブロックオプション | 生成される図 |
|---|---|
| `-t hier-block hier-flow hier-mind` | `hier-block`、`hier-flow`、`hier-mind`（既定の設定） |
| `-t struct-flow --layout tight` | `struct-flow` |

## 例2 — 形状・色・接続線ラベル

入力: `example2.md` / 変換結果: `out2.md`

```text
# サブ;会議の準備
## 議題の確定
## スタ;資料作成:#FAF
### 前回議事録
### 実績データ
### 提案書
## 六角;会場手配:#0FF
### |参加者確定|実線矢印;四右;日程調整
### |会場確定|実線矢印;備品確認
```

| ブロックオプション |
|---|
| `-t hier-block --direction LR --layout tight` |
| `-t hier-flow --direction LR` |
| `-t hier-mindlabel --direction LR` |
| `-t struct-flow --layout tight` |

ノード形状、色、接続線ラベルなどの要素属性を確認できる。なお、`hier-mindlabel` では枠の形状と要素ごとの線種を表現できないため、変換時に標準エラー出力へ警告が出る。

## 例3 — fishBone と逆向き階層

入力: `example3.md` / 変換結果: `out3.md`

| ブロックオプション |
|---|
| `-t fishBone` |
| `-t hier-flow --direction RL --line thickArrow --arrowDirection reverse` |

## 例4 — ベン図

入力: `example4.md` / 変換結果: `out4.md`（ブロックオプション `-t venn`）

## 例5 — 表

入力: `example5.md` / 変換結果: `out5.md`（ブロックオプション `-t table1c`）

## 例6 — 4象限

入力: `example6.md` / 変換結果: `out6.md`（ブロックオプション `-t quadrant`）

## 例7 — 円グラフ

入力: `example7.md` / 変換結果: `out7.md`（ブロックオプション `-t pie`）

入力では、各項目を `項目名:数値:#色` の形式で記述できる。

```text
# 作業時間の内訳
## 資料作成:60:#aff
## 会場手配:40:#afa
## 日程調整:30:#ffa
## 議題の確定:15:#faa
```

## 例8 — 放射状の図（star）

入力: `example8.md` / 変換結果: `out8.md`

第1階層の要素を中心とし、第2階層の要素を中心の真上から記述順に時計回りで配置する。各ブロックは格子の1列を占め、ブロックの無い行・列を詰めた格子状の配置となる。線ラベルのある線が主に上下方向に伸びる側には、ラベル用の空き行を1つ設ける。

```text
# 円形;会議の準備:#ffd
## 議題の確定
## |前回議事録|実線矢印;資料作成
## |参加者確定|実線矢印;サブ;会場手配:#0FF
## |会場確定|点線矢印;日程調整
## 角丸;備品確認
```

| ブロックオプション | 主な設定 |
|---|---|
| `-t star` | 既定 |
| `-t star --degree 30 --line dotted` | 配置全体を時計回りに30度回転し、既定の線種を点線にする（要素ごとに指定した線種が優先される） |
| `-t star --layout spacyXY` | ブロックのある列どうし・行どうしの間に空き列・空き行を1つずつ挿入し、ブロック間を広げる |

## 例9 — 家系図（genogram）

入力: `example9.md` / 変換結果: `out9.md`（ブロックオプション `-t genogram`）

```text
# m黒塗り;祖父=---=f祖母
## m父(同)=---=f母(同)
### f姉
### m本人(同)
### mI2;弟1
### mI2;弟2
## f叔母=//=m
### q
```

- 祖父母は実線の関係（`=---=`）の夫婦であり、祖父は黒塗り（`黒塗り;`）で表す。
- 父母は同居人（`(同)`）であり、子として姉、本人（`本人`、同居人）、双子の弟（`I2;`）がいる。双子は親の1つの関係ブロックと結び、子どうしも線で結ぶ。
- 叔母は名前の無い男性（`m`）と `//` の関係にあり、性別不定（`q`）の子がいる。

## 例10 — 逆矢印・双方向矢印

入力: `example10.md` / 変換結果: `out10.md`

バージョン 2.0.0 で追加した逆矢印・双方向矢印を、`hier-block` と `star` で表示する。

```text
# 会議の準備
## 実線矢印;議題の確定
## 実線逆矢印;資料作成
## 実線双方向矢印;会場手配
## 点線双方向矢印;日程調整
## 太線双方向矢印;備品確認
```

| ブロックオプション |
|---|
| `-t hier-block` |
| `-t star` |

## 変換結果の確認

リポジトリのルートディレクトリから次を実行すると、変換結果と現在のプログラム出力が完全一致するかを確認できる。

```sh
python -m unittest discover -s tests -v
```
