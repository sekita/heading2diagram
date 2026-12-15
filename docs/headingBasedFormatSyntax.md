# Heading Format Syntax

## 1. Heading Format

The heading format is a text notation that represents a hierarchical structure by the number of `#` characters written at the beginning of a line [2]. Increasing the number of `#` characters by one represents a child element of the parent element, while elements with the same number of `#` characters represent sibling elements at the same hierarchy level.

The heading format is written in a Markdown document as a code block whose opening fence has the info string `heading2diagram` (a heading2diagram block). After `heading2diagram` on the opening fence line, the diagram types to generate and the options for the entire diagram (block options) are written (Sections 3 and 4).

````markdown
```heading2diagram -t hier-flow --direction LR
# Meeting preparation
## Finalize agenda
## Prepare materials
```
````

A Markdown document may contain any number of heading2diagram blocks. Each block is replaced with a code block containing the generated diagram source, while text outside the blocks and code blocks in other languages are output unchanged. Fences use three or more backticks or three or more tildes, and the closing fence uses the same character at least as many times as the opening fence. A heading2diagram block written inside another code block is not converted.

The types of diagrams that can be generated from the heading format are shown in **Table 1**, organized by the type of information to be represented. The diagram type ID is specified with the `-t` block option. Several type IDs may be listed after `-t`; the corresponding diagrams are output in the order listed.

**Table 1. Quick Reference for the Heading Format**

| **What You Want to Represent** | **Diagram Type ID** | **Input Overview** |
|---|---|---|
| Represent a hierarchy or classification as a mind map | hier-mind | Use a single first-level element, and describe lower levels by increasing the number of `#` characters. See Table 2 for attribute specifications. |
| Represent a hierarchy or classification as a flowchart | hier-flow | Use a single first-level element, and describe lower levels by increasing the number of `#` characters. See Table 2 for attribute specifications. |
| Represent a hierarchy or classification in a grid layout | hier-block | Use a single first-level element, and describe lower levels by increasing the number of `#` characters. See Table 2 for attribute specifications. |
| Represent a mind map with labels on connecting lines | hier-mindlabel | Use the same format as `hier-mind` and specify labels for the connecting lines. This type is automatically selected for a mind map containing labels. |
| Represent a procedure or flow | struct-flow | Multiple first-level elements may be specified. Increasing the number of `#` characters creates a lower level, and elements at the same level are connected in the order in which they are written. See Table 2 for attribute specifications. |
| Represent causal relationships as a fishbone diagram | fishBone | Describe the result at the first level, major categories of causes at the second level, and individual causes at the third and subsequent levels. |
| Represent proportions or breakdowns as a pie chart | pie | Use the first level as the title and describe second-level elements in the form `element name:value`. To specify a color, append `:#color` to the end. |
| Represent sets and their intersections as a Venn diagram | venn | Describe sets at the first level, intersections of two sets at the second level, and intersections of three sets at the third level. The corresponding sets are determined by their order of appearance. |
| Represent information consisting of rows and columns. Make the header row and column N bold. `c` centers the elements. | table, tableN, tablec, tableNc | Each first-level element becomes the first column of a row, and the following second-level elements become the second and subsequent columns. Specify `1`, `2`, or `3` for N. |
| Represent four quadrants based on two perspectives | quadrant | Specify two first-level elements representing the left and right sides of the horizontal axis. Under each, specify two second-level elements representing the lower and upper parts of the vertical axis. Each quadrant may contain up to nine third-level elements: the first is the quadrant heading, and up to eight subsequent elements are items within the quadrant. |
| Represent a central element and its surrounding elements as a radial (star) diagram | star | Use a single first-level element as the center, and describe the surrounding elements at the second level. The second-level elements are placed clockwise around the center in the order in which they are written. Third and lower levels must not be used. See Table 2 for attribute specifications. |
| Represent family relationships as a genogram | genogram | Describe the top generation at the first level, and the children's generations by increasing the number of `#` characters. Each element is one person or a couple written as `person=relation=person`. See Section 3. Generated only when specified explicitly with `-t`. |

## 2. Attribute Specifications for Individual Elements

In `hier-mind`, `hier-flow`, `hier-block`, `struct-flow`, and `star`, attributes can be added to individual elements to specify the frame shape, labels on connecting lines, connecting-line type, and fill color (**Table 2**). These element-level specifications take precedence over the diagram-wide specifications in Table 4. In the following sections, the first three diagram types are collectively referred to as `hier-*`. This is only a collective term used for explanation and does not mean that `hier-*` can be specified as a diagram type ID.

Excluding the leading `#` characters used to indicate the hierarchy level, the basic format is as follows:

```text
[|label|][lineType;][shape;]text[:#color]
```

Here, square brackets `[]` are explanatory notation indicating that the enclosed item is optional; they are not written in the actual input. All four attributes may be omitted. If omitted, the default appearance is used: no label, a solid line, a rectangular frame, and the color defined by the execution environment.

`text` is the element name and must not be omitted. For example:

