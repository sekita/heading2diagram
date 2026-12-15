#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""heading2diagram: 見出し形式Markdownからダイアグラム定義を生成する。

標準ライブラリのみを使用する（Python 3.8 以上）。
変数名・関数名は lowerCamelCase、クラス名は UpperCamelCase とする。

使い方:
    python heading2diagram.py INPUT.md [-o OUTPUT.md]

仕様の解釈を決めた箇所には「解釈:」で始まるコメントを付けた。
"""

import argparse
import math
import re
import shlex
import sys
import unicodedata

# ---------------------------------------------------------------------------
# 定数
# ---------------------------------------------------------------------------

DIAGRAM_TYPES = [
    "hier-mind", "hier-mindlabel", "hier-block", "hier-flow", "fishBone",
    "pie", "venn", "table", "tablec", "table1", "table1c", "table2",
    "table2c", "table3", "table3c", "struct-flow", "quadrant", "star",
    "genogram",
]
TABLE_TYPES = ["table", "tablec", "table1", "table1c", "table2", "table2c",
               "table3", "table3c"]
# -t 省略時に生成する図種（3.1 の表の順。hier-mind / hier-mindlabel は入力に応じてどちらか一方）
DEFAULT_TYPES = ["hier-mind", "hier-block", "hier-flow", "fishBone", "pie",
                 "venn", "table", "struct-flow", "quadrant", "star"]
PLANTUML_TYPES = {"hier-mind", "hier-mindlabel"} | set(TABLE_TYPES)

DIRECTIONS = ["TB", "TD", "BT", "LR", "RL"]
LAYOUTS = ["tight", "normal", "spacyX", "spacyY", "spacyXY", "spacyPadding"]
LINE_STYLES = [
    "dotted", "solid", "thick", "dottedArrow", "solidArrow", "thickArrow",
    "solidReverseArrow", "dottedReverseArrow", "thickReverseArrow",
    "solidBidirectionalArrow", "dottedBidirectionalArrow",
    "thickBidirectionalArrow",
]
ARROW_DIRECTIONS = ["default", "reverse"]
CURVES = ["default", "linear", "bumpX", "bumpY", "cardinal", "catmullRom",
          "monotoneX", "monotoneY", "natural", "step"]

# 線種名（日本語名・英語名）→ 英語名
LINE_NAMES = {
    "実線": "solid", "点線": "dotted", "太線": "thick",
    "実線矢印": "solidArrow", "点線矢印": "dottedArrow", "太線矢印": "thickArrow",
    "実線逆矢印": "solidReverseArrow", "点線逆矢印": "dottedReverseArrow",
    "太線逆矢印": "thickReverseArrow",
    "実線双方向矢印": "solidBidirectionalArrow",
    "点線双方向矢印": "dottedBidirectionalArrow",
    "太線双方向矢印": "thickBidirectionalArrow",
}
for lineStyleName in LINE_STYLES:
    LINE_NAMES[lineStyleName] = lineStyleName

# 形状名（日本語名・英語名）→ 英語名
SHAPE_NAMES = {
    "四角": "rect", "角丸": "rounded", "スタ": "stadium", "サブ": "fr-rect",
    "円柱": "cyl", "円形": "circle", "非対": "odd", "ひし": "diam",
    "六角": "hex", "四右": "lean-r", "四左": "lean-l", "台形": "trap-b",
    "逆台": "trap-t", "重円": "dbl-circ", "無枠": "borderless",
}
for shapeEnglishName in list(SHAPE_NAMES.values()):
    SHAPE_NAMES[shapeEnglishName] = shapeEnglishName

SHAPE_FORMATS = {
    "rect": ('["', '"]'), "rounded": ('("', '")'), "stadium": ('(["', '"])'),
    "fr-rect": ('[["', '"]]'), "cyl": ('[("', '")]'), "circle": ('(("', '"))'),
    "odd": ('>"', '"]'), "diam": ('{"', '"}'), "hex": ('{{"', '"}}'),
    "lean-r": ('[/"', '"/]'), "lean-l": ('[\\"', '"\\]'),
    "trap-b": ('[/"', '"\\]'), "trap-t": ('[\\"', '"/]'),
    "dbl-circ": ('((("', '")))'), "borderless": ('["', '"]'),
}

ARROW_STRIP = {
    "solid": "solid", "dotted": "dotted", "thick": "thick",
    "solidArrow": "solid", "dottedArrow": "dotted", "thickArrow": "thick",
    "solidReverseArrow": "solid", "dottedReverseArrow": "dotted",
    "thickReverseArrow": "thick", "solidBidirectionalArrow": "solid",
    "dottedBidirectionalArrow": "dotted", "thickBidirectionalArrow": "thick",
}
REVERSE_OR_BIDIRECTIONAL = {
    "solidReverseArrow", "dottedReverseArrow", "thickReverseArrow",
    "solidBidirectionalArrow", "dottedBidirectionalArrow",
    "thickBidirectionalArrow",
}
FLOW_OPERATORS = {
    "solid": "---", "dotted": "-.-", "thick": "===",
    "solidArrow": "-->", "dottedArrow": "-.->", "thickArrow": "==>",
}
BLOCK_OPERATORS = {
    "solid": "---", "dotted": "-.-", "thick": "===",
    "solidArrow": "--->", "dottedArrow": "-.->", "thickArrow": "===>",
    "solidReverseArrow": "<---", "dottedReverseArrow": "<-.-",
    "thickReverseArrow": "<===",
    "solidBidirectionalArrow": "<--->", "dottedBidirectionalArrow": "<-.->",
    "thickBidirectionalArrow": "<===>",
}
# --arrowDirection reverse（block の記法。5.4）
BLOCK_REVERSED = {
    "solidArrow": "solidReverseArrow", "dottedArrow": "dottedReverseArrow",
    "thickArrow": "thickReverseArrow",
    "solidReverseArrow": "solidArrow", "dottedReverseArrow": "dottedArrow",
    "thickReverseArrow": "thickArrow",
}
FLOW_DIRECTION_REVERSED = {"TB": "BT", "TD": "BT", "BT": "TB", "LR": "RL",
                           "RL": "LR"}

GRID_SCALE_X = 1.2
GRID_SCALE_Y = 1.7
GRID_MAX_SCALE = 1000

BLOCK_FRONTMATTER = ["---", "config:", "  block:", "    padding: 30", "---"]
FULL_WIDTH_SPACE = "　"

COLOR_RE = re.compile(r":#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})$")
BAD_COLOR_RE = re.compile(r":#\S*$")
NAME_SEMICOLON_RE = re.compile(r"([^ \t;]*);")
HEADING_RE = re.compile(r"^(#+)(?:[ \t]+(.*))?$")
NUMBER_RE = re.compile(r"[0-9]+(\.[0-9]+)?")


# ---------------------------------------------------------------------------
# 例外とメッセージ
# ---------------------------------------------------------------------------

class InputError(Exception):
    """エラー終了（1）となる入力エラー。"""


class ConditionError(Exception):
    """図種の入力条件違反（4.4）。"""


class BlockOptionError(Exception):
    """ブロックオプションのエラー（3章）。"""


class BlockOptionParser(argparse.ArgumentParser):
    """error() で終了せず例外を送出する ArgumentParser。"""

    def error(self, message):
        raise BlockOptionError(message)

    def exit(self, status=0, message=None):
        raise BlockOptionError(message or "invalid block option")


class Messenger:
    """警告・エラーの出力（stderr）。同じ警告は1回のみ出力する。"""

    def __init__(self, stream=None):
        self.stream = stream if stream is not None else sys.stderr
        self.seenWarnings = set()

    # 解釈: 文面が完全に一致する警告を1回だけ出す。
    def warn(self, message, lineNo=None, dedupeKey=None):
        text = ("warning: line %d: %s" % (lineNo, message)) if lineNo else ("warning: " + message)
        key = dedupeKey if dedupeKey is not None else text
        if key in self.seenWarnings:
            return
        self.seenWarnings.add(key)
        self.stream.write(text + "\n")

    def error(self, message):
        self.stream.write("error: " + message + "\n")


# ---------------------------------------------------------------------------
# 共通の小道具
# ---------------------------------------------------------------------------

def quoteMermaid(text):
    """Mermaid 出力用の置換（5.2）。"""
    return text.replace('"', "#quot;")


def formatNode(nodeId, shape, text):
    """4.3 の書式でノード定義を作る。"""
    prefix, suffix = SHAPE_FORMATS.get(shape or "rect", SHAPE_FORMATS["rect"])
    return nodeId + prefix + quoteMermaid(text) + suffix


def formatGridRow(cells, singleSpace="space"):
    """1行分のセル（None は空セル）を block の行に整形する（10.1）。"""
    parts = []
    emptyRun = 0
    for cell in cells:
        if cell is None:
            emptyRun += 1
            continue
        if emptyRun:
            parts.append(singleSpace if emptyRun == 1 else "space:%d" % emptyRun)
            emptyRun = 0
        parts.append(cell)
    if emptyRun:
        parts.append(singleSpace if emptyRun == 1 else "space:%d" % emptyRun)
    return " ".join(parts)


def displayWidth(text):
    """表示幅（8.3.2）。"""
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width


def roundHalfAway(value):
    """0 から遠い側へ丸める（10.9）。"""
    if value == 0:
        return 0
    sign = 1 if value > 0 else -1
    return int(sign * math.floor(abs(value) + 0.5))


def styleLinesForNodes(nodes):
    """6章冒頭の共通の色の出力規則による style 行。"""
    lines = []
    for node in nodes:
        borderless = node.shape == "borderless"
        if node.color and borderless:
            lines.append("style %s fill:%s,stroke:none" % (node.nodeId, node.color))
        elif node.color:
            lines.append("style %s fill:%s" % (node.nodeId, node.color))
        elif borderless:
            lines.append("style %s fill:none,stroke:none" % node.nodeId)
    return lines


def blockEdge(left, right, lineStyle, label, arrowReverse):
    """block の記法の線（5.3・5.4）。"""
    if arrowReverse:
        lineStyle = BLOCK_REVERSED.get(lineStyle, lineStyle)
    operator = BLOCK_OPERATORS[lineStyle]
    if label:
        return '%s -- "%s" %s %s' % (left, quoteMermaid(label), operator, right)
    return "%s %s %s" % (left, operator, right)


def spreadsheetLetters(index):
    """0 始まりの番号を a, b, …, z, aa, ab, … に変換する（10.11.4）。"""
    letters = ""
    index += 1
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("a") + remainder) + letters
    return letters


# ---------------------------------------------------------------------------
# 見出し行の解析（4.1）と木の構築（4.2）
# ---------------------------------------------------------------------------

class Node:
    """見出し形式の木の節。"""

    def __init__(self, lineNo, rawLevel, label, lineType, shape, text, color):
        self.lineNo = lineNo
        self.rawLevel = rawLevel
        self.label = label
        self.lineType = lineType
        self.shape = shape
        self.text = text
        self.color = color
        self.level = 0
        self.children = []
        self.parent = None
        self.nodeId = ""


class ParsedHeading:
    """見出し行の解析結果。"""

    def __init__(self, lineNo, level, content):
        self.lineNo = lineNo
        self.level = level
        self.content = content  # 前後の空白を除いた内容（空なら内容が空の見出し行）
        self.label = None
        self.hasLabel = False
        self.lineType = None
        self.shape = None
        self.text = ""
        self.color = None


def parseContent(heading, warnFn):
    """4.1 の解析規則で内容を分解する。warnFn(message) は警告関数。"""
    rest = heading.content
    match = COLOR_RE.search(rest)
    if match:
        heading.color = "#" + match.group(1)
        rest = rest[:match.start()]
    elif BAD_COLOR_RE.search(rest):
        warnFn("color specification after ':#' is not 3 or 6 hex digits; treated as part of the text")
    labelTaken = False
    while True:
        if rest.startswith("|"):
            if labelTaken:
                warnFn("label specified twice; the rest is treated as text")
                break
            closeIndex = rest.find("|", 1)
            if closeIndex < 0:
                warnFn("label has no closing '|'; treated as text")
                break
            labelText = rest[1:closeIndex].strip()
            labelTaken = True
            heading.hasLabel = True
            if labelText == "":
                warnFn("empty label '||'; treated as no label")
            else:
                heading.label = labelText
            rest = rest[closeIndex + 1:].lstrip(" \t")
            continue
        match = NAME_SEMICOLON_RE.match(rest)
        if match:
            name = match.group(1)
            if name in LINE_NAMES:
                if heading.lineType is not None:
                    warnFn("line type specified twice ('%s;'); the rest is treated as text" % name)
                    break
                heading.lineType = LINE_NAMES[name]
            elif name in SHAPE_NAMES:
                if heading.shape is not None:
                    warnFn("shape specified twice ('%s;'); the rest is treated as text" % name)
                    break
                heading.shape = SHAPE_NAMES[name]
            else:
                warnFn("unknown line type or shape name '%s;' (possible typo); treated as text" % name)
                break
            rest = rest[match.end():].lstrip(" \t")
            continue
        break
    heading.text = rest.strip()


def scanBodyLines(bodyLines, firstLineNo, messenger, warnModifiers, warnEmpty):
    """heading2diagramブロックの本文を走査して見出し行の一覧を返す。

    warnModifiers: 4.1 の解析規則の警告を出すか（genogram 以外の図種があるとき）
    warnEmpty: 内容が空の見出し行の警告を出すか（table系以外の図種があるとき）
    """
    headings = []
    for offset, line in enumerate(bodyLines):
        lineNo = firstLineNo + offset
        if line.strip(" \t\u000b\f") == "":
            continue
        match = HEADING_RE.match(line)
        if not match:
            if re.match(r"^#+\S", line):
                messenger.warn("'#' is not followed by a space (possible heading typo); line ignored", lineNo)
            else:
                messenger.warn("not a heading line; ignored", lineNo)
            continue
        level = len(match.group(1))
        content = (match.group(2) or "").strip(" \t")
        heading = ParsedHeading(lineNo, level, content)

        def warnFn(message, lineNo=lineNo):
            if warnModifiers:
                messenger.warn(message, lineNo)

        if content == "":
            if warnEmpty:
                messenger.warn("empty heading line: ignored except in table types (treated as an empty cell there)", lineNo)
        else:
            parseContent(heading, warnFn)
            if heading.text == "" and warnEmpty:
                messenger.warn("heading text is empty after parsing: ignored except in table types (treated as an empty cell there)", lineNo)
        headings.append(heading)
    return headings


def buildTree(entries, messenger, warnSkips=True):
    """4.2 の規則で木を作る。entries は (heading, text) のリスト。"""
    roots = []
    stack = []  # stack[k] は実効レベル k+1 の直近の節
    previousLevel = 0
    for heading, node in entries:
        level = heading.level
        if level > previousLevel + 1:
            if warnSkips:
                messenger.warn("heading level skip (level %d after level %d); treated as a child of the previous heading" % (level, previousLevel), heading.lineNo)
            level = previousLevel + 1
        node.level = level
        del stack[level - 1:]
        if level == 1:
            roots.append(node)
        else:
            parent = stack[level - 2]
            node.parent = parent
            parent.children.append(node)
        stack.append(node)
        previousLevel = level
    return roots


def assignNodeIds(roots):
    """5.1 のノードIDを付ける。"""
    for index, root in enumerate(roots, 1):
        root.nodeId = "N%d" % index
        assignChildIds(root)


def assignChildIds(node):
    for index, child in enumerate(node.children, 1):
        child.nodeId = "%s_%d" % (node.nodeId, index)
        assignChildIds(child)


def iterDepthFirst(roots):
    for root in roots:
        yield from iterSubtree(root)


def iterSubtree(node):
    yield node
    for child in node.children:
        yield from iterSubtree(child)


def iterBreadthFirst(roots):
    """レベル順（幅優先）に節をたどる。"""
    current = list(roots)
    while current:
        nextLevel = []
        for node in current:
            yield node
            nextLevel.extend(node.children)
        current = nextLevel


def maxDepth(roots):
    return max((node.level for node in iterDepthFirst(roots)), default=0)


class Trees:
    """1つのブロックから作る3種類の木。"""

    def __init__(self, headings, messenger):
        normalEntries = []
        tableEntries = []
        genogramEntries = []
        for heading in headings:
            if heading.content != "" and heading.text != "":
                normalEntries.append((heading, Node(heading.lineNo, heading.level, heading.label, heading.lineType, heading.shape, heading.text, heading.color)))
            tableText = heading.text if heading.content != "" else ""
            tableEntries.append((heading, Node(heading.lineNo, heading.level, None, None, None, tableText, None)))
            if heading.content != "":
                genogramEntries.append((heading, Node(heading.lineNo, heading.level, None, None, None, heading.content, None)))
        self.headings = headings
        self.normalEntries = normalEntries
        self.tableEntries = tableEntries
        self.genogramEntries = genogramEntries
        self.messenger = messenger
        self._normal = None
        self._table = None
        self._genogram = None

    def normal(self):
        if self._normal is None:
            self._normal = buildTree(self.normalEntries, self.messenger)
            assignNodeIds(self._normal)
        return self._normal

    def table(self):
        if self._table is None:
            self._table = buildTree(self.tableEntries, self.messenger)
            assignNodeIds(self._table)
        return self._table

    def genogram(self):
        if self._genogram is None:
            self._genogram = buildTree(self.genogramEntries, self.messenger)
        return self._genogram


# ---------------------------------------------------------------------------
# 生成の文脈
# ---------------------------------------------------------------------------

class Options:
    """ブロックオプション。"""

    def __init__(self, namespace):
        self.types = namespace.type
        self.direction = namespace.direction or "TB"
        self.layout = namespace.layout or "normal"
        self.line = namespace.line or "solid"
        self.arrowDirection = namespace.arrowDirection or "default"
        self.curve = namespace.curve or "default"
        self.degree = namespace.degree if namespace.degree is not None else 0.0


class Context:
    """図種の生成に必要な情報。"""

    def __init__(self, trees, options, messenger, fenceLineNo, explicit):
        self.trees = trees
        self.options = options
        self.messenger = messenger
        self.fenceLineNo = fenceLineNo
        self.explicit = explicit

    def warn(self, message, dedupeKey=None):
        self.messenger.warn(message, self.fenceLineNo, dedupeKey)


def requireOneRoot(roots, typeId):
    if len(roots) != 1:
        raise ConditionError("%s requires exactly one root (level-1 heading), found %d" % (typeId, len(roots)))


# ---------------------------------------------------------------------------
# hier-mind / hier-mindlabel（6.1, 6.2）
# ---------------------------------------------------------------------------

def hasNonRootLabel(roots):
    return any(node.label for node in iterDepthFirst(roots) if node.level > 1)


def hasAnyLabel(roots):
    return any(node.label for node in iterDepthFirst(roots))


def generateMindmap(ctx, typeId, withLabels):
    roots = ctx.trees.normal()
    requireOneRoot(roots, typeId)
    options = ctx.options
    nodes = list(iterDepthFirst(roots))
    if any(node.shape and node.shape not in ("borderless", "rounded") for node in nodes):
        ctx.warn("%s: PlantUML mindmap cannot express node shapes; shape names other than borderless/rounded are ignored" % typeId)
    if any(node.lineType for node in nodes):
        ctx.warn("%s: PlantUML mindmap cannot change the line type per node; line type names are ignored" % typeId)
    direction = options.direction
    if direction == "BT":
        ctx.warn("%s: direction BT is not supported by PlantUML mindmap; treated as TB" % typeId)
        direction = "TB"
    lineStyle = options.line
    if lineStyle not in ("solid", "dotted", "thick"):
        ctx.warn("%s: PlantUML mindmap cannot draw arrows; --line %s is treated as %s" % (typeId, lineStyle, ARROW_STRIP[lineStyle]))
        lineStyle = ARROW_STRIP[lineStyle]
    if withLabels and roots[0].label:
        ctx.warn("%s: label on the root is ignored" % typeId)

    if options.layout == "tight":
        padding, margin = 3, 2
    elif options.layout == "normal":
        padding, margin = 3, 5
    else:
        padding, margin = 5, 10

    out = ["@startmindmap", "<style>", "mindmapDiagram {", "  node {",
           "    RoundCorner 0", "    Padding %d" % padding, "    Margin %d" % margin, "  }"]
    for node in nodes:
        rounded = node.shape == "rounded"
        if rounded or node.color:
            out.append("  .%sNode {" % node.nodeId)
            if rounded:
                out.append("    RoundCorner 8")
            if node.color:
                out.append("    BackgroundColor %s" % node.color)
            out.append("  }")
    if lineStyle == "dotted":
        out += ["  arrow {", "    LineStyle 2-2", "  }"]
    elif lineStyle == "thick":
        out += ["  arrow {", "    LineThickness 4", "  }"]
    out += ["}", "</style>"]
    if direction in ("TB", "TD"):
        out.append("top to bottom direction")
        vertical = True
    elif direction == "LR":
        out.append("left to right direction")
        vertical = False
    else:
        out.append("right to left direction")
        vertical = False
    if lineStyle == "dotted":
        altLabel = ":" if vertical else "…"
    else:
        altLabel = "|" if vertical else "-"

    def bodyLine(node, depth):
        stars = "*" * depth + ("_" if node.shape == "borderless" else "")
        line = stars + " " + node.text
        if node.shape == "rounded" or node.color:
            line += " <<%sNode>>" % node.nodeId
        return line

    def emit(node, depth):
        out.append(bodyLine(node, depth))
        labelled = withLabels and any(child.label for child in node.children)
        for child in node.children:
            if labelled:
                out.append("*" * (depth + 1) + "_ " + (child.label or altLabel))
                emit(child, depth + 2)
            else:
                emit(child, depth + 1)

    emit(roots[0], 1)
    out.append("@endmindmap")
    return out


# ---------------------------------------------------------------------------
# hier-flow（6.3）
# ---------------------------------------------------------------------------

def warnReverseArrows(ctx, typeId, nodes):
    """5.3.1: flowchart系・struct-flow で逆矢印・双方向矢印を使うときの警告。"""
    used = ctx.options.line in REVERSE_OR_BIDIRECTIONAL or any(
        node.lineType in REVERSE_OR_BIDIRECTIONAL for node in nodes)
    if used:
        ctx.warn("%s: this diagram type cannot express reverse or bidirectional arrows; arrows are removed" % typeId)


def effectiveFlowLine(lineStyle):
    if lineStyle in REVERSE_OR_BIDIRECTIONAL:
        return ARROW_STRIP[lineStyle]
    return lineStyle


def generateHierFlow(ctx):
    roots = ctx.trees.normal()
    requireOneRoot(roots, "hier-flow")
    options = ctx.options
    nodes = list(iterDepthFirst(roots))
    warnReverseArrows(ctx, "hier-flow", [node for node in nodes if node.level > 1])
    padding, nodeSpacing, rankSpacing = 8, 30, 30
    horizontal = options.direction in ("LR", "RL")
    layout = options.layout
    if layout == "tight":
        nodeSpacing = rankSpacing = 15
    elif layout == "spacyXY":
        nodeSpacing = rankSpacing = 50
    elif layout == "spacyX":
        if horizontal:
            rankSpacing = 50
        else:
            nodeSpacing = 50
    elif layout == "spacyY":
        if horizontal:
            nodeSpacing = 50
        else:
            rankSpacing = 50
    elif layout == "spacyPadding":
        padding = 16
    out = ["---", "config:", "  flowchart:", "    padding: %d" % padding,
           "    nodeSpacing: %d" % nodeSpacing, "    rankSpacing: %d" % rankSpacing,
           "    diagramPadding: 5", "---"]
    if options.curve != "default":
        out.append('%%{init:{"flowchart":{"curve":"' + options.curve + '"}}}%%')
    reverse = options.arrowDirection == "reverse"
    direction = FLOW_DIRECTION_REVERSED[options.direction] if reverse else options.direction
    out.append("flowchart " + direction)
    defined = set()

    def ref(node):
        if node.nodeId in defined:
            return node.nodeId
        defined.add(node.nodeId)
        return formatNode(node.nodeId, node.shape, node.text)

    root = roots[0]
    if not root.children:
        out.append(ref(root))
    for parent in iterBreadthFirst(roots):
        for child in parent.children:
            lineStyle = effectiveFlowLine(child.lineType or options.line)
            operator = FLOW_OPERATORS[lineStyle]
            labelPart = ('|"%s"|' % quoteMermaid(child.label)) if child.label else ""
            if reverse:
                left = ref(child)
                right = ref(parent)
            else:
                left = ref(parent)
                right = ref(child)
            if labelPart:
                out.append("%s %s %s%s" % (left, operator, labelPart, right))
            else:
                out.append("%s %s %s" % (left, operator, right))
    styles = styleLinesForNodes(nodes)
    if styles:
        out.append("")
        out += styles
    return out


# ---------------------------------------------------------------------------
# hier-block（6.4, 10.1〜10.4）
# ---------------------------------------------------------------------------

def tightLevelCoordinates(roots, depth):
    """10.1 の tight 時のレベル座標 t(L) と T。"""
    gaps = {}
    for level in range(1, depth):
        gaps[level] = 1 if any(node.label for node in iterDepthFirst(roots) if node.level == level + 1) else 0
    coordinate = {1: 1}
    for level in range(1, depth):
        coordinate[level + 1] = coordinate[level] + 1 + gaps[level]
    return coordinate, coordinate[depth]


def generateHierBlock(ctx):
    roots = ctx.trees.normal()
    requireOneRoot(roots, "hier-block")
    options = ctx.options
    nodes = list(iterDepthFirst(roots))
    depth = maxDepth(roots)
    # 10.2 位置決定
    positions = {}
    leafCounter = [0]

    def assign(node):
        if not node.children:
            leafCounter[0] += 1
            positions[node.nodeId] = leafCounter[0]
            return
        for child in node.children:
            assign(child)
        childPositions = [positions[child.nodeId] for child in node.children]
        positions[node.nodeId] = (min(childPositions) + max(childPositions)) // 2

    assign(roots[0])
    kMax = leafCounter[0]
    layout = options.layout
    spacyX = layout in ("spacyX", "spacyXY")
    spacyY = layout in ("spacyY", "spacyXY")
    tight = layout == "tight"
    tightCoordinate, tightTotal = tightLevelCoordinates(roots, depth)
    direction = "TB" if options.direction == "TD" else options.direction
    cellMap = {}
    if direction in ("TB", "BT"):
        width = 2 * kMax - 1 if spacyX else kMax
        if tight:
            rowCount = tightTotal
        elif spacyY:
            rowCount = 3 * depth - 2
        else:
            rowCount = 2 * depth - 1
        for node in nodes:
            col = 2 * positions[node.nodeId] - 1 if spacyX else positions[node.nodeId]
            if tight:
                row = tightCoordinate[node.level]
            elif spacyY:
                row = 3 * node.level - 2
            else:
                row = 2 * node.level - 1
            if direction == "BT":
                row = rowCount + 1 - row
            cellMap[(row, col)] = node
    else:
        if tight:
            width = tightTotal
        elif spacyX:
            width = 3 * depth - 2
        else:
            width = 2 * depth - 1
        rowCount = 2 * kMax - 1 if spacyY else kMax
        for node in nodes:
            if tight:
                col = tightCoordinate[node.level]
            elif spacyX:
                col = 3 * node.level - 2
            else:
                col = 2 * node.level - 1
            if direction == "RL":
                col = width + 1 - col
            row = 2 * positions[node.nodeId] - 1 if spacyY else positions[node.nodeId]
            cellMap[(row, col)] = node
    out = []
    if layout == "spacyPadding":
        out += BLOCK_FRONTMATTER
    out += ["block", "columns %d" % width]
    for row in range(1, rowCount + 1):
        cells = []
        for col in range(1, width + 1):
            node = cellMap.get((row, col))
            cells.append(formatNode(node.nodeId, node.shape, node.text) if node else None)
        out.append(formatGridRow(cells))
    reverse = options.arrowDirection == "reverse"
    edges = []
    for parent in iterBreadthFirst(roots):
        for child in parent.children:
            edges.append(blockEdge(parent.nodeId, child.nodeId, child.lineType or options.line, child.label, reverse))
    if edges:
        out.append("")
        out += edges
    styles = styleLinesForNodes(nodes)
    if styles:
        out.append("")
        out += styles
    return out


# ---------------------------------------------------------------------------
# struct-flow（10.5〜10.7）
# ---------------------------------------------------------------------------

def generateStructFlow(ctx):
    roots = ctx.trees.normal()
    if not roots:
        raise ConditionError("struct-flow requires at least one root")
    options = ctx.options
    nodes = list(iterDepthFirst(roots))
    warnReverseArrows(ctx, "struct-flow", nodes[1:] if len(roots) == 1 else [n for n in nodes if not (n.level == 1 and n is roots[0])])
    depth = maxDepth(roots)
    layout = options.layout
    tightCoordinate, tightTotal = tightLevelCoordinates(roots, depth)
    if layout == "tight":
        width = tightTotal
    elif layout in ("spacyX", "spacyXY"):
        width = 3 * depth - 2
    else:
        width = 2 * depth - 1
    spacyY = layout in ("spacyY", "spacyXY")

    def columnOf(level):
        if layout == "tight":
            return tightCoordinate[level]
        if layout in ("spacyX", "spacyXY"):
            return 3 * level - 2
        return 2 * level - 1

    groups = []
    for root in roots:
        rows = []

        def place(node, startNewRow):
            if startNewRow:
                rows.append({})
            rows[-1][columnOf(node.level)] = node
            for index, child in enumerate(node.children):
                place(child, index != 0)

        place(root, True)
        groups.append(rows)
    out = []
    if layout == "spacyPadding":
        out += BLOCK_FRONTMATTER
    out += ["block", "columns %d" % width]
    blankRow = formatGridRow([None] * width)
    for groupIndex, rows in enumerate(groups):
        if groupIndex > 0:
            out.append("")
            if spacyY:
                out.append(blankRow)
        for rowIndex, rowCells in enumerate(rows):
            if rowIndex > 0 and spacyY:
                out.append(blankRow)
            cells = []
            for col in range(1, width + 1):
                node = rowCells.get(col)
                cells.append(formatNode(node.nodeId, node.shape, node.text) if node else None)
            out.append(formatGridRow(cells))

    def lineOf(node):
        return effectiveFlowLine(node.lineType or options.line)

    def subtreeEdges(node, edges):
        for index, child in enumerate(node.children):
            if child.label:
                edges.append(blockEdge(node.nodeId, child.nodeId, lineOf(child), child.label, False))
            elif index == 0:
                edges.append(blockEdge(node.nodeId, child.nodeId, lineOf(child), None, False))
            else:
                edges.append(blockEdge(node.children[index - 1].nodeId, child.nodeId, lineOf(child), None, False))
            subtreeEdges(child, edges)

    # 解釈: ルートごとの区切りを空行で区切り、線の無い区切りは出力しない。
    segments = []
    for index, root in enumerate(roots):
        segment = []
        if index > 0:
            segment.append(blockEdge(roots[index - 1].nodeId, root.nodeId, lineOf(root), None, False))
        subtreeEdges(root, segment)
        if segment:
            segments.append(segment)
    for segment in segments:
        out.append("")
        out += segment
    styles = styleLinesForNodes(nodes)
    if styles:
        out.append("")
        out += styles
    return out


# ---------------------------------------------------------------------------
# fishBone（7）
# ---------------------------------------------------------------------------

def generateFishBone(ctx):
    roots = ctx.trees.normal()
    requireOneRoot(roots, "fishBone")
    out = ["ishikawa-beta"]
    for node in iterDepthFirst(roots):
        out.append("  " * node.level + node.text)
    return out


# ---------------------------------------------------------------------------
# pie（8.1）
# ---------------------------------------------------------------------------

def splitNameNumber(text):
    """最後の ':' で分割し、右側が数値なら (名称, 数値) を返す。"""
    index = text.rfind(":")
    if index < 0:
        return None
    name = text[:index].strip()
    number = text[index + 1:].strip()
    if not NUMBER_RE.fullmatch(number):
        return None
    return name, number


def generatePie(ctx):
    roots = ctx.trees.normal()
    requireOneRoot(roots, "pie")
    root = roots[0]
    if not root.children:
        raise ConditionError("pie requires at least one level-2 heading")
    if maxDepth(roots) >= 3:
        raise ConditionError("pie does not allow level 3 or deeper")
    slices = []
    for child in root.children:
        parsed = splitNameNumber(child.text)
        if parsed is None or parsed[0] == "":
            raise ConditionError("pie requires every level-2 heading to be 'name:number' (line %d)" % child.lineNo)
        slices.append((parsed[0], parsed[1], child.color))
    if len(slices) >= 13:
        ctx.warn("pie: 13 or more slices; colors are assigned up to the 12th slice")
    items = []
    for index, (name, number, color) in enumerate(slices, 1):
        if color and index <= 12:
            items.append('"pie%d":"%s"' % (index, color))
    items.append('"pieOpacity":1')
    out = ['%%{init: {"theme":"base","themeVariables":{']
    for index, item in enumerate(items):
        out.append("  " + item + ("," if index < len(items) - 1 else ""))
    out.append("}}}%%")
    out.append("pie showData")
    out.append("title " + root.text)
    for name, number, color in slices:
        out.append('"%s" : %s' % (quoteMermaid(name), number))
    return out


# ---------------------------------------------------------------------------
# venn（8.2）
# ---------------------------------------------------------------------------

def generateVenn(ctx):
    roots = ctx.trees.normal()
    nodes = list(iterDepthFirst(roots))
    if maxDepth(roots) > 3:
        raise ConditionError("venn allows at most 3 levels")
    levelOne = [node for node in nodes if node.level == 1]
    levelTwo = [node for node in nodes if node.level == 2]
    levelThree = [node for node in nodes if node.level == 3]
    if not 1 <= len(levelOne) <= 3:
        raise ConditionError("venn requires 1 to 3 level-1 headings, found %d" % len(levelOne))
    if len(levelTwo) > 3:
        raise ConditionError("venn allows at most 3 level-2 headings, found %d" % len(levelTwo))
    if len(levelThree) > 1:
        raise ConditionError("venn allows at most 1 level-3 heading, found %d" % len(levelThree))
    pairSets = [["N1", "N2"], ["N1", "N3"], ["N2", "N3"]]
    seenSets = set()
    setCount = 0
    pairCount = 0
    body = []
    styles = []
    for node in nodes:
        parsed = splitNameNumber(node.text)
        if parsed is None:
            name, number = node.text.strip(), None
        else:
            name, number = parsed
        if name == "":
            raise ConditionError("venn requires a non-empty name (line %d)" % node.lineNo)
        suffix = (":" + number) if number is not None else ""
        if node.level == 1:
            setCount += 1
            setId = "N%d" % setCount
            seenSets.add(setId)
            body.append('  set %s["%s"]%s' % (setId, quoteMermaid(name), suffix))
            region = setId
        else:
            if node.level == 2:
                required = pairSets[pairCount]
                pairCount += 1
            else:
                required = ["N1", "N2", "N3"]
            missing = [setId for setId in required if setId not in seenSets]
            if missing:
                raise ConditionError("venn: region %s (line %d) requires set(s) %s to appear before it" % (",".join(required), node.lineNo, ",".join(missing)))
            region = ",".join(required)
            body.append('  union %s["%s"]%s' % (region, quoteMermaid(name), suffix))
        if node.color:
            styles.append("  style %s fill:%s" % (region, node.color))
    out = ["venn-beta"] + body
    if styles:
        out.append("")
        out += styles
    return out


# ---------------------------------------------------------------------------
# table系（8.3）
# ---------------------------------------------------------------------------

def generateTable(ctx, typeId):
    roots = ctx.trees.table()
    if not roots:
        raise ConditionError("%s requires at least one root" % typeId)
    if maxDepth(roots) > 2:
        raise ConditionError("%s does not allow level 3 or deeper" % typeId)
    boldColumn = int(typeId[5]) if len(typeId) > 5 and typeId[5].isdigit() else 0
    centering = typeId.endswith("c")
    rows = []
    for root in roots:
        cells = [root.text] + [child.text for child in root.children]
        rows.append([FULL_WIDTH_SPACE if cell.replace(" ", "").replace("\t", "") == "" else cell for cell in cells])
    columnWidths = {}
    for cells in rows:
        for index, cell in enumerate(cells):
            columnWidths[index] = max(columnWidths.get(index, 0), displayWidth(cell))
    out = ["@startsalt", "{#"]
    for rowIndex, cells in enumerate(rows):
        parts = []
        for colIndex, cell in enumerate(cells):
            text = cell
            if boldColumn and (rowIndex == 0 or colIndex == boldColumn - 1):
                text = "<b>" + text + "</b>"
            if centering:
                pad = columnWidths[colIndex] - displayWidth(cell)
                count = pad // 2
                leftCount = count // 2
                rightCount = count - leftCount
                isLast = colIndex == len(cells) - 1
                text = FULL_WIDTH_SPACE * leftCount + text + ("" if isLast else FULL_WIDTH_SPACE * rightCount)
            parts.append(text)
        out.append("| " + " | ".join(parts))
    out += ["}", "@endsalt"]
    return out


# ---------------------------------------------------------------------------
# quadrant（9）
# ---------------------------------------------------------------------------

def formatHundredths(value):
    text = "%d.%02d" % (value // 100, value % 100)
    if text.endswith("0"):
        text = text[:-1]
    return text


def generateQuadrant(ctx):
    roots = ctx.trees.normal()
    if len(roots) != 2:
        raise ConditionError("quadrant requires exactly two roots, found %d" % len(roots))
    for root in roots:
        if len(root.children) != 2:
            raise ConditionError("quadrant requires exactly two level-2 headings under each root (line %d)" % root.lineNo)
        for child in root.children:
            if not 1 <= len(child.children) <= 9:
                raise ConditionError("quadrant requires 1 to 9 level-3 headings under each level-2 heading (line %d)" % child.lineNo)
    if maxDepth(roots) > 3:
        raise ConditionError("quadrant does not allow level 4 or deeper")
    quadrantOf = {
        (0, 0): 3, (0, 1): 2, (1, 0): 4, (1, 1): 1,
    }
    secondLevel = {}
    for rootIndex, root in enumerate(roots):
        for childIndex, child in enumerate(root.children):
            secondLevel[quadrantOf[(rootIndex, childIndex)]] = child
    out = []
    if any(node.color for node in secondLevel.values()):
        out += ["---", "config:", "  themeVariables:"]
        for number in range(1, 5):
            if secondLevel[number].color:
                out.append('    quadrant%dFill: "%s"' % (number, secondLevel[number].color))
        out.append("---")
    out.append("quadrantChart")
    out.append('  x-axis "%s" --> "%s"' % (quoteMermaid(roots[0].text), quoteMermaid(roots[1].text)))
    out.append('  y-axis "%s" --> "%s"' % (quoteMermaid(roots[0].children[0].text), quoteMermaid(roots[0].children[1].text)))
    for number in range(1, 5):
        out.append('  quadrant-%d "%s"' % (number, quoteMermaid(secondLevel[number].children[0].text)))
    for rootIndex, root in enumerate(roots):
        x = 25 if rootIndex == 0 else 75
        for childIndex, child in enumerate(root.children):
            base = 40 if childIndex == 0 else 90
            for j, point in enumerate(child.children[1:], 1):
                y = base - 5 * (j - 1)
                out.append('  "%s": [%s, %s] radius:0' % (quoteMermaid(point.text), formatHundredths(x), formatHundredths(y)))
    return out


# ---------------------------------------------------------------------------
# star（10.8〜10.10）
# ---------------------------------------------------------------------------

def computeStarCells(count, degree, labelled, layout):
    """10.9.1 の格子に基づく配置。戻り値は周辺ブロックのセル座標 (c, r) のリスト。"""
    cells = None
    for scale in range(1, GRID_MAX_SCALE + 1):
        candidate = []
        for index in range(count):
            theta = math.radians(degree + 360 * index / count)
            col = roundHalfAway(math.sin(theta) * GRID_SCALE_X * scale)
            row = roundHalfAway(-math.cos(theta) * GRID_SCALE_Y * scale)
            candidate.append((col, row))
        if len(set(candidate)) == count and (0, 0) not in candidate:
            cells = candidate
            break
    if cells is None:
        raise ConditionError("star: no placement found within GRID_MAX_SCALE")
    # 手順2: 詰め
    rowValues = sorted(set([0] + [row for _, row in cells]))
    colValues = sorted(set([0] + [col for col, _ in cells]))
    rowZero = rowValues.index(0)
    colZero = colValues.index(0)
    cells = [(colValues.index(col) - colZero, rowValues.index(row) - rowZero) for col, row in cells]
    # 手順3: 線ラベルの空き
    kUp = 0
    kDown = 0
    gapLeft = 0
    gapRight = 0
    for (col, row), hasLabel in zip(cells, labelled):
        if not hasLabel:
            continue
        if row == 0:
            if col < 0:
                gapLeft = 1
            elif col > 0:
                gapRight = 1
            continue
        if abs(row) >= abs(col):
            if row < 0:
                kUp = abs(row) if kUp == 0 else min(kUp, abs(row))
            else:
                kDown = row if kDown == 0 else min(kDown, row)
    moved = []
    for col, row in cells:
        if row < 0 and kUp >= 1 and row <= -kUp:
            row -= 1
        elif row > 0 and kDown >= 1 and row >= kDown:
            row += 1
        elif row == 0:
            if col < 0:
                col -= gapLeft
            elif col > 0:
                col += gapRight
        moved.append((col, row))
    cells = moved
    # 手順4: ブロック間の空白
    if layout in ("spacyX", "spacyXY"):
        colSet = set([0] + [col for col, _ in cells])
        cells = [(spreadValue(col, colSet), row) for col, row in cells]
    if layout in ("spacyY", "spacyXY"):
        rowSet = set([0] + [row for _, row in cells])
        cells = [(col, spreadValue(row, rowSet)) for col, row in cells]
    return cells


def spreadValue(value, valueSet):
    if value > 0:
        return value + sum(1 for q in valueSet if 0 < q <= value)
    if value < 0:
        return value - sum(1 for q in valueSet if value <= q < 0)
    return value


def generateStar(ctx):
    roots = ctx.trees.normal()
    requireOneRoot(roots, "star")
    root = roots[0]
    if not root.children:
        raise ConditionError("star requires at least one level-2 heading")
    if maxDepth(roots) >= 3:
        raise ConditionError("star does not allow level 3 or deeper")
    options = ctx.options
    children = root.children
    cells = computeStarCells(len(children), options.degree, [bool(child.label) for child in children], options.layout)
    allCells = [(0, 0)] + cells
    allNodes = [root] + children
    minCol = min(col for col, _ in allCells)
    maxCol = max(col for col, _ in allCells)
    minRow = min(row for _, row in allCells)
    maxRow = max(row for _, row in allCells)
    width = maxCol - minCol + 1
    cellMap = {cell: node for cell, node in zip(allCells, allNodes)}
    out = []
    if options.layout == "spacyPadding":
        out += BLOCK_FRONTMATTER
    out += ["block", "columns %d" % width]
    for row in range(minRow, maxRow + 1):
        rowCells = []
        for col in range(minCol, maxCol + 1):
            node = cellMap.get((col, row))
            rowCells.append(formatNode(node.nodeId, node.shape, node.text) if node else None)
        out.append(formatGridRow(rowCells))
    out.append("")
    reverse = options.arrowDirection == "reverse"
    for child in children:
        out.append(blockEdge(root.nodeId, child.nodeId, child.lineType or options.line, child.label, reverse))
    styles = styleLinesForNodes(allNodes)
    if styles:
        out.append("")
        out += styles
    return out


# ---------------------------------------------------------------------------
# genogram（10.11）
# ---------------------------------------------------------------------------

GENO_SEX = {"m": "m", "f": "f", "q": "q", "ｍ": "m", "ｆ": "f", "ｑ": "q"}
GENO_SHAPE = {"m": "rect", "f": "circle", "q": "trap-b", None: "rect"}
GENO_PREFIXES = [("無枠;", "borderless"), ("borderless;", "borderless"),
                 ("点線;", "dotted"), ("dotted;", "dotted")]
GENO_SUFFIXES = [("本人", "client"), ("Client", "client"),
                 ("黒塗り;", "black"), ("Black-filled;", "black")]
GENO_COHABIT_MARKS = [("(同)", "(同)"), ("（同）", "(同)"), ("(H)", "(H)"), ("（H）", "(H)")]
GENO_MULTIPLE_RE = re.compile(r"^([IＩMＭ])([0-9０-９]+);")


class GenoOccurrence:
    """人物の文字列1つの解釈結果（10.11.2）。"""

    def __init__(self):
        self.borderless = False
        self.dotted = False
        self.sex = None
        self.multiple = None  # ("I" | "M", n)
        self.client = False
        self.black = False
        self.cohabitant = False
        self.display = ""

    def mergeKey(self):
        return (self.sex, self.borderless, self.client, self.black, self.cohabitant, self.display)

    def mergeable(self):
        if self.display == "":
            return False
        return any(ch not in "✕Xx" for ch in self.display)


def parseGenoPerson(text):
    """人物の文字列を解釈する。性識別子も無枠も無ければ None を返す。"""
    occurrence = GenoOccurrence()
    rest = text.strip(" \t")
    progressed = True
    while progressed:
        progressed = False
        for token, kind in GENO_PREFIXES:
            if rest.startswith(token):
                setattr(occurrence, kind, True)
                rest = rest[len(token):]
                progressed = True
                break
    if rest and rest[0] in GENO_SEX:
        occurrence.sex = GENO_SEX[rest[0]]
        rest = rest[1:]
        match = GENO_MULTIPLE_RE.match(rest)
        if match:
            kind = "I" if match.group(1) in "IＩ" else "M"
            digits = unicodedata.normalize("NFKC", match.group(2))
            occurrence.multiple = (kind, int(digits))
            rest = rest[match.end():]
        progressed = True
        while progressed:
            progressed = False
            for token, kind in GENO_SUFFIXES:
                if rest.startswith(token):
                    setattr(occurrence, kind, True)
                    rest = rest[len(token):]
                    progressed = True
                    break
    elif not occurrence.borderless:
        return None
    rest = rest.strip(" \t")
    for mark, normalized in GENO_COHABIT_MARKS:
        if rest.endswith(mark):
            occurrence.cohabitant = True
            remaining = rest[:-len(mark)].strip(" \t")
            rest = (remaining + " " + normalized) if remaining else normalized
            break
    occurrence.display = rest
    return occurrence


class GenoPerson:
    """統合後の人物。"""

    def __init__(self, level, occurrence, order):
        self.level = level
        self.sex = occurrence.sex
        self.borderless = occurrence.borderless
        self.client = occurrence.client
        self.black = occurrence.black
        self.cohabitant = occurrence.cohabitant
        self.display = occurrence.display
        self.order = order
        self.childFirst = False
        self.personId = None
        self.leftList = []
        self.rightList = []
        self.couples = []
        self.group = None
        self.homeFrame = None


class GenoCouple:
    """夫婦（統合後）。"""

    def __init__(self, left, right, dotted, relationText, order):
        self.left = left
        self.right = right
        self.dotted = dotted
        self.relationText = relationText
        self.order = order
        self.frames = []
        self.childGroups = []
        self.symbolIndex = None
        self.nearSide = None
        self.coupleId = None
        self.blockCols = []
        self.interval = None

    def partner(self, person):
        return self.right if person is self.left else self.left

    def blockId(self, groupNumber):
        return "M" + self.coupleId[1:] + "%02d" % groupNumber


class GenoFrame:
    """子の枠。"""

    def __init__(self, person, dotted, multiple, isFirst):
        self.person = person
        self.dotted = dotted
        self.multiple = multiple
        self.isFirst = isFirst
        self.groupNumber = None
        self.indexInGroup = None
        self.parentCouple = None
        self.targetCol = None


class GenoFamily:
    """家族群。"""

    def __init__(self, level, persons):
        self.level = level
        self.persons = persons
        self.couples = []
        self.central = None
        self.sequence = []
        self.home = None
        self.number = None


class GenoUnit:
    """配置単位（10.11.5）。"""

    def __init__(self):
        self.occupancy = {}  # row -> [left, right]
        self.cells = []  # (row, col, item)
        self.anchor = 0

    def addCell(self, row, col, item):
        self.cells.append((row, col, item))
        self.extend(row, col, col)

    def extend(self, row, left, right):
        if row in self.occupancy:
            current = self.occupancy[row]
            current[0] = min(current[0], left)
            current[1] = max(current[1], right)
        else:
            self.occupancy[row] = [left, right]

    def shifted(self, shift):
        unit = GenoUnit()
        unit.occupancy = {row: [left + shift, right + shift] for row, (left, right) in self.occupancy.items()}
        unit.cells = [(row, col + shift, item) for row, col, item in self.cells]
        unit.anchor = self.anchor + shift
        return unit


def packUnits(units):
    """詰め配置。戻り値は (結果の単位, 各単位のずれ)。"""
    result = GenoUnit()
    shifts = []
    for index, unit in enumerate(units):
        if index == 0:
            shift = 0
        else:
            constraints = [result.occupancy[row][1] - left + 1 for row, (left, _) in unit.occupancy.items() if row in result.occupancy]
            if constraints:
                shift = max(constraints)
            else:
                # 解釈: 共通の世代行が無い場合（仕様上は起こらない）は全体の右端の右に置く。
                shift = max(right for _, right in result.occupancy.values()) - min(left for left, _ in unit.occupancy.values()) + 1
        shifts.append(shift)
        moved = unit.shifted(shift)
        result.cells.extend(moved.cells)
        for row, (left, right) in moved.occupancy.items():
            result.extend(row, left, right)
    return result, shifts


class GenogramBuilder:
    """genogram の生成（10.11）。"""

    def __init__(self, ctx):
        self.ctx = ctx
        self.roots = ctx.trees.genogram()

    def fail(self, message, lineNo):
        raise ConditionError("genogram: %s (heading line %d)" % (message, lineNo))

    # ---- 解析と統合 ----
    def analyze(self):
        if not self.roots:
            raise ConditionError("genogram requires at least one root")
        nodes = list(iterDepthFirst(self.roots))
        parsedNodes = []
        for node in nodes:
            text = node.text
            equalCount = text.count("=")
            if equalCount == 1:
                self.fail("the number of '=' must be 0 or at least 2", node.lineNo)
            if equalCount >= 2:
                first = text.index("=")
                second = text.rindex("=")
                relation = text[first + 1:second]
                dotted = relation.startswith(".")
                if dotted:
                    relation = relation[1:]
                relationText = relation.strip()
                leftOcc = parseGenoPerson(text[:first])
                rightOcc = parseGenoPerson(text[second + 1:])
                if leftOcc is None or rightOcc is None:
                    self.fail("a person has neither a sex identifier (m/f/q) nor 'borderless;'", node.lineNo)
                parsedNodes.append((node, [leftOcc, rightOcc], (dotted, relationText)))
            else:
                occurrence = parseGenoPerson(text)
                if occurrence is None:
                    self.fail("a person has neither a sex identifier (m/f/q) nor 'borderless;'", node.lineNo)
                if node.children:
                    self.fail("a heading of a single person has children (only a couple heading may have children)", node.lineNo)
                parsedNodes.append((node, [occurrence], None))
        self.depth = max(node.level for node in nodes)
        self.personsByLevel = {}
        self.couplesByLevel = {}
        mergeIndex = {}
        coupleIndex = {}
        unionParent = {}

        def find(person):
            while unionParent[person] is not person:
                unionParent[person] = unionParent[unionParent[person]]
                person = unionParent[person]
            return person

        orderCounter = [0]
        coupleCounter = [0]

        def getPerson(level, occurrence):
            key = (level,) + occurrence.mergeKey()
            if occurrence.mergeable() and key in mergeIndex:
                return mergeIndex[key], False
            orderCounter[0] += 1
            person = GenoPerson(level, occurrence, orderCounter[0])
            self.personsByLevel.setdefault(level, []).append(person)
            unionParent[person] = person
            if occurrence.mergeable():
                mergeIndex[key] = person
            return person, True

        for node, occurrences, relation in parsedNodes:
            level = node.level
            created = []
            persons = []
            for occurrence in occurrences:
                person, isNew = getPerson(level, occurrence)
                persons.append(person)
                created.append(isNew)
            node.genoCouple = None
            if relation is not None:
                left, right = persons
                key = frozenset([id(left), id(right)])
                if left is right:
                    self.fail("the couple relations form a cycle (a person is married to themselves)", node.lineNo)
                if key in coupleIndex:
                    couple = coupleIndex[key]
                else:
                    if find(left) is find(right):
                        self.fail("the couple relations in level %d form a cycle" % level, node.lineNo)
                    unionParent[find(left)] = find(right)
                    coupleCounter[0] += 1
                    couple = GenoCouple(left, right, relation[0], relation[1], coupleCounter[0])
                    coupleIndex[key] = couple
                    self.couplesByLevel.setdefault(level, []).append(couple)
                    left.rightList.append(couple)
                    right.leftList.append(couple)
                    left.couples.append(couple)
                    right.couples.append(couple)
                node.genoCouple = couple
                mainIndex = 0
                if occurrences[0].display == "" and occurrences[1].display != "":
                    mainIndex = 1
            else:
                mainIndex = 0
            if level >= 2:
                parentCouple = node.parent.genoCouple
                mainPerson = persons[mainIndex]
                mainOccurrence = occurrences[mainIndex]
                if created[mainIndex]:
                    mainPerson.childFirst = True
                if not any(frame.person is mainPerson for frame in parentCouple.frames):
                    frame = GenoFrame(mainPerson, mainOccurrence.dotted, mainOccurrence.multiple, created[mainIndex])
                    frame.parentCouple = parentCouple
                    parentCouple.frames.append(frame)
        # 子の群
        for level in sorted(self.couplesByLevel):
            for couple in self.couplesByLevel[level]:
                self.groupChildren(couple)
        # 家族群
        self.familiesByLevel = {}
        for level in sorted(self.personsByLevel):
            self.buildFamilies(level)

    def groupChildren(self, couple):
        frames = couple.frames
        groups = []
        index = 0
        while index < len(frames):
            frame = frames[index]
            if frame.multiple is None:
                groups.append([frame])
                index += 1
                continue
            kind, count = frame.multiple
            run = [frame]
            index += 1
            while index < len(frames) and len(run) < count and frames[index].multiple == frame.multiple:
                run.append(frames[index])
                index += 1
            if len(run) < count:
                self.ctx.warn("genogram: multiple-birth mark %s%d expects %d consecutive children but found %d" % (kind, count, count, len(run)), dedupeKey=("geno-multiple", id(run[0])))
            groups.append(run)
        couple.childGroups = groups
        for number, group in enumerate(groups, 1):
            for position, frame in enumerate(group, 1):
                frame.groupNumber = number
                frame.indexInGroup = position

    def buildFamilies(self, level):
        persons = self.personsByLevel[level]
        seen = set()
        families = []
        for person in sorted(persons, key=lambda p: p.order):
            if id(person) in seen:
                continue
            members = []
            stack = [person]
            seen.add(id(person))
            while stack:
                current = stack.pop()
                members.append(current)
                for couple in current.couples:
                    other = couple.partner(current)
                    if id(other) not in seen:
                        seen.add(id(other))
                        stack.append(other)
            members.sort(key=lambda p: p.order)
            family = GenoFamily(level, members)
            for member in members:
                member.group = family
            coupleSet = []
            for couple in self.couplesByLevel.get(level, []):
                if couple.left.group is family:
                    coupleSet.append(couple)
            family.couples = coupleSet
            candidates = members
            if level >= 2:
                childFirst = [member for member in members if member.childFirst]
                if childFirst:
                    candidates = childFirst
            family.central = sorted(candidates, key=lambda p: (-len(p.couples), p.order))[0]
            family.sequence = self.sequence(family.central, None)
            families.append(family)
        families.sort(key=lambda f: min(p.order for p in f.persons))
        for number, family in enumerate(families, 1):
            family.number = number
        self.familiesByLevel[level] = families

    def sequence(self, person, excluded):
        items = []
        for couple in person.leftList:
            if couple is excluded:
                continue
            items += self.sequence(couple.partner(person), couple)
            items.append(couple)
        items.append(person)
        for couple in person.rightList:
            if couple is excluded:
                continue
            items.append(couple)
            items += self.sequence(couple.partner(person), couple)
        return items

    # ---- ID ----
    def assignIds(self):
        for level in sorted(self.familiesByLevel):
            if level >= 2:
                for couple in self.couplesByLevel.get(level - 1, []):
                    for group in couple.childGroups:
                        for frame in group:
                            if frame.isFirst:
                                childId = couple.coupleId + "%02d" % frame.groupNumber
                                if len(group) > 1 or frame.multiple is not None:
                                    if frame.multiple is not None:
                                        childId += "_%d" % frame.indexInGroup
                                frame.person.personId = childId
            for family in self.familiesByLevel[level]:
                if level == 1:
                    family.central.personId = "N%d" % family.number
                elif family.central.personId is None:
                    # 解釈: 子として最初に出現した人物が無い家族群（仕様上は起こらない）は出現順で付ける。
                    family.central.personId = "N%d" % family.number
                self.assignCoupleSymbols(family)

    def assignCoupleSymbols(self, family):
        central = family.central
        queue = [central]
        visited = {id(central)}
        symbolCounter = 0
        while queue:
            person = queue.pop(0)
            candidates = [(couple, "left") for couple in person.rightList] + [(couple, "right") for couple in reversed(person.leftList)]
            for couple, nearSide in candidates:
                if couple.symbolIndex is not None:
                    continue
                couple.symbolIndex = symbolCounter
                couple.nearSide = nearSide
                couple.coupleId = central.personId + spreadsheetLetters(symbolCounter)
                symbolCounter += 1
                partner = couple.partner(person)
                if partner.personId is None:
                    partner.personId = couple.coupleId
                if id(partner) not in visited:
                    visited.add(id(partner))
                    queue.append(partner)
        for person in family.persons:
            if person.personId is None:
                person.personId = central.personId + "?"

    # ---- レイアウト ----
    def determineHomes(self):
        self.rowOrder = {1: list(self.familiesByLevel.get(1, []))}
        for level in range(1, self.depth):
            nextRow = []
            for family in self.rowOrder[level]:
                for item in family.sequence:
                    if isinstance(item, GenoCouple):
                        for frame in item.frames:
                            childFamily = frame.person.group
                            if childFamily.home is None:
                                childFamily.home = frame
                                nextRow.append(childFamily)
            for family in self.familiesByLevel.get(level + 1, []):
                if family.home is None and family not in nextRow:
                    nextRow.append(family)
            self.rowOrder[level + 1] = nextRow

    def personUnit(self, person):
        unit = GenoUnit()
        unit.addCell(person.level, 0, ("person", person))
        unit.anchor = 0
        return unit

    def frameUnit(self, frame):
        family = frame.person.group
        if family.home is frame:
            if len(family.persons) == 1:
                unit = self.personUnit(frame.person)
            else:
                unit = self.familyUnit(family)
            for row, col, item in unit.cells:
                if item[0] == "person" and item[1] is frame.person:
                    unit.anchor = col
            return unit
        unit = GenoUnit()
        unit.addCell(frame.person.level, 0, ("merge", frame))
        unit.anchor = 0
        return unit

    def childGroupUnit(self, group):
        units = [self.frameUnit(frame) for frame in group]
        packed, shifts = packUnits(units)
        pick = (len(group) - 1) // 2
        packed.anchor = units[pick].anchor + shifts[pick]
        return packed

    def coupleUnit(self, couple, level):
        if not couple.childGroups:
            unit = GenoUnit()
            unit.addCell(level, 0, ("block", couple, 1))
            return unit
        units = [self.childGroupUnit(group) for group in couple.childGroups]
        packed, shifts = packUnits(units)
        for number, (unit, shift) in enumerate(zip(units, shifts), 1):
            packed.addCell(level, unit.anchor + shift, ("block", couple, number))
        return packed

    def familyUnit(self, family):
        units = []
        for item in family.sequence:
            if isinstance(item, GenoCouple):
                units.append(self.coupleUnit(item, family.level))
            else:
                units.append(self.personUnit(item))
        packed, _ = packUnits(units)
        return packed

    def layout(self):
        self.determineHomes()
        topUnits = []
        for family in self.rowOrder[1]:
            if len(family.persons) == 1:
                topUnits.append(self.personUnit(family.persons[0]))
            else:
                topUnits.append(self.familyUnit(family))
        packed, _ = packUnits(topUnits)
        minLeft = min(left for left, _ in packed.occupancy.values())
        maxRight = max(right for _, right in packed.occupancy.values())
        self.width = maxRight - minLeft + 1
        self.grid = {}
        self.personPos = {}
        for row, col, item in packed.cells:
            col = col - minLeft + 1
            kind = item[0]
            if kind == "person":
                self.grid[(row, col)] = item
                self.personPos[id(item[1])] = (row, col)
            elif kind == "block":
                self.grid[(row, col)] = item
                item[1].blockCols.append((item[2], col))
            else:
                item[1].targetCol = col
        for level, couples in self.couplesByLevel.items():
            for couple in couples:
                cols = [col for _, col in couple.blockCols]
                couple.interval = [min(cols), max(cols)]
        self.adjustMerges()

    def orderedCouples(self, family):
        return sorted(family.couples, key=lambda c: c.symbolIndex)

    def adjustMerges(self):
        moved = set()
        for level in range(1, self.depth):
            for family in self.rowOrder.get(level, []):
                for couple in self.orderedCouples(family):
                    for group in couple.childGroups:
                        for frame in group:
                            if frame.person.group.home is frame:
                                continue
                            self.tryMove(frame, moved)

    def tryMove(self, frame, moved):
        person = frame.person
        if id(person) in moved or frame.targetCol is None:
            return
        row, current = self.personPos[id(person)]
        target = frame.targetCol
        familyCols = [self.personPos[id(member)][1] for member in person.group.persons]
        if target > current:
            if current != max(familyCols):
                return
            between = range(current + 1, target + 1)
        elif target < current:
            if current != min(familyCols):
                return
            between = range(target, current)
        else:
            return
        rowCouples = self.couplesByLevel.get(row, [])
        for col in between:
            item = self.grid.get((row, col))
            if item is not None and item[0] in ("person", "block"):
                return
            for couple in rowCouples:
                if couple.interval[0] <= col <= couple.interval[1]:
                    return
        del self.grid[(row, current)]
        self.grid[(row, target)] = ("person", person)
        self.personPos[id(person)] = (row, target)
        moved.add(id(person))
        # 解釈: 区間を延ばすのは、区間が元の列に隣接している夫婦に限る。
        for couple in person.couples:
            if target > current and couple.interval[1] == current - 1:
                couple.interval[1] = current
            elif target < current and couple.interval[0] == current + 1:
                couple.interval[0] = current

    # ---- 出力 ----
    def nodeDefinition(self, item):
        if item[0] == "person":
            person = item[1]
            text = person.display if person.display != "" else FULL_WIDTH_SPACE
            return formatNode(person.personId, GENO_SHAPE[person.sex], text)
        couple, number = item[1], item[2]
        text = couple.relationText if couple.relationText != "" else FULL_WIDTH_SPACE
        return formatNode(couple.blockId(number), "stadium", text)

    def neighborPerson(self, row, start, step):
        col = start
        while 1 <= col <= self.width:
            item = self.grid.get((row, col))
            if item is not None:
                return item[1] if item[0] == "person" else None
            col += step
        return None

    def generate(self):
        self.analyze()
        self.assignIds()
        self.layout()
        layout = self.ctx.options.layout
        spacyX = layout in ("spacyX", "spacyXY")
        if layout == "tight":
            blankRows = 0
        elif layout in ("spacyY", "spacyXY"):
            blankRows = 2
        else:
            blankRows = 1
        outWidth = 2 * self.width - 1 if spacyX else self.width
        out = []
        if layout == "spacyPadding":
            out += BLOCK_FRONTMATTER
        out += ["block", "columns %d" % outWidth]
        for row in range(1, self.depth + 1):
            if row > 1:
                out += ["space:%d" % outWidth] * blankRows
            cells = [None] * outWidth
            for col in range(1, self.width + 1):
                item = self.grid.get((row, col))
                if item is None:
                    continue
                outCol = 2 * col - 1 if spacyX else col
                cells[outCol - 1] = self.nodeDefinition(item)
            out.append(formatGridRow(cells, singleSpace="space:1"))
        chunks = []
        for row in range(1, self.depth + 1):
            families = self.rowOrder.get(row, [])
            for family in families:
                if not family.couples:
                    continue
                chunk = []
                for couple in self.orderedCouples(family):
                    operator = "-.-" if couple.dotted else "---"
                    left = self.neighborPerson(row, couple.interval[0] - 1, -1)
                    right = self.neighborPerson(row, couple.interval[1] + 1, 1)
                    chain = []
                    if left is not None:
                        chain.append(left.personId)
                    for number, col in sorted(couple.blockCols, key=lambda x: x[1]):
                        chain.append(couple.blockId(number))
                    if right is not None:
                        chain.append(right.personId)
                    if couple.nearSide == "right":
                        chain.reverse()
                    for a, b in zip(chain, chain[1:]):
                        chunk.append("%s %s %s" % (a, operator, b))
                chunks.append(chunk)
            parentChild = []
            for family in families:
                for couple in self.orderedCouples(family):
                    for number, group in enumerate(couple.childGroups, 1):
                        blockId = couple.blockId(number)
                        for frame in group:
                            operator = "-.-" if frame.dotted else "---"
                            parentChild.append("%s %s %s" % (blockId, operator, frame.person.personId))
                        if group[0].multiple is not None and group[0].multiple[0] == "I":
                            for first, second in zip(group, group[1:]):
                                firstPos = self.personPos[id(first.person)]
                                secondPos = self.personPos[id(second.person)]
                                if firstPos[0] == secondPos[0] and abs(firstPos[1] - secondPos[1]) == 1:
                                    parentChild.append("%s --- %s" % (first.person.personId, second.person.personId))
            if parentChild:
                chunks.append(parentChild)
        for chunk in chunks:
            if chunk:
                out.append("")
                out += chunk
        styles = []
        for (row, col) in sorted(self.grid):
            item = self.grid[(row, col)]
            if item[0] != "person":
                continue
            attributes = self.styleAttributes(item[1])
            if attributes:
                styles.append("style %s %s" % (item[1].personId, ",".join(attributes)))
        if styles:
            out.append("")
            out += styles
        return out

    @staticmethod
    def styleAttributes(person):
        attributes = []
        if person.black:
            attributes.append("fill:#000")
        elif person.cohabitant:
            attributes.append("fill:#ffd")
        elif person.borderless:
            attributes.append("fill:none")
        if person.black and person.display != "":
            attributes.append("color:#fff")
        if person.borderless:
            attributes.append("stroke:none")
        if person.client:
            attributes.append("stroke-width:8px")
        elif person.cohabitant:
            attributes.append("stroke-width:3px")
        return attributes


def generateGenogram(ctx):
    return GenogramBuilder(ctx).generate()


# ---------------------------------------------------------------------------
# ブロックの処理
# ---------------------------------------------------------------------------

def makeOptionParser():
    parser = BlockOptionParser(prog="heading2diagram", add_help=False)
    parser.add_argument("-t", "--type", nargs="+", action="extend", choices=DIAGRAM_TYPES)
    parser.add_argument("--direction", choices=DIRECTIONS)
    parser.add_argument("--layout", choices=LAYOUTS)
    parser.add_argument("--line", choices=LINE_STYLES)
    parser.add_argument("--arrowDirection", choices=ARROW_DIRECTIONS)
    parser.add_argument("--curve", choices=CURVES)
    parser.add_argument("--degree", type=parseDegree)
    return parser


def parseDegree(value):
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("--degree must be a number: %r" % value)
    if math.isnan(number) or math.isinf(number):
        raise argparse.ArgumentTypeError("--degree must be a finite number: %r" % value)
    return number


def parseBlockOptions(optionText):
    try:
        tokens = shlex.split(optionText, posix=True)
    except ValueError as exc:
        raise BlockOptionError("cannot split block options: %s" % exc)
    namespace = makeOptionParser().parse_args(tokens)
    return Options(namespace)


GENERATORS = {
    "hier-block": generateHierBlock,
    "hier-flow": generateHierFlow,
    "fishBone": generateFishBone,
    "pie": generatePie,
    "venn": generateVenn,
    "struct-flow": generateStructFlow,
    "quadrant": generateQuadrant,
    "star": generateStar,
    "genogram": generateGenogram,
}


def processBlock(block, messenger):
    """1つの heading2diagramブロックを処理し、出力単位のリストを返す。"""
    fenceLineNo = block["fenceLineNo"]
    try:
        options = parseBlockOptions(block["optionText"])
    except BlockOptionError as exc:
        raise InputError("line %d: block option error: %s" % (fenceLineNo, str(exc).strip()))
    explicit = options.types is not None
    if explicit:
        typeIds = []
        for typeId in options.types:
            if typeId not in typeIds:
                typeIds.append(typeId)
    else:
        typeIds = list(DEFAULT_TYPES)
    nonGenogram = any(typeId != "genogram" for typeId in typeIds)
    nonTable = any(typeId not in TABLE_TYPES for typeId in typeIds)
    headings = scanBodyLines(block["bodyLines"], fenceLineNo + 1, messenger, nonGenogram, nonTable)
    # 解釈: 有効な見出し行とは、4.1 の解析後のテキストが空でない見出し行、
    # または genogram が生成対象のときは内容が空でない見出し行とする。
    hasValid = any(h.content != "" and h.text != "" for h in headings)
    if "genogram" in typeIds and any(h.content != "" for h in headings):
        hasValid = True
    if not hasValid:
        raise InputError("line %d: heading2diagram block has no valid heading line" % fenceLineNo)
    trees = Trees(headings, messenger)
    ctx = Context(trees, options, messenger, fenceLineNo, explicit)
    results = []
    for typeId in typeIds:
        try:
            if typeId in ("hier-mind", "hier-mindlabel"):
                roots = trees.normal()
                if typeId == "hier-mind":
                    # 解釈: ルートを含めどこかにラベルがあれば hier-mindlabel に切り替える。
                    if hasAnyLabel(roots):
                        if explicit:
                            ctx.warn("hier-mind: input has labels (|x|); generated as hier-mindlabel instead")
                        body = generateMindmap(ctx, "hier-mindlabel", True)
                    else:
                        body = generateMindmap(ctx, "hier-mind", False)
                else:
                    body = generateMindmap(ctx, "hier-mindlabel", True)
            elif typeId in TABLE_TYPES:
                body = generateTable(ctx, typeId)
            else:
                body = GENERATORS[typeId](ctx)
        except ConditionError as exc:
            if explicit:
                raise InputError("line %d: %s: input condition not satisfied: %s" % (fenceLineNo, typeId, exc))
            ctx.warn("%s skipped: input condition not satisfied: %s" % (typeId, exc))
            continue
        language = "plantuml" if typeId in PLANTUML_TYPES else "mermaid"
        results.append((language, body))
    if not results:
        raise InputError("line %d: no diagram could be generated for this heading2diagram block" % fenceLineNo)
    return results


# ---------------------------------------------------------------------------
# Markdown の走査（4.0）
# ---------------------------------------------------------------------------

OPEN_FENCE_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")


def scanDocument(lines, messenger):
    """コードフェンスを認識し、セグメントの列を返す。

    各要素は ("text", 行のリスト) または ("block", ブロック情報)。
    """
    segments = []
    index = 0
    count = len(lines)
    while index < count:
        line = lines[index]
        match = OPEN_FENCE_RE.match(line)
        if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            fence = match.group(1)
            info = match.group(2)
            closeIndex = None
            closeRe = re.compile("^" + re.escape(fence[0]) + "{%d,}[ \t]*$" % len(fence))
            for scan in range(index + 1, count):
                if closeRe.match(lines[scan]):
                    closeIndex = scan
                    break
            if closeIndex is None:
                messenger.warn("code fence opened here has no closing fence; the rest of the file is its body", index + 1)
                endIndex = count
            else:
                endIndex = closeIndex + 1
            stripped = info.strip()
            if stripped == "heading2diagram" or re.match(r"heading2diagram[ \t]", stripped):
                optionText = stripped[len("heading2diagram"):]
                bodyEnd = closeIndex if closeIndex is not None else count
                segments.append(("block", {
                    "fenceLineNo": index + 1,
                    "optionText": optionText,
                    "bodyLines": lines[index + 1:bodyEnd],
                }))
            else:
                segments.append(("text", lines[index:endIndex]))
            index = endIndex
            continue
        segments.append(("text", [line]))
        index += 1
    return segments


def convertDocument(text, messenger):
    """入力文書を変換した出力行のリストを返す。エラー時は InputError。"""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    segments = scanDocument(lines, messenger)
    blocks = [segment for segment in segments if segment[0] == "block"]
    if not blocks:
        messenger.warn("input file has no heading2diagram block; the input is output as is")
        return lines
    output = []
    for kind, value in segments:
        if kind == "text":
            output.extend(value)
            continue
        results = processBlock(value, messenger)
        for index, (language, body) in enumerate(results):
            if index > 0:
                output.append("")
            output.append("```" + language)
            output.extend(body)
            output.append("```")
    return output


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="heading2diagram.py",
        description="Generate diagram definitions from heading2diagram blocks in a Markdown file.")
    parser.add_argument("input", metavar="INPUT.md", help="input Markdown file")
    parser.add_argument("-o", "--output", help="output file path (default: standard output)")
    args = parser.parse_args(argv)
    messenger = Messenger()
    try:
        with open(args.input, "r", encoding="utf-8") as stream:
            text = stream.read()
    except (OSError, UnicodeDecodeError) as exc:
        messenger.error("cannot read input file '%s': %s" % (args.input, exc))
        return 1
    try:
        outputLines = convertDocument(text, messenger)
    except InputError as exc:
        messenger.error(str(exc))
        return 1
    outputText = "\n".join(outputLines) + "\n" if outputLines else ""
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(outputText)
        except OSError as exc:
            messenger.error("cannot write output file '%s': %s" % (args.output, exc))
            return 1
    else:
        sys.stdout.buffer.write(outputText.encode("utf-8"))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
