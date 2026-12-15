# Examples

This directory contains English input examples and converted results for `heading2diagram`. The examples use English text, English line-type identifiers, and English frame-shape identifiers.

[Back to the main README](../README.md)

Each input `exampleN_en.md` is a Markdown document containing one or more `heading2diagram` blocks. Because the diagram types and options are written on the opening fence line of each block (block options), the conversion command has the same form for every example. The following commands assume that the current directory is `examples/`.

```sh
python ../heading2diagram.py example1_en.md -o out1_en.md
```

To convert all examples at once (POSIX shell):

```sh
for number in 1 2 3 4 5 6 7 8 9 10; do
  python ../heading2diagram.py example${number}_en.md -o out${number}_en.md
done
```

## Example 1 — Basic hierarchy

Input: `example1_en.md` / Result: `out1_en.md`

The first block lists three diagram types after `-t`, generating three diagrams from one block.

````markdown
## hier-block, hier-flow, and hier-mind (default settings)

```heading2diagram -t hier-block hier-flow hier-mind
# Meeting preparation
## Finalize agenda
## Prepare materials
### Previous minutes
### Performance data
### Proposal
## Arrange venue
### Schedule
### Check equipment
```

## struct-flow (--layout tight)

```heading2diagram -t struct-flow --layout tight
(the same heading format)
```
````

| Block options | Generated diagrams |
|---|---|
| `-t hier-block hier-flow hier-mind` | `hier-block`, `hier-flow`, `hier-mind` (default settings) |
| `-t struct-flow --layout tight` | `struct-flow` |

## Example 2 — Shapes, colors, and edge labels

Input: `example2_en.md` / Result: `out2_en.md`

```text
# fr-rect;Meeting preparation
## Finalize agenda
## stadium;Prepare materials:#FAF
### Previous minutes
### Performance data
### Proposal
## hex;Arrange venue:#0FF
### |Attendees confirmed|solidArrow;lean-r;Schedule
### |Venue confirmed|solidArrow;Check equipment
```

| Block options |
|---|
| `-t hier-block --direction LR --layout tight` |
| `-t hier-flow --direction LR` |
| `-t hier-mindlabel --direction LR` |
| `-t struct-flow --layout tight` |

This example shows per-element attributes such as frame shapes, colors, and edge labels. Because `hier-mindlabel` cannot express frame shapes or per-element line types, warnings are written to standard error during conversion.

## Example 3 — Fishbone and reversed hierarchy

Input: `example3_en.md` / Result: `out3_en.md`

| Block options |
|---|
| `-t fishBone` |
| `-t hier-flow --direction RL --line thickArrow --arrowDirection reverse` |

## Example 4 — Venn diagram

Input: `example4_en.md` / Result: `out4_en.md` (block options `-t venn`)

## Example 5 — Table

Input: `example5_en.md` / Result: `out5_en.md` (block options `-t table1c`)

## Example 6 — Quadrant chart

Input: `example6_en.md` / Result: `out6_en.md` (block options `-t quadrant`)

## Example 7 — Pie chart

Input: `example7_en.md` / Result: `out7_en.md` (block options `-t pie`)

Each item can be written in the form `item name:value:#color`.

```text
# Breakdown of working time
## Prepare materials:60:#aff
## Arrange venue:40:#afa
## Schedule:30:#ffa
## Finalize agenda:15:#faa
```

## Example 8 — Star diagram

Input: `example8_en.md` / Result: `out8_en.md`

The first-level element is the center. The second-level elements are placed clockwise around it, starting directly above the center, in the order in which they are written. Each block occupies one grid column, and grid rows and columns without blocks are removed. One empty row for the label is kept on the side where a labeled line runs mainly vertically.

```text
# circle;Meeting preparation:#ffd
## Finalize agenda
## |Previous minutes|solidArrow;Prepare materials
## |Attendees confirmed|solidArrow;fr-rect;Arrange venue:#0FF
## |Venue confirmed|dottedArrow;Schedule
## rounded;Check equipment
```

| Block options | Main settings |
|---|---|
| `-t star` | Default |
| `-t star --degree 30 --line dotted` | Rotates the whole layout 30 degrees clockwise and makes dotted lines the default (per-element line types take precedence) |
| `-t star --layout spacyXY` | Inserts one empty column between adjacent occupied columns and one empty row between adjacent occupied rows to widen the spacing between blocks |

## Example 9 — Genogram

Input: `example9_en.md` / Result: `out9_en.md` (block options `-t genogram`)

```text
# mBlack-filled;Grandfather=---=fGrandmother
## mFather(H)=---=fMother(H)
### fSister
### mClient(H)
### mI2;Brother1
### mI2;Brother2
## fAunt=//=m
### q
```

- The grandparents are a couple with a solid relation (`=---=`), and the grandfather is black-filled (`Black-filled;`).
- The father and mother live together (`(H)`). Their children are a sister, the index person (`Client`, also living together), and twin brothers (`I2;`). The twins are connected to one relation block of the parents and to each other.
- The aunt has a `//` relation with a man without a name (`m`), and they have a child of unspecified sex (`q`).

The English markers `Client`, `Black-filled;`, `borderless;`, `dotted;`, and `(H)` can be used instead of the Japanese markers `本人`, `黒塗り;`, `無枠;`, `点線;`, and `(同)`.

## Example 10 — Reverse and bidirectional arrows

Input: `example10_en.md` / Result: `out10_en.md`

This example shows the reverse and bidirectional arrows added in version 2.0.0 in `hier-block` and `star`.

```text
# Meeting preparation
## solidArrow;Finalize agenda
## solidReverseArrow;Prepare materials
## solidBidirectionalArrow;Arrange venue
## dottedBidirectionalArrow;Schedule
## thickBidirectionalArrow;Check equipment
```

| Block options |
|---|
| `-t hier-block` |
| `-t star` |

## Checking the results

Run the following from the repository root to check that the converted results exactly match the current program output:

```sh
python -m unittest discover -s tests -v
```