```text
|Waiting for response|solidArrow;fr-rect;Check equipment
```

This assigns the label `Waiting for response` to the line connecting to `Check equipment`, uses a solid arrow, and sets the frame shape to `fr-rect`.

### Connecting-Line Types

The following specifications can be used for connecting lines. The terms in parentheses are the English identifiers.

- Solid line (`solid`)
- Dotted line (`dotted`)
- Thick line (`thick`)
- Solid arrow (`solidArrow`)
- Dotted arrow (`dottedArrow`)
- Thick arrow (`thickArrow`)
- Solid reverse arrow (`solidReverseArrow`)
- Dotted reverse arrow (`dottedReverseArrow`)
- Thick reverse arrow (`thickReverseArrow`)
- Solid bidirectional arrow (`solidBidirectionalArrow`)
- Dotted bidirectional arrow (`dottedBidirectionalArrow`)
- Thick bidirectional arrow (`thickBidirectionalArrow`)

A reverse arrow points from the child element to the parent element, and a bidirectional arrow has arrowheads at both ends. Reverse and bidirectional arrows can be used in `hier-block` and `star`. If they are specified in `hier-flow` or `struct-flow`, a warning is issued and the line is treated as the same kind of line (solid, dotted, or thick) without arrowheads.

For `hier-mind`, line types containing arrows must not be used.

### Frame Shapes

The following specifications can be used for frame shapes. The terms in parentheses are the English identifiers.

- Rectangle (`rect`)
- Rounded rectangle (`rounded`)
- Stadium (`stadium`)
- Subroutine rectangle (`fr-rect`)
- Cylinder (`cyl`)
- Circle (`circle`)
- Asymmetric shape (`odd`)
- Diamond (`diam`)
- Hexagon (`hex`)
- Right-leaning parallelogram (`lean-r`)
- Left-leaning parallelogram (`lean-l`)
- Trapezoid (`trap-b`)
- Inverted trapezoid (`trap-t`)
- Double circle (`dbl-circ`)
- Borderless (`borderless`)

`Right-leaning parallelogram` and `Left-leaning parallelogram` indicate shapes whose vertical sides are inclined to the right and left, respectively.

For `hier-mind`, the default frame shape is a rectangle, and only `rounded` and `borderless` may be specified as alternative frame shapes.

### Color

Colors are specified as three- or six-digit hexadecimal RGB values prefixed with `#`.

Examples:

```text
:#f88
:#ff8888
```

If a label is specified on a connecting line in `hier-mind`, `hier-mindlabel` is automatically used.

**Table 2. Attribute Values for hier-mind, hier-flow, hier-block, struct-flow, and star**

| **Attribute** | **Position / Format** | **Description** |
|---|---|---|
| Label on connecting line | `|label|` | A string displayed on the connecting line from the parent element to the current element |
| Connecting-line type | `lineType;` | The type of connecting line leading to the current element. Arrows are not permitted in `hier-mind`. Reverse and bidirectional arrows are available only in `hier-block` and `star`. |
| Frame shape | `shape;` | The shape of the frame surrounding the current element. Not applicable to `hier-mind`. |
| Fill color | `:#color` | The color inside the frame of the current element |

## 3. Writing a Genogram

In `genogram`, the heading level is the generation. Describe the top generation at the first level, and the children's generations by increasing the number of `#` characters. Each element is one person, or a couple written as `person=relation=person`. Several first-level elements may be written. The notation was completely revised in version 2.2.0.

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

A person is written as an optional leading modifier, a sex identifier, optional markers, and the display text (**Table 3**). If the display text is omitted, a blank figure is drawn. The Japanese markers `本人`, `黒塗り;`, `無枠;`, `点線;`, and `(同)` may be used instead of `Client`, `Black-filled;`, `borderless;`, `dotted;`, and `(H)`.

**Table 3. Persons and Couples in genogram**

| **Notation** | **Meaning** | **Rendering** |
|---|---|---|
| Sex identifier `m`, `f`, or `q` at the start of a person (full-width `ｍ`, `ｆ`, `ｑ` also accepted) | Male, female, unspecified | Rectangle, circle, trapezoid frame |
| `person=relation text=person` | Couple (solid relation) | A rounded block showing the relation text (for example `---` or `//`) between the two, joined by solid lines. If the relation text is empty, the block is blank. |
| `person=.relation text=person` | Couple (dotted relation) | The same, joined by dotted lines |
| `Client` right after the sex identifier | Self (the index person) | Very thick border (8px) |
| `Black-filled;` right after the sex identifier | Black-filled person | Black fill with white text |
| `(H)` at the end of the display text (`（H）`, `(同)`, `（同）` also accepted) | Living together | Light yellow fill with a thick border |
| `I<number>;` or `M<number>;` right after the sex identifier | Multiple birth (the number is the count) | The children are connected to one relation block of the parents. With `I` the children are also joined to each other; with `M` they are not. |
| `dotted;` at the start of a person | Child connected to the parents with a dotted line | Dotted parent-child line |
| `borderless;` at the start of a person | Person without a frame (the sex identifier may be omitted) | No border and no fill |

