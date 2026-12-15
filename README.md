# heading2diagram

**heading2diagram** is a command-line tool that converts a Markdown-like heading format, written in a Markdown document, into Mermaid or PlantUML diagram source.

- Japanese: [README_jp.md](README_jp.md)
- Heading-format grammar: [docs/headingBasedFormatSyntax.md](docs/headingBasedFormatSyntax.md)
- Examples: [examples/README.md](examples/README.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)

## Version

`2.2.0`

In version 2.2.0, the notation of `genogram` has been completely revised. Couples are joined with `=relation=`, as in `mFather=---=fMother`, and persons living together, multiple births, black-filled persons, borderless persons, and children connected with dotted lines can be represented. The same person at the same level is merged into one, so several family lines can be drawn in one diagram. The 2.1.0 markers `&結婚`, `&離婚`, `亡`, and `＊` are no longer accepted. Warning and error messages are now in English. See [Changes from 2.1.0](#changes-from-210) for details.

In version 2.1.0, `star` always uses a grid layout in which each block occupies one grid column, and the spacing between blocks is adjusted with `--layout spacyX` / `spacyY` / `spacyXY` (`--span`, `--radius`, and `--blockWidth` have been removed). The self (index person) in `genogram` is now drawn with a very thick border while keeping the gender-specific shape. See [Changes from 2.0.0](#changes-from-200) for details.

In version 2.0.0, the heading format is written inside code fences, so a single Markdown file can contain several diagrams. This release also adds the `genogram` diagram type and reverse and bidirectional arrow line types, and improves `--layout tight` for `star`. See [Migrating from 1.1.0](#migrating-from-110) for how to update existing inputs.

## Requirements

- Python 3.10 or later
- No third-party Python packages; the program uses only the standard library

To view the diagrams themselves, display the generated code with a Mermaid or PlantUML renderer.

## Usage

Write a code block whose opening fence has the info string `heading2diagram` in a Markdown document, and put the heading format inside it. After `heading2diagram` on the opening fence line, write the diagram types and diagram-wide options (block options).

````markdown
# Meeting materials

The preparation tasks as a hierarchical flowchart:

```heading2diagram -t hier-flow --direction LR
# Meeting preparation
## Finalize agenda
## Prepare materials
### Previous minutes
### Proposal
## Arrange venue
```

The surrounding text is kept as is.
````

Convert the document as follows:

```sh
python heading2diagram.py INPUT.md
```

Write the result to a file with `-o` / `--output`:

```sh
python heading2diagram.py INPUT.md -o OUTPUT.md
```

Each `heading2diagram` block is replaced with a code block containing the generated diagram source (```` ```mermaid ```` for Mermaid, ```` ```plantuml ```` for PlantUML). Text outside the blocks and the contents of code blocks in other languages are copied unchanged.

- A Markdown file may contain any number of `heading2diagram` blocks.
- Listing several diagram types after `-t` in one block emits each diagram in turn, separated by blank lines.
- Fences may use three or more backticks (```` ``` ````) or three or more tildes (`~~~`).
- A `heading2diagram` block nested inside another code block (for example, one fenced with four backticks) is not converted. This is useful for showing input examples in documentation.

## Block options

Block options are written after `heading2diagram` on the opening fence line, in the same form as command-line options. Quote values that contain spaces.

````text
```heading2diagram -t star --degree 30 --line dotted
````

Select diagram types with `-t` / `--type`.

- If `-t` is omitted, the program checks the input conditions of the default diagram types (all types except `genogram` and the table variants other than `table`) and generates every compatible type. Types whose conditions are not met are skipped with a warning.
- If a type is explicitly requested with `-t` and its input conditions are not met, the program exits with an error.
- Errors in block options (an unknown type ID, a value outside the allowed choices, and so on) also cause the program to exit with an error.

When the program exits with an error, it writes no output file (and nothing to standard output). The command line accepts only the input file and `-o`; run `python heading2diagram.py -h` to check.

## Heading format

Hierarchy is represented by the number of `#` characters at the beginning of a line. An additional `#` denotes a child element, while headings with the same number of `#` characters are siblings. Put one or more spaces after the `#` characters.

```text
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

Blank lines inside a block are ignored. Lines that are neither headings nor blank are ignored with a warning.

## Diagram types

| Purpose | Type ID |
|---|---|
| Hierarchy/classification mind map | `hier-mind` |
| Mind map with edge labels | `hier-mindlabel` |
| Grid/block hierarchy | `hier-block` |
| Hierarchy/classification flowchart | `hier-flow` |
| Fishbone / cause-and-effect diagram | `fishBone` |
| Pie chart | `pie` |
| Venn diagram | `venn` |
| Table | `table`, `tablec`, `table1`, `table1c`, `table2`, `table2c`, `table3`, `table3c` |
| Procedure / structural flow | `struct-flow` |
| Quadrant chart | `quadrant` |
| Radial (star) diagram: a central element and its surrounding elements | `star` |
| Family relationships as a genogram | `genogram` |

When an input containing edge labels is requested as `hier-mind`, the program automatically generates `hier-mindlabel`. `genogram` is not a default type; request it with `-t genogram`.

### Star diagram (`star`)

Write the central element at the first level and the surrounding elements at the second level. The surrounding elements are placed clockwise around the center, starting directly above it (adjustable with `--degree`), in the order in which they are written. Third and lower levels must not be used.

````markdown
```heading2diagram -t star
# circle;Meeting preparation:#ffd
## Finalize agenda
## |Previous minutes|solidArrow;Prepare materials
## |Attendees confirmed|solidArrow;fr-rect;Arrange venue:#0FF
## |Venue confirmed|dottedArrow;Schedule
## rounded;Check equipment
```
````

Each block occupies one grid column. The surrounding elements are placed on the grid along their angles from the center, and grid rows and columns without blocks are removed. For a labeled line that runs mainly vertically, one empty row is kept on that side for the label; for a labeled line in the same row as the center, one empty column is kept on that side.

- `--layout normal` / `tight`: the compact layout described above (both give the same layout).
- `--layout spacyX` / `spacyY` / `spacyXY`: one empty column is inserted between adjacent occupied columns (including the center column), and one empty row between adjacent occupied rows, respectively.
- `--layout spacyPadding`: the same placement as `normal`, with more padding between the frame and the element name.

### Genogram (`genogram`)

The notation of `genogram` has been completely revised in version 2.2.0. The heading level is the generation: write the top generation at the first level, and describe the children's generations by increasing the number of `#` characters. Each element is either one person or a couple written as `person=relation=person`. Several first-level elements may be written.

````markdown
```heading2diagram -t genogram
# mBlack-filled;Grandfather=---=fGrandmother
## mFather(H)=---=fMother(H)
### fSister
### mClient(H)
### mI2;Brother1
### mI2;Brother2
## fAunt=//=m
### q
```
````

| Notation | Meaning | Rendering |
|---|---|---|
| Leading `m` / `f` / `q` of a person (full-width `ｍ` / `ｆ` / `ｑ` also accepted) | Male / female / unspecified | Rectangle / circle / trapezoid frame |
| Text after the sex identifier | Display text (omit it for a blank figure) | Text in the frame |
| `person=relation text=person` | Couple (solid relation) | A rounded block showing the relation text (for example `---` or `//`) between the two, joined by solid lines |
| `person=.relation text=person` | Couple (dotted relation) | The same, joined by dotted lines |
| `Client` (or `本人`) right after the sex identifier | Self (the index person) | Very thick border (8px) |
| `Black-filled;` (or `黒塗り;`) right after the sex identifier | Black-filled person | Black fill with white text |
| `(H)` at the end of the display text (`（H）`, `(同)`, and `（同）` also accepted) | Living together | Light yellow fill with a thick border |
| `I<number>;` / `M<number>;` right after the sex identifier | Multiple birth (the number is the count) | Connected to the parents through one relation block. With `I` the children are also joined to each other; with `M` they are not |
| Leading `dotted;` (or `点線;`) of a person | Child connected to the parents with a dotted line | Dotted parent-child line |
| Leading `borderless;` (or `無枠;`) of a person | Person without a frame (the sex identifier may be omitted) | No border and no fill |

- The children of a couple are connected to the relation block between the couple. Only a couple element may have children.
- In a couple element of a child generation, the left person is the child of the parents (the right person is used if the left display text is empty and the right one is not). Write the blood relative on the left.
- Siblings are placed from left to right in the order in which they are written. Write them from oldest to youngest.
- Persons at the same level with the same sex identifier, modifiers, and display text are merged into one person. This represents remarriage and the family of a spouse. Persons with an empty display text, or with a display text consisting only of `✕`, `X`, or `x`, are not merged.
- `--layout` changes the spacing between generations and horizontally (`tight`: no empty row between generations; `spacyY` / `spacyXY`: two rows; otherwise one row; `spacyX` / `spacyXY` also widen horizontally).
- Labels (`|label|`), line types, shapes, and colors are not used. `borderless;` and `dotted;` are interpreted as `genogram` notation.

## Per-element attributes

For `hier-mind`, `hier-flow`, `hier-block`, `struct-flow`, and `star`, the basic element syntax is:

```text
[|label|][lineType;][shape;]text[:#color]
```

Square brackets indicate optional parts and are not entered literally.

Example:

```text
|Waiting for response|solidArrow;fr-rect;Check equipment
```

This assigns the label `Waiting for response` to the line leading to `Check equipment`, draws that line as a solid arrow, and uses the `fr-rect` frame shape.

### Line types

Reverse and bidirectional arrows were added in version 2.0.0. Japanese names (shown in parentheses) can be used as well.

| Identifier | `hier-mind` | `hier-flow`, `struct-flow` | `hier-block`, `star` |
|---|---|---|---|
| `solid` (実線) | ✓ | ✓ | ✓ |
| `dotted` (点線) | ✓ | ✓ | ✓ |
| `thick` (太線) | ✓ | ✓ | ✓ |
| `solidArrow` (実線矢印) | △ | ✓ | ✓ |
| `dottedArrow` (点線矢印) | △ | ✓ | ✓ |
| `thickArrow` (太線矢印) | △ | ✓ | ✓ |
| `solidReverseArrow` (実線逆矢印) | △ | △ | ✓ |
| `dottedReverseArrow` (点線逆矢印) | △ | △ | ✓ |
| `thickReverseArrow` (太線逆矢印) | △ | △ | ✓ |
| `solidBidirectionalArrow` (実線双方向矢印) | △ | △ | ✓ |
| `dottedBidirectionalArrow` (点線双方向矢印) | △ | △ | ✓ |
| `thickBidirectionalArrow` (太線双方向矢印) | △ | △ | ✓ |

△ means that a warning is issued and the line is drawn as the same kind of line (solid, dotted, or thick) without arrowheads. A reverse arrow points from the child to the parent; a bidirectional arrow has arrowheads at both ends. In `hier-mind`, per-element line types cannot be used (they are ignored with a warning); only the diagram-wide `--line` is effective.

### Frame shapes

| Identifier | Shape |
|---|---|
| `rect` | Rectangle |
| `rounded` | Rounded rectangle |
| `stadium` | Stadium |
| `fr-rect` | Subroutine rectangle |
| `cyl` | Cylinder |
| `circle` | Circle |
| `odd` | Asymmetric shape |
| `diam` | Diamond |
| `hex` | Hexagon |
| `lean-r` | Right-leaning parallelogram |
| `lean-l` | Left-leaning parallelogram |
| `trap-b` | Trapezoid |
| `trap-t` | Inverted trapezoid |
| `dbl-circ` | Double circle |
| `borderless` | Borderless |

In `hier-mind`, only `rounded` and `borderless` can be expressed as alternative frame shapes.

### Color

Colors are three- or six-digit hexadecimal RGB values prefixed with `#`, such as `:#f88` or `:#ff8888`.

See [docs/headingBasedFormatSyntax.md](docs/headingBasedFormatSyntax.md) for diagram-specific input conditions and error-handling rules.

## Global options

These are written as block options on the opening fence line.

| Option | Main diagram types | Values |
|---|---|---|
| `--direction` | `hier-*` | `TB`, `TD`, `BT`, `LR`, `RL` |
| `--layout` | `hier-*`, `struct-flow`, `star`, `genogram` | `tight`, `normal`, `spacyX`, `spacyY`, `spacyXY`, `spacyPadding` |
| `--line` | `hier-*`, `struct-flow`, `star` | Any of the twelve line-type identifiers above |
| `--arrowDirection` | `hier-flow`, `hier-block`, `star` | `default`, `reverse` |
| `--curve` | `hier-flow` | `default`, `linear`, `bumpX`, `bumpY`, `cardinal`, `catmullRom`, `monotoneX`, `monotoneY`, `natural`, `step` |
| `--degree` | `star` | Angle of the first surrounding element in degrees (default `0` = directly above, clockwise) |

Here `hier-*` is a collective term for `hier-mind`, `hier-mindlabel`, `hier-block`, and `hier-flow`, not an actual type ID. See the grammar document for details.

## Changes from 2.1.0

Version 2.2.0 changes the following:

- The notation of `genogram` has been completely revised. The 2.1.0 markers `&結婚`, `&離婚`, `亡`, and `＊` are no longer accepted, so rewrite such inputs in the notation of [Genogram](#genogram-genogram). For example, `mGrandfather&結婚fGrandmother` becomes `mGrandfather=---=fGrandmother`, and `m亡Grandfather` can be written as `mBlack-filled;Grandfather`.
- Several first-level elements may be written in `genogram`, and the same person at the same level is merged into one.
- Warning and error messages are now in English (for example `error: line 1: pie: input condition not satisfied: ...`). When an error occurs, the program reports the first error and exits (no output file is created).

## Changes from 2.0.0

Version 2.1.0 changes the following:

- `--span`, `--radius`, and `--blockWidth` of `star` have been removed. Writing them on the opening fence line now causes a block option error, so delete them. Use `--layout spacyX` / `spacyY` / `spacyXY` to adjust the spacing between blocks.
- `star` always uses a grid layout based on the 2.0.0 `--layout tight`, regardless of `--layout`. An empty row for a line label is kept only when the labeled line runs mainly vertically (the row difference from the center is at least the column difference); when a labeled line is in the same row as the center, an empty column is kept on that side.
- The self (`本人`) in `genogram` is drawn with a very thick border on the gender-specific shape (rectangle, trapezoid, or circle) instead of a double-frame shape (`fr-rect`, `hex`, or `dbl-circ`).
- Blocks in warnings and errors are now written as `N行目のheading2diagramブロック`. When errors occur in several blocks or diagram types, all of them are reported before the program exits (in 2.2.0, messages are in English and the program exits at the first error).

## Migrating from 1.1.0

In 1.1.0, the input file contained only the heading format, and diagram types and options were given on the command line. In 2.0.0, wrap the content of the input file in a `heading2diagram` block and move the options to the opening fence line:

```sh
# 1.1.0
python heading2diagram.py input.md -t hier-flow --direction LR -o output.md
```

````markdown
<!-- input.md for 2.0.0 -->
```heading2diagram -t hier-flow --direction LR
# Meeting preparation
## Finalize agenda
```
````

```sh
# 2.0.0
python heading2diagram.py input.md -o output.md
```

The following have also changed:

- The `## typeId (options)` heading that preceded each diagram in the output is no longer emitted.
- `--span`, `--radius`, and `--blockWidth` of `star` are no longer available (removed in 2.1.0).
- If the input file contains no `heading2diagram` block, the program issues a warning and copies the input unchanged.

## Examples

The `examples/` directory contains ten English input documents (`example1_en.md` to `example10_en.md`) and their converted results (`out1_en.md` to `out10_en.md`). Each input is a Markdown document containing one or more `heading2diagram` blocks.

```text
examples/
├── example1_en.md   # Basic hierarchy (several types from one block)
├── example2_en.md   # Shapes, colors, and edge labels
├── example3_en.md   # Fishbone / reversed hierarchy
├── example4_en.md   # Venn diagram
├── example5_en.md   # Table
├── example6_en.md   # Quadrant chart
├── example7_en.md   # Pie chart
├── example8_en.md   # Star diagram (including --layout spacyXY)
├── example9_en.md   # Genogram
└── example10_en.md  # Reverse and bidirectional arrows
```

See [examples/README.md](examples/README.md) for the inputs and their results.

## Tests

Run the regression tests with the standard library's `unittest` module:

```sh
python -m unittest discover -s tests -v
```

The current release has been checked so that all converted results in `examples/` exactly match the output of `heading2diagram.py`, that content outside `heading2diagram` blocks is copied unchanged, that errors in block options (including the removed `star` options) and unmet input conditions cause an error exit, and that all errors are reported when there are several.

## Error handling

The program is designed to continue processing as far as possible even when part of the input contains errors.

- Lines that cannot be interpreted as headings are ignored with a warning.
- If a heading level is skipped, the line is treated as a child of the preceding level, with a warning.
- A block without a closing fence extends to the end of the file, with a warning.
- Warnings and errors are written to standard error in English. Line numbers refer to the whole Markdown file, and diagram-level warnings and errors include `line N` (the line number of the opening fence). When an error occurs, the program reports the first error and exits.
- If `-t` is omitted, only the diagram types whose conditions are not met are skipped.
- If a diagram type is given with `-t`, a violation of its conditions is an error.

## Repository layout

```text
heading2diagram/
├── heading2diagram.py
├── README.md
├── README_jp.md
├── CHANGELOG.md
├── CITATION.cff
├── LICENSE
├── VERSION
├── MANIFEST.sha256
├── docs/
│   ├── 見出し形式文法.md
│   └── headingBasedFormatSyntax.md
├── examples/
│   ├── README.md
│   ├── README_jp.md
│   ├── example1.md ... example10.md         # Japanese inputs
│   ├── example1_en.md ... example10_en.md   # English inputs
│   ├── out1.md ... out10.md                 # Japanese results
│   └── out1_en.md ... out10_en.md           # English results
└── tests/
    └── test_examples.py
```

## License

This repository is prepared for release under the [MIT License](LICENSE).

## Citation

Citation metadata are provided in [`CITATION.cff`](CITATION.cff).