The children of a couple are connected to the relation block between the couple. In a couple element of a child generation, the left person is the child of the parents (the right person is used if the left display text is empty and the right one is not), so the blood relative should be written on the left. Siblings are placed from left to right in the order in which they are written, so they should be written from oldest to youngest. Persons at the same level with the same sex identifier, modifiers, and display text are merged into one person, which makes it possible to represent remarriage and the family of a spouse. Persons with an empty display text, or with a display text consisting only of `✕`, `X`, or `x`, are not merged.

Labels on connecting lines, line types, frame shapes, and colors are not used in `genogram`. A single-person element with children, a person with neither a sex identifier nor `borderless;`, an element with exactly one `=`, and couples that form a cycle within a generation violate the input conditions.

## 4. Block Options for the Entire Diagram

For `hier-*`, `struct-flow`, `star`, and `genogram`, options can be added to the opening fence line of a heading2diagram block to change the overall diagram direction, connecting lines, spacing, and other settings. Options are written in the same form as command-line options, and values containing spaces are quoted.

````text
```heading2diagram -t star --degree 30 --line dotted
````

The values available for each option are shown in **Table 4**. For each option, the first value listed is the default.

**Table 4. Block Options for the Entire Diagram  
(Options that do not apply to the selected diagram type are ignored. The first value is the default.)**

| **Option** | **Applicable Diagram Types** | **Values** | **Meaning** |
|---|---|---|---|
| `-t` (`--type`) | all | Type IDs in Table 1 (one or more) | Specifies the diagram types to generate. If omitted, every type whose input conditions are met is generated, excluding `genogram` and the table variants other than `table`. |
| `--direction` | hier-* | TB (TD), LR, RL, BT | Specifies the direction in which the hierarchy expands. |
| `--line` | hier-*, struct-flow, star | solid, dotted, thick, solidArrow, dottedArrow, thickArrow, solidReverseArrow, dottedReverseArrow, thickReverseArrow, solidBidirectionalArrow, dottedBidirectionalArrow, thickBidirectionalArrow | Specifies the default connecting-line type used throughout the diagram. |
| `--layout` | hier-*, struct-flow, star, genogram | normal, tight, spacyX, spacyY, spacyXY, spacyPadding | Specifies spacing and margins between elements. `spacyPadding` increases the padding between the frame and the element name. For `star`, each block occupies one grid column and grid rows and columns without blocks are removed (`normal` and `tight` give the same layout); `spacyX`, `spacyY`, and `spacyXY` insert one empty column between adjacent occupied columns (including the center column) and one empty row between adjacent occupied rows, respectively. |
| `--arrowDirection` | hier-flow, hier-block, star | default, reverse | Specifies the direction of arrows when arrows are used. `reverse` reverses the default direction. |
| `--curve` | hier-flow | default, linear, bumpX, bumpY, step, cardinal, catmullRom, monotoneX, monotoneY, natural | Specifies the type of curve used for connecting lines. See the Mermaid documentation for details. |
| `--degree` | star | 0, or any number | Specifies the angle, in degrees, of the first surrounding element. 0 is directly above the center, and angles increase clockwise. The other elements are placed at equal angular intervals. |

## 5. Design Policy for Input Errors

The heading format is designed to continue processing as far as possible even when part of the input contains errors, so that problematic portions can still be identified and reviewed as text. Therefore, the following policies are adopted for input errors.

### (1) Continue Processing

For lines that cannot be interpreted as headings, empty lines, or specifications that do not conform to the required format, a warning is issued and the relevant portion is ignored. Processing then continues as far as possible. A heading2diagram block without a closing fence is treated as extending to the end of the file, with a warning.

### (2) Recovery from Local Errors

If a hierarchy level is skipped—for example, if `###` appears immediately after `#`—the relevant line is treated as a child element of the preceding line, and a warning is issued. In this way, a local input error does not immediately cause the entire generation process to fail.

### (3) Identification of Problematic Locations

Warnings and errors are written to standard error as single-line text messages containing the line number. Line numbers refer to the whole Markdown document, and diagram-level warnings and errors indicate the line number of the opening fence of the block concerned as `line N`. Each message uses a short format beginning with `warning:` or `error:`, making sequential review with a screen reader easier. The message text is in English.

If `-t` is not specified in the block options, the required input conditions for each diagram type (**Table 1**) are evaluated individually. If the input does not satisfy the conditions for a particular diagram type, generation of only that type is skipped, while generation continues for other types whose conditions are satisfied.

On the other hand, if a diagram type is explicitly specified using `-t` and the input does not satisfy the conditions required for that type, the unmet conditions are reported as errors and processing terminates. Errors in block options (an unknown type ID, a value outside the allowed choices, and so on) are also reported as errors. When an error occurs, the first error is reported and the program exits, and nothing is output for the document.
