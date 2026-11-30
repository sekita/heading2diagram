#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""heading2diagram: 見出し形式Markdownからダイアグラム定義を生成するCLI。

使い方:
    python heading2diagram.py INPUT.md [-o OUTPUT.md]

入力Markdown中の ```heading2diagram ブロックを、開始フェンス行のブロックオプションに従って
PlantUML（mindmap / salt）または Mermaid（flowchart / block / ishikawa / pie / venn / quadrant）
の図定義コードフェンスに置き換えたMarkdownを出力する。標準ライブラリのみを使用する。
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

TABLE_TYPES = ['table', 'tablec', 'table1', 'table1c', 'table2', 'table2c', 'table3', 'table3c']

TYPE_IDS = (['hier-mind', 'hier-mindlabel', 'hier-block', 'hier-flow', 'fishBone', 'pie', 'venn']
            + TABLE_TYPES + ['struct-flow', 'quadrant', 'star', 'genogram'])

DEFAULT_TYPES = ['hier-mind', 'hier-block', 'hier-flow', 'fishBone', 'pie', 'venn', 'table',
                 'struct-flow', 'quadrant', 'star']

PLANTUML_TYPES = set(['hier-mind', 'hier-mindlabel'] + TABLE_TYPES)

DIRECTIONS = ['TB', 'TD', 'BT', 'LR', 'RL']
LAYOUTS = ['tight', 'normal', 'spacyX', 'spacyY', 'spacyXY', 'spacyPadding']
LINE_STYLES = ['solid', 'dotted', 'thick',
               'solidArrow', 'dottedArrow', 'thickArrow',
               'solidReverseArrow', 'dottedReverseArrow', 'thickReverseArrow',
               'solidBidirectionalArrow', 'dottedBidirectionalArrow', 'thickBidirectionalArrow']
ARROW_DIRECTIONS = ['default', 'reverse']
CURVES = ['default', 'linear', 'bumpX', 'bumpY', 'cardinal', 'catmullRom',
          'monotoneX', 'monotoneY', 'natural', 'step']

LINE_NAME_MAP = {
    '実線': 'solid', '点線': 'dotted', '太線': 'thick',
    '実線矢印': 'solidArrow', '点線矢印': 'dottedArrow', '太線矢印': 'thickArrow',
    '実線逆矢印': 'solidReverseArrow', '点線逆矢印': 'dottedReverseArrow',
    '太線逆矢印': 'thickReverseArrow',
    '実線双方向矢印': 'solidBidirectionalArrow', '点線双方向矢印': 'dottedBidirectionalArrow',
    '太線双方向矢印': 'thickBidirectionalArrow',
}
for _style in LINE_STYLES:
    LINE_NAME_MAP[_style] = _style

SHAPE_NAME_MAP = {
    '四角': 'rect', '角丸': 'rounded', 'スタ': 'stadium', 'サブ': 'fr-rect', '円柱': 'cyl',
    '円形': 'circle', '非対': 'odd', 'ひし': 'diam', '六角': 'hex', '四右': 'lean-r',
    '四左': 'lean-l', '台形': 'trap-b', '逆台': 'trap-t', '重円': 'dbl-circ', '無枠': 'borderless',
}
for _shape in list(SHAPE_NAME_MAP.values()):
    SHAPE_NAME_MAP[_shape] = _shape

# 形状ごとのMermaid書式（テキストの前後に置く文字列）
SHAPE_BRACKETS = {
    'rect': ('["', '"]'),
    'rounded': ('("', '")'),
    'stadium': ('(["', '"])'),
    'fr-rect': ('[["', '"]]'),
    'cyl': ('[("', '")]'),
    'circle': ('(("', '"))'),
    'odd': ('>"', '"]'),
    'diam': ('{"', '"}'),
    'hex': ('{{"', '"}}'),
    'lean-r': ('[/"', '"/]'),
    'lean-l': ('[\\"', '"\\]'),
    'trap-b': ('[/"', '"\\]'),
    'trap-t': ('[\\"', '"/]'),
    'dbl-circ': ('((("', '")))'),
    'borderless': ('["', '"]'),
}

FLOW_OPS = {
    'solid': '---', 'dotted': '-.-', 'thick': '===',
    'solidArrow': '-->', 'dottedArrow': '-.->', 'thickArrow': '==>',
}

BLOCK_OPS = {
    'solid': '---', 'dotted': '-.-', 'thick': '===',
    'solidArrow': '--->', 'dottedArrow': '-.->', 'thickArrow': '===>',
    'solidReverseArrow': '<---', 'dottedReverseArrow': '<-.-', 'thickReverseArrow': '<===',
    'solidBidirectionalArrow': '<--->', 'dottedBidirectionalArrow': '<-.->',
    'thickBidirectionalArrow': '<===>',
}

ARROW_FLIP = {
    'solidArrow': 'solidReverseArrow', 'dottedArrow': 'dottedReverseArrow',
    'thickArrow': 'thickReverseArrow',
    'solidReverseArrow': 'solidArrow', 'dottedReverseArrow': 'dottedArrow',
    'thickReverseArrow': 'thickArrow',
}

GRID_SCALE_X = 1.2
GRID_SCALE_Y = 1.7
GRID_MAX_SCALE = 1000

FULL_SPACE = '　'

BLOCK_FRONTMATTER = ['---', 'config:', '  block:', '    padding: 30', '---']


# ---------------------------------------------------------------------------
# 例外・報告
# ---------------------------------------------------------------------------

class BlockOptionError(Exception):
    """ブロックオプションの解析エラー。"""


class ConditionError(Exception):
    """図種の入力条件違反。"""


class BlockError(Exception):
    """ブロック単位のエラー（エラー終了とする）。"""


class BlockArgumentParser(argparse.ArgumentParser):
    """error() で終了せず例外を送出する ArgumentParser。"""

    def error(self, message):
        raise BlockOptionError(message)


class BlockContext:
    """1つのheading2diagramブロックの処理状態（警告の重複除去を含む）。"""

    def __init__(self, startLine, explicit):
        self.startLine = startLine
        self.explicit = explicit
        self.seenWarnings = set()

    def warn(self, message):
        text = 'warning: ' + message
        if text in self.seenWarnings:
            return
        self.seenWarnings.add(text)
        print(text, file=sys.stderr)

    def blockPrefix(self):
        return f'{self.startLine}行目のheading2diagramブロック'


def printError(message):
    print('error: ' + message, file=sys.stderr)


def printWarning(message):
    print('warning: ' + message, file=sys.stderr)


# ---------------------------------------------------------------------------
# 共通ユーティリティ
# ---------------------------------------------------------------------------

def quoteText(text):
    return text.replace('"', '#quot;')


def spaceToken(count):
    return 'space' if count == 1 else f'space:{count}'


def renderRow(cells):
    """セルのリスト（ノード定義文字列または None）を block の1行に変換する。"""
    parts = []
    run = 0
    for cell in cells:
        if cell is None:
            run += 1
        else:
            if run:
                parts.append(spaceToken(run))
                run = 0
            parts.append(cell)
    if run:
        parts.append(spaceToken(run))
    return ' '.join(parts)


def renderGrid(cellMap, rowCount, colCount):
    """(row, col)（1始まり）→ノード定義 の辞書からグリッド行を生成する。"""
    lines = []
    for row in range(1, rowCount + 1):
        cells = [cellMap.get((row, col)) for col in range(1, colCount + 1)]
        lines.append(renderRow(cells))
    return lines


def shapeDef(nodeId, text, shape):
    prefix, suffix = SHAPE_BRACKETS[shape or 'rect']
    return f'{nodeId}{prefix}{quoteText(text)}{suffix}'


def baseLineStyle(style):
    for base in ('solid', 'dotted', 'thick'):
        if style.startswith(base):
            return base
    return style


def isArrowStyle(style):
    return 'Arrow' in style


def isReverseOrBidirectional(style):
    return 'Reverse' in style or 'Bidirectional' in style


def flowEdge(left, right, style, label):
    op = FLOW_OPS[style]
    if label is not None:
        return f'{left} {op} |"{quoteText(label)}"|{right}'
    return f'{left} {op} {right}'


def blockEdge(left, right, style, label, reverseArrow=False):
    if reverseArrow:
        style = ARROW_FLIP.get(style, style)
    op = BLOCK_OPS[style]
    if label is not None:
        return f'{left} -- "{quoteText(label)}" {op} {right}'
    return f'{left} {op} {right}'


def displayWidth(text):
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
    return width


def roundHalfAway(value):
    if value == 0:
        return 0
    result = math.floor(abs(value) + 0.5)
    return int(result) if value > 0 else -int(result)


# ---------------------------------------------------------------------------
# 木構造
# ---------------------------------------------------------------------------

class Entry:
    """見出し行の解析結果。"""

    def __init__(self, lineNo, level):
        self.lineNo = lineNo
        self.level = level
        self.label = None
        self.lineStyle = None
        self.shape = None
        self.text = ''
        self.color = None


class Node:
    """木の節。"""

    def __init__(self, entry, level):
        self.lineNo = entry.lineNo
        self.label = entry.label
        self.lineStyle = entry.lineStyle
        self.shape = entry.shape
        self.text = entry.text
        self.color = entry.color
        self.level = level
        self.children = []
        self.nodeId = ''


def iterDfs(roots):
    stack = list(reversed(roots))
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.children))


def iterBfsEdges(roots):
    queue = list(roots)
    index = 0
    while index < len(queue):
        parent = queue[index]
        index += 1
        for child in parent.children:
            yield parent, child
            queue.append(child)


def buildTree(entries, includeEmpty, ctx):
    roots = []
    stack = []
    prevLevel = 0
    for entry in entries:
        if not includeEmpty and entry.text == '':
            continue
        level = entry.level
        if level > prevLevel + 1:
            newLevel = prevLevel + 1
            if prevLevel == 0:
                ctx.warn(f'{entry.lineNo}行目: ブロック先頭の見出し行のレベルが{level}である'
                         f'（レベル飛び）。ルート（レベル1）として扱う')
            else:
                ctx.warn(f'{entry.lineNo}行目: レベル飛び（レベル{prevLevel}の次にレベル{level}）。'
                         f'直前の見出し行の子（レベル{newLevel}）として扱う')
            level = newLevel
        node = Node(entry, level)
        if level == 1:
            roots.append(node)
        else:
            stack[level - 2].children.append(node)
        del stack[level - 1:]
        stack.append(node)
        prevLevel = level
    assignNodeIds(roots)
    return roots


def assignNodeIds(roots):
    def assign(node, nodeId):
        node.nodeId = nodeId
        for index, child in enumerate(node.children, 1):
            assign(child, f'{nodeId}_{index}')
    for index, root in enumerate(roots, 1):
        assign(root, f'N{index}')


def maxLevel(roots):
    return max((node.level for node in iterDfs(roots)), default=0)


# ---------------------------------------------------------------------------
# 見出し行の解析（4.1）
# ---------------------------------------------------------------------------

COLOR_PATTERN = re.compile(r':#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})$')
COLOR_TYPO_PATTERN = re.compile(r':#\S*$')
NAME_PATTERN = re.compile(r'([^ \t;]*);')


def scanHeadingLines(bodyLines, ctx):
    """本文の各行を見出し行（lineNo, level, content）に分類する。"""
    raws = []
    for lineNo, text in bodyLines:
        if text.strip() == '':
            continue
        match = re.match(r'#+', text)
        if match:
            level = len(match.group(0))
            rest = text[match.end():]
            if rest == '':
                raws.append((lineNo, level, ''))
                continue
            if rest[0] in ' \t':
                raws.append((lineNo, level, rest.strip(' \t')))
                continue
            ctx.warn(f'{lineNo}行目: 「#」の直後に空白が無い（見出し行の書き間違いの可能性）。'
                     f'この行を無視する')
            continue
        ctx.warn(f'{lineNo}行目: 見出し行でも空行でもない行を無視する')
    return raws


def parseContent(content, genogramMode, lineNo, warnings):
    """見出し行の内容を解析し、(label, lineStyle, shape, text, color) を返す。"""
    label = None
    lineStyle = None
    shape = None
    color = None
    rest = content
    colorMatch = COLOR_PATTERN.search(rest)
    if colorMatch:
        color = '#' + colorMatch.group(1)
        rest = rest[:colorMatch.start()]
    elif COLOR_TYPO_PATTERN.search(rest):
        warnings.append(f'{lineNo}行目: 「:#」の後が16進3桁または6桁でない（色の書き間違いの可能性）。'
                        f'テキストの一部として扱う')

    labelTaken = False
    lineTaken = False
    shapeTaken = False
    gotAny = False
    while True:
        if rest.startswith('|'):
            if genogramMode and gotAny:
                break
            if labelTaken:
                warnings.append(f'{lineNo}行目: ラベルが2回以上指定されている。'
                                f'2個目以降をテキストの一部として扱う')
                break
            closeIndex = rest.find('|', 1)
            if closeIndex < 0:
                warnings.append(f'{lineNo}行目: ラベルの閉じ「|」が無い。「|」以降をテキストの一部として扱う')
                break
            labelText = rest[1:closeIndex].strip()
            if labelText == '':
                warnings.append(f'{lineNo}行目: ラベルが空である。ラベル無しとして扱う')
            else:
                label = labelText
            labelTaken = True
            gotAny = True
            rest = rest[closeIndex + 1:].lstrip(' \t')
            continue
        nameMatch = NAME_PATTERN.match(rest)
        if nameMatch:
            name = nameMatch.group(1)
            if name in LINE_NAME_MAP:
                if lineTaken:
                    warnings.append(f'{lineNo}行目: 線種名が2回以上指定されている（{name}）。'
                                    f'2回目以降をテキストの一部として扱う')
                    break
                lineStyle = LINE_NAME_MAP[name]
                lineTaken = True
            elif name in SHAPE_NAME_MAP:
                if shapeTaken:
                    warnings.append(f'{lineNo}行目: 形状名が2回以上指定されている（{name}）。'
                                    f'2回目以降をテキストの一部として扱う')
                    break
                shape = SHAPE_NAME_MAP[name]
                shapeTaken = True
            else:
                warnings.append(f'{lineNo}行目: 未知の線種名・形状名「{name};」（書き間違いの可能性）。'
                                f'テキストの一部として扱う')
                break
            gotAny = True
            rest = rest[nameMatch.end():].lstrip(' \t')
            continue
        break
    return label, lineStyle, shape, rest.strip(), color


def parseEntries(raws, genogramMode):
    entries = []
    warnings = []
    for lineNo, level, content in raws:
        entry = Entry(lineNo, level)
        if content != '':
            (entry.label, entry.lineStyle, entry.shape,
             entry.text, entry.color) = parseContent(content, genogramMode, lineNo, warnings)
        entries.append(entry)
    return entries, warnings


# ---------------------------------------------------------------------------
# ブロックオプション（3章）
# ---------------------------------------------------------------------------

def finiteFloat(value):
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f'数値でない値: {value!r}')
    if not math.isfinite(number):
        raise argparse.ArgumentTypeError(f'有限の数値でない値: {value!r}')
    return number


def createBlockParser():
    parser = BlockArgumentParser(prog='heading2diagram', add_help=False)
    parser.add_argument('-t', '--type', dest='types', nargs='+', action='extend', choices=TYPE_IDS)
    parser.add_argument('--direction', choices=DIRECTIONS, default='TB')
    parser.add_argument('--layout', choices=LAYOUTS, default='normal')
    parser.add_argument('--line', choices=LINE_STYLES, default='solid')
    parser.add_argument('--arrowDirection', choices=ARROW_DIRECTIONS, default='default')
    parser.add_argument('--curve', choices=CURVES, default='default')
    parser.add_argument('--degree', type=finiteFloat, default=0.0)
    return parser


def parseBlockOptions(optionText):
    try:
        tokens = shlex.split(optionText, posix=True)
    except ValueError as exc:
        raise BlockOptionError(f'引用符の対応の誤り（{exc}）')
    opts = createBlockParser().parse_args(tokens)
    if opts.types:
        uniqueTypes = []
        for typeId in opts.types:
            if typeId not in uniqueTypes:
                uniqueTypes.append(typeId)
        opts.types = uniqueTypes
    return opts


# ---------------------------------------------------------------------------
# Mermaid の共通 style（6章冒頭）
# ---------------------------------------------------------------------------

def commonStyleLines(roots):
    lines = []
    for node in iterDfs(roots):
        borderless = node.shape == 'borderless'
        if node.color and borderless:
            lines.append(f'style {node.nodeId} fill:{node.color},stroke:none')
        elif node.color:
            lines.append(f'style {node.nodeId} fill:{node.color}')
        elif borderless:
            lines.append(f'style {node.nodeId} fill:none,stroke:none')
    return lines


def appendSection(lines, section):
    if section:
        lines.append('')
        lines.extend(section)


def requireSingleRoot(roots, typeId):
    if len(roots) != 1:
        raise ConditionError(f'ルートがちょうど1個であること（ルートが{len(roots)}個ある）')


# ---------------------------------------------------------------------------
# hier-mind / hier-mindlabel（6.1, 6.2）
# ---------------------------------------------------------------------------

def generateMindmap(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    allNodes = list(iterDfs(roots))
    hasLabel = any(node.label for node in allNodes)
    if typeId == 'hier-mind' and hasLabel:
        if ctx.explicit:
            ctx.warn(f'{ctx.blockPrefix()}: hier-mind の入力にラベルが含まれるため、'
                     f'hier-mindlabel として生成する')
        typeId = 'hier-mindlabel'

    direction = opts.direction
    if direction == 'BT':
        ctx.warn(f'{ctx.blockPrefix()}: {typeId}: PlantUML mindmapでは方向 BT はサポートされていない。'
                 f'TB として扱う')
        direction = 'TB'
    directionLine = {
        'TB': 'top to bottom direction', 'TD': 'top to bottom direction',
        'LR': 'left to right direction', 'RL': 'right to left direction',
    }[direction]

    lineStyle = opts.line
    if isArrowStyle(lineStyle):
        ctx.warn(f'{ctx.blockPrefix()}: {typeId}: PlantUML mindmapでは矢印を表現できない。'
                 f'--line {lineStyle} を {baseLineStyle(lineStyle)} として扱う')
        lineStyle = baseLineStyle(lineStyle)

    if any(node.shape not in (None, 'rounded', 'borderless') for node in allNodes):
        ctx.warn(f'{ctx.blockPrefix()}: {typeId}: PlantUML mindmapでは枠の形状を表現できない。'
                 f'形状の指定（無枠・角丸を除く）を無視する')
    if any(node.lineStyle for node in allNodes):
        ctx.warn(f'{ctx.blockPrefix()}: {typeId}: PlantUML mindmapでは節ごとの線種を変更できない。'
                 f'線種名の指定を無視する')
    if roots[0].label:
        ctx.warn(f'{roots[0].lineNo}行目: {typeId}: ルートのラベルを無視する')

    if opts.layout == 'tight':
        padding, margin = 3, 2
    elif opts.layout == 'normal':
        padding, margin = 3, 5
    else:
        padding, margin = 5, 10

    lines = ['@startmindmap', '<style>', 'mindmapDiagram {', '  node {', '    RoundCorner 0',
             f'    Padding {padding}', f'    Margin {margin}', '  }']
    for node in allNodes:
        rounded = node.shape == 'rounded'
        if rounded or node.color:
            lines.append(f'  .{node.nodeId}Node {{')
            if rounded:
                lines.append('    RoundCorner 8')
            if node.color:
                lines.append(f'    BackgroundColor {node.color}')
            lines.append('  }')
    if lineStyle == 'dotted':
        lines.extend(['  arrow {', '    LineStyle 2-2', '  }'])
    elif lineStyle == 'thick':
        lines.extend(['  arrow {', '    LineThickness 4', '  }'])
    lines.extend(['}', '</style>', directionLine])

    if direction in ('LR', 'RL'):
        altLabel = '…' if lineStyle == 'dotted' else '-'
    else:
        altLabel = ':' if lineStyle == 'dotted' else '|'

    def nodeLine(node, depth):
        stars = '*' * depth + ('_' if node.shape == 'borderless' else '')
        suffix = f' <<{node.nodeId}Node>>' if (node.shape == 'rounded' or node.color) else ''
        return f'{stars} {node.text}{suffix}'

    def emit(node, depth):
        lines.append(nodeLine(node, depth))
        labeledGroup = any(child.label for child in node.children)
        for child in node.children:
            if labeledGroup:
                lines.append('*' * (depth + 1) + '_ ' + (child.label or altLabel))
                emit(child, depth + 2)
            else:
                emit(child, depth + 1)

    emit(roots[0], 1)
    lines.append('@endmindmap')
    return lines


# ---------------------------------------------------------------------------
# hier-flow（6.3）
# ---------------------------------------------------------------------------

def warnReverseOrBidirectional(roots, opts, ctx, typeId):
    used = isReverseOrBidirectional(opts.line) or any(
        node.lineStyle and isReverseOrBidirectional(node.lineStyle) for node in iterDfs(roots))
    if used:
        ctx.warn(f'{ctx.blockPrefix()}: {typeId}: この図種では逆矢印・双方向矢印を表現できない。'
                 f'矢印を外した線種として扱う')


def effectiveLine(node, opts, stripReverse):
    style = node.lineStyle or opts.line
    if stripReverse and isReverseOrBidirectional(style):
        style = baseLineStyle(style)
    return style


def generateHierFlow(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    warnReverseOrBidirectional(roots, opts, ctx, typeId)

    direction = opts.direction
    vertical = direction in ('TB', 'TD', 'BT')
    padding, nodeSpacing, rankSpacing = 8, 30, 30
    if opts.layout == 'tight':
        nodeSpacing, rankSpacing = 15, 15
    elif opts.layout == 'spacyXY':
        nodeSpacing, rankSpacing = 50, 50
    elif opts.layout == 'spacyX':
        if vertical:
            nodeSpacing = 50
        else:
            rankSpacing = 50
    elif opts.layout == 'spacyY':
        if vertical:
            rankSpacing = 50
        else:
            nodeSpacing = 50
    elif opts.layout == 'spacyPadding':
        padding = 16

    reverse = opts.arrowDirection == 'reverse'
    outDirection = direction
    if reverse:
        outDirection = {'TB': 'BT', 'TD': 'BT', 'BT': 'TB', 'LR': 'RL', 'RL': 'LR'}[direction]

    lines = ['---', 'config:', '  flowchart:', f'    padding: {padding}',
             f'    nodeSpacing: {nodeSpacing}', f'    rankSpacing: {rankSpacing}',
             '    diagramPadding: 5', '---']
    if opts.curve != 'default':
        lines.append(f'%%{{init:{{"flowchart":{{"curve":"{opts.curve}"}}}}}}%%')
    lines.append(f'flowchart {outDirection}')

    defined = set()

    def ref(node):
        if node.nodeId in defined:
            return node.nodeId
        defined.add(node.nodeId)
        return shapeDef(node.nodeId, node.text, node.shape)

    root = roots[0]
    edges = list(iterBfsEdges(roots))
    if not edges:
        lines.append(ref(root))
    for parent, child in edges:
        style = effectiveLine(child, opts, True)
        if reverse:
            left = ref(child)
            right = ref(parent)
        else:
            left = ref(parent)
            right = ref(child)
        lines.append(flowEdge(left, right, style, child.label))
    appendSection(lines, commonStyleLines(roots))
    return lines


# ---------------------------------------------------------------------------
# tight 時のレベル座標（10.1）
# ---------------------------------------------------------------------------

def tightLevelCoords(roots, depth):
    labeledLevels = set(node.level for node in iterDfs(roots) if node.label and node.level >= 2)
    coords = {1: 1}
    for level in range(1, depth):
        gap = 1 if (level + 1) in labeledLevels else 0
        coords[level + 1] = coords[level] + 1 + gap
    return coords, coords[depth]


# ---------------------------------------------------------------------------
# hier-block（6.4, 10.2〜10.4）
# ---------------------------------------------------------------------------

def generateHierBlock(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    root = roots[0]
    depth = maxLevel(roots)

    positions = {}
    leafCounter = [0]

    def assignPosition(node):
        if not node.children:
            leafCounter[0] += 1
            positions[node.nodeId] = leafCounter[0]
            return
        for child in node.children:
            assignPosition(child)
        childPositions = [positions[child.nodeId] for child in node.children]
        positions[node.nodeId] = (min(childPositions) + max(childPositions)) // 2

    assignPosition(root)
    leafCount = leafCounter[0]

    layout = opts.layout
    spacyX = layout in ('spacyX', 'spacyXY')
    spacyY = layout in ('spacyY', 'spacyXY')
    tight = layout == 'tight'
    tightCoords, tightTotal = tightLevelCoords(roots, depth)
    direction = 'TB' if opts.direction == 'TD' else opts.direction

    if direction in ('TB', 'BT'):
        width = (2 * leafCount - 1) if spacyX else leafCount
        if tight:
            rowCount = tightTotal
        elif spacyY:
            rowCount = 3 * depth - 2
        else:
            rowCount = 2 * depth - 1

        def cellOf(node):
            pos = positions[node.nodeId]
            col = 2 * pos - 1 if spacyX else pos
            level = node.level
            if tight:
                row = tightCoords[level]
            elif spacyY:
                row = 3 * level - 2
            else:
                row = 2 * level - 1
            if direction == 'BT':
                row = rowCount + 1 - row
            return row, col
    else:
        if tight:
            width = tightTotal
        elif spacyX:
            width = 3 * depth - 2
        else:
            width = 2 * depth - 1
        rowCount = (2 * leafCount - 1) if spacyY else leafCount

        def cellOf(node):
            pos = positions[node.nodeId]
            row = 2 * pos - 1 if spacyY else pos
            level = node.level
            if tight:
                col = tightCoords[level]
            elif spacyX:
                col = 3 * level - 2
            else:
                col = 2 * level - 1
            if direction == 'RL':
                col = width + 1 - col
            return row, col

    cellMap = {}
    for node in iterDfs(roots):
        cellMap[cellOf(node)] = shapeDef(node.nodeId, node.text, node.shape)

    lines = []
    if layout == 'spacyPadding':
        lines.extend(BLOCK_FRONTMATTER)
    lines.extend(['block', f'columns {width}'])
    lines.extend(renderGrid(cellMap, rowCount, width))
    reverse = opts.arrowDirection == 'reverse'
    edgeLines = [blockEdge(parent.nodeId, child.nodeId, effectiveLine(child, opts, False),
                           child.label, reverse)
                 for parent, child in iterBfsEdges(roots)]
    appendSection(lines, edgeLines)
    appendSection(lines, commonStyleLines(roots))
    return lines


# ---------------------------------------------------------------------------
# fishBone（7）
# ---------------------------------------------------------------------------

def generateFishBone(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    lines = ['ishikawa-beta']
    for node in iterDfs(roots):
        lines.append('  ' * node.level + node.text)
    return lines


# ---------------------------------------------------------------------------
# pie（8.1）
# ---------------------------------------------------------------------------

NUMBER_PATTERN = re.compile(r'[0-9]+(\.[0-9]+)?')


def splitNameNumber(text):
    """最後の ':' で分割し、右側が数値なら (名称, 数値) を、そうでなければ None を返す。"""
    if ':' not in text:
        return None
    name, number = text.rsplit(':', 1)
    name = name.strip()
    number = number.strip()
    if not NUMBER_PATTERN.fullmatch(number):
        return None
    return name, number


def generatePie(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    root = roots[0]
    if not root.children:
        raise ConditionError('レベル2の節が1個以上あること')
    slices = []
    for child in root.children:
        if child.children:
            raise ConditionError(f'レベル3以上が存在しないこと（{child.children[0].lineNo}行目）')
        parsed = splitNameNumber(child.text)
        if parsed is None or parsed[0] == '':
            raise ConditionError(f'全レベル2節が「名称:数値」形式であること（{child.lineNo}行目）')
        slices.append((parsed[0], parsed[1], child.color))
    if len(slices) >= 13:
        ctx.warn(f'{ctx.blockPrefix()}: pie: スライスが{len(slices)}個ある。'
                 f'色は12個目まで割り当て、13個目以降の色指定は無視する')
    themeItems = []
    for index, (name, number, color) in enumerate(slices, 1):
        if color and index <= 12:
            themeItems.append(f'"pie{index}":"{color}"')
    themeItems.append('"pieOpacity":1')
    lines = ['%%{init: {"theme":"base","themeVariables":{']
    for index, item in enumerate(themeItems):
        lines.append('  ' + item + (',' if index < len(themeItems) - 1 else ''))
    lines.append('}}}%%')
    lines.append('pie showData')
    lines.append(f'title {root.text}')
    for name, number, color in slices:
        lines.append(f'"{quoteText(name)}" : {number}')
    return lines


# ---------------------------------------------------------------------------
# venn（8.2）
# ---------------------------------------------------------------------------

VENN_LEVEL2_SETS = [(1, 2), (1, 3), (2, 3)]


def generateVenn(roots, opts, ctx, typeId):
    nodes = list(iterDfs(roots))
    counts = {1: 0, 2: 0, 3: 0}
    body = []
    styles = []
    for node in nodes:
        if node.level > 3:
            raise ConditionError(f'レベルは3以下であること（{node.lineNo}行目）')
        parsed = splitNameNumber(node.text)
        if parsed is None:
            name, number = node.text.strip(), None
        else:
            name, number = parsed
        if name == '':
            raise ConditionError(f'全節の名称が空でないこと（{node.lineNo}行目）')
        counts[node.level] += 1
        index = counts[node.level]
        if node.level == 1:
            if index > 3:
                raise ConditionError(f'レベル1は高々3個であること（{node.lineNo}行目）')
            region = f'N{index}'
            line = f'  set {region}["{quoteText(name)}"]'
        elif node.level == 2:
            if index > 3:
                raise ConditionError(f'レベル2は高々3個であること（{node.lineNo}行目）')
            sets = VENN_LEVEL2_SETS[index - 1]
            if counts[1] < max(sets):
                raise ConditionError(f'対応集合の出現: {index}番目のレベル2には集合 N{sets[0]}・N{sets[1]} '
                                     f'がその前に出現していること（{node.lineNo}行目）')
            region = f'N{sets[0]},N{sets[1]}'
            line = f'  union {region}["{quoteText(name)}"]'
        else:
            if index > 1:
                raise ConditionError(f'レベル3は高々1個であること（{node.lineNo}行目）')
            if counts[1] < 3:
                raise ConditionError(f'対応集合の出現: レベル3には集合 N1・N2・N3 が'
                                     f'その前に出現していること（{node.lineNo}行目）')
            region = 'N1,N2,N3'
            line = f'  union {region}["{quoteText(name)}"]'
        if number is not None:
            line += f':{number}'
        body.append(line)
        if node.color:
            styles.append(f'  style {region} fill:{node.color}')
    if counts[1] < 1:
        raise ConditionError('レベル1は1個以上であること')
    lines = ['venn-beta'] + body
    appendSection(lines, styles)
    return lines


# ---------------------------------------------------------------------------
# table系（8.3）
# ---------------------------------------------------------------------------

def generateTable(roots, opts, ctx, typeId):
    if not roots:
        raise ConditionError('ルートが1個以上あること')
    rows = []
    for root in roots:
        for child in root.children:
            if child.children:
                raise ConditionError(f'レベル3以上が存在しないこと（{child.children[0].lineNo}行目）')
        rows.append([root.text] + [child.text for child in root.children])
    rows = [[FULL_SPACE if cell.replace(' ', '').replace('\t', '') == '' else cell
             for cell in row] for row in rows]

    boldColumn = None
    if typeId[5:6].isdigit():
        boldColumn = int(typeId[5])
    centering = typeId.endswith('c')

    columnWidths = {}
    for row in rows:
        for col, cell in enumerate(row, 1):
            columnWidths[col] = max(columnWidths.get(col, 0), displayWidth(cell))

    lines = ['@startsalt', '{#']
    for rowIndex, row in enumerate(rows):
        cellStrings = []
        for col, cell in enumerate(row, 1):
            text = cell
            if boldColumn is not None and (rowIndex == 0 or col == boldColumn):
                text = f'<b>{text}</b>'
            if centering:
                pad = columnWidths[col] - displayWidth(cell)
                quarter = pad // 2
                left = quarter // 2
                right = quarter - left
                if col == len(row):
                    right = 0
                text = FULL_SPACE * left + text + FULL_SPACE * right
            cellStrings.append(text)
        lines.append('| ' + ' | '.join(cellStrings))
    lines.extend(['}', '@endsalt'])
    return lines


# ---------------------------------------------------------------------------
# struct-flow（10.5〜10.7）
# ---------------------------------------------------------------------------

def generateStructFlow(roots, opts, ctx, typeId):
    if not roots:
        raise ConditionError('ルートが1個以上あること')
    warnReverseOrBidirectional(roots, opts, ctx, typeId)
    depth = maxLevel(roots)
    layout = opts.layout
    spacyX = layout in ('spacyX', 'spacyXY')
    spacyY = layout in ('spacyY', 'spacyXY')
    tightCoords, tightTotal = tightLevelCoords(roots, depth)
    if layout == 'tight':
        width = tightTotal
    elif spacyX:
        width = 3 * depth - 2
    else:
        width = 2 * depth - 1

    def colOf(level):
        if layout == 'tight':
            return tightCoords[level]
        if spacyX:
            return 3 * level - 2
        return 2 * level - 1

    groups = []
    for root in roots:
        groupRows = []

        def walk(node, newRow):
            if newRow:
                groupRows.append({})
            groupRows[-1][colOf(node.level)] = shapeDef(node.nodeId, node.text, node.shape)
            for index, child in enumerate(node.children):
                walk(child, index != 0)

        walk(root, True)
        groups.append(groupRows)

    lines = []
    if layout == 'spacyPadding':
        lines.extend(BLOCK_FRONTMATTER)
    lines.extend(['block', f'columns {width}'])
    fullSpace = spaceToken(width)
    for groupIndex, groupRows in enumerate(groups):
        if groupIndex > 0:
            lines.append('')
            if spacyY:
                lines.append(fullSpace)
        for rowIndex, rowCells in enumerate(groupRows):
            if rowIndex > 0 and spacyY:
                lines.append(fullSpace)
            lines.append(renderRow([rowCells.get(col) for col in range(1, width + 1)]))

    edgeLines = []

    def walkEdges(node):
        for index, child in enumerate(node.children):
            if child.label is not None or index == 0:
                source = node
            else:
                source = node.children[index - 1]
            style = effectiveLine(child, opts, True)
            edgeLines.append(blockEdge(source.nodeId, child.nodeId, style, child.label))
            walkEdges(child)

    for rootIndex, root in enumerate(roots):
        if rootIndex > 0:
            if edgeLines:
                edgeLines.append('')
            style = effectiveLine(root, opts, True)
            edgeLines.append(blockEdge(roots[rootIndex - 1].nodeId, root.nodeId, style, None))
        walkEdges(root)
    appendSection(lines, edgeLines)
    appendSection(lines, commonStyleLines(roots))
    return lines


# ---------------------------------------------------------------------------
# quadrant（9）
# ---------------------------------------------------------------------------

def formatCoord(value):
    text = f'{value:.2f}'
    if text.endswith('0'):
        text = f'{value:.1f}'
    return text


def generateQuadrant(roots, opts, ctx, typeId):
    if len(roots) != 2:
        raise ConditionError(f'ルートがちょうど2個であること（ルートが{len(roots)}個ある）')
    for root in roots:
        if len(root.children) != 2:
            raise ConditionError(f'レベル2の節が各ルートにちょうど2個であること（{root.lineNo}行目）')
        for child in root.children:
            if not 1 <= len(child.children) <= 9:
                raise ConditionError(f'レベル3の節が各レベル2節に1個以上9個以下であること'
                                     f'（{child.lineNo}行目）')
            for grandChild in child.children:
                if grandChild.children:
                    raise ConditionError(f'レベル4以上が存在しないこと'
                                         f'（{grandChild.children[0].lineNo}行目）')
    first, second = roots
    quadrantOf = {
        3: first.children[0], 2: first.children[1],
        4: second.children[0], 1: second.children[1],
    }
    lines = []
    if any(quadrantOf[k].color for k in quadrantOf):
        lines.extend(['---', 'config:', '  themeVariables:'])
        for k in (1, 2, 3, 4):
            if quadrantOf[k].color:
                lines.append(f'    quadrant{k}Fill: "{quadrantOf[k].color}"')
        lines.append('---')
    lines.append('quadrantChart')
    lines.append(f'  x-axis "{quoteText(first.text)}" --> "{quoteText(second.text)}"')
    lines.append(f'  y-axis "{quoteText(first.children[0].text)}" --> '
                 f'"{quoteText(first.children[1].text)}"')
    for k in (1, 2, 3, 4):
        lines.append(f'  quadrant-{k} "{quoteText(quadrantOf[k].children[0].text)}"')
    for rootIndex, root in enumerate(roots):
        xValue = 0.25 if rootIndex == 0 else 0.75
        for childIndex, child in enumerate(root.children):
            baseY = 0.4 if childIndex == 0 else 0.9
            for j, point in enumerate(child.children[1:], 1):
                yValue = round(baseY - 0.05 * (j - 1), 2)
                lines.append(f'  "{quoteText(point.text)}": [{formatCoord(xValue)}, '
                             f'{formatCoord(yValue)}] radius:0')
    return lines


# ---------------------------------------------------------------------------
# star（10.8〜10.10）
# ---------------------------------------------------------------------------

def compactAxis(values):
    """ブロックのある値だけを、0 を基準に順序を保って詰める写像を返す。"""
    ordered = sorted(set(values) | {0})
    zeroIndex = ordered.index(0)
    return {value: index - zeroIndex for index, value in enumerate(ordered)}


def expandAxis(values, allValues):
    present = set(allValues) | {0}
    result = []
    for value in values:
        if value > 0:
            result.append(value + sum(1 for q in present if 0 < q <= value))
        elif value < 0:
            result.append(value - sum(1 for q in present if value <= q < 0))
        else:
            result.append(0)
    return result


def computeStarCells(children, degree, layout):
    count = len(children)
    cells = None
    for scale in range(1, GRID_MAX_SCALE + 1):
        candidate = []
        for index in range(1, count + 1):
            theta = math.radians(degree + 360 * (index - 1) / count)
            col = roundHalfAway(math.sin(theta) * GRID_SCALE_X * scale)
            row = roundHalfAway(-math.cos(theta) * GRID_SCALE_Y * scale)
            candidate.append((col, row))
        if len(set(candidate)) == count and (0, 0) not in candidate:
            cells = candidate
            break
    if cells is None:
        raise ConditionError(f'拡大率 m が {GRID_MAX_SCALE} を超えても配置が得られない（10.9.1）')

    # 手順2: 詰め
    colMap = compactAxis([c for c, r in cells])
    rowMap = compactAxis([r for c, r in cells])
    cells = [(colMap[c], rowMap[r]) for c, r in cells]

    # 手順3: 線ラベルの空き
    kUp = 0
    kDown = 0
    gapLeft = 0
    gapRight = 0
    upCandidates = []
    downCandidates = []
    for child, (col, row) in zip(children, cells):
        if child.label is None:
            continue
        if row == 0:
            if col < 0:
                gapLeft = 1
            elif col > 0:
                gapRight = 1
        elif abs(row) >= abs(col):
            if row < 0:
                upCandidates.append(-row)
            else:
                downCandidates.append(row)
    if upCandidates:
        kUp = min(upCandidates)
    if downCandidates:
        kDown = min(downCandidates)
    shifted = []
    for col, row in cells:
        if row == 0:
            if col < 0:
                col -= gapLeft
            elif col > 0:
                col += gapRight
        elif kUp >= 1 and row <= -kUp:
            row -= 1
        elif kDown >= 1 and row >= kDown:
            row += 1
        shifted.append((col, row))
    cells = shifted

    # 手順4: ブロック間の空白
    if layout in ('spacyX', 'spacyXY'):
        cols = [c for c, r in cells]
        newCols = expandAxis(cols, cols)
        cells = [(nc, r) for nc, (c, r) in zip(newCols, cells)]
    if layout in ('spacyY', 'spacyXY'):
        rows = [r for c, r in cells]
        newRows = expandAxis(rows, rows)
        cells = [(c, nr) for nr, (c, r) in zip(newRows, cells)]
    return cells


def generateStar(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)
    root = roots[0]
    if not root.children:
        raise ConditionError('レベル2の節が1個以上あること')
    for child in root.children:
        if child.children:
            raise ConditionError(f'レベル3以上が存在しないこと（{child.children[0].lineNo}行目）')
    cells = computeStarCells(root.children, opts.degree, opts.layout)
    allCells = [(0, 0)] + cells
    minCol = min(c for c, r in allCells)
    maxCol = max(c for c, r in allCells)
    minRow = min(r for c, r in allCells)
    maxRow = max(r for c, r in allCells)
    width = maxCol - minCol + 1
    cellMap = {(0 - minRow + 1, 0 - minCol + 1): shapeDef(root.nodeId, root.text, root.shape)}
    for child, (col, row) in zip(root.children, cells):
        cellMap[(row - minRow + 1, col - minCol + 1)] = shapeDef(child.nodeId, child.text, child.shape)

    lines = []
    if opts.layout == 'spacyPadding':
        lines.extend(BLOCK_FRONTMATTER)
    lines.extend(['block', f'columns {width}'])
    lines.extend(renderGrid(cellMap, maxRow - minRow + 1, width))
    reverse = opts.arrowDirection == 'reverse'
    edgeLines = [blockEdge(root.nodeId, child.nodeId, effectiveLine(child, opts, False),
                           child.label, reverse) for child in root.children]
    appendSection(lines, edgeLines)
    appendSection(lines, commonStyleLines(roots))
    return lines


# ---------------------------------------------------------------------------
# genogram（10.11）
# ---------------------------------------------------------------------------

GENDER_MAP = {'m': 'm', 'ｍ': 'm', 'f': 'f', 'ｆ': 'f', 'q': 'q', 'ｑ': 'q'}
GENDER_SHAPE = {'m': 'rect', 'f': 'trap-b', 'q': 'circle'}
SEPARATOR_PATTERN = re.compile(r'[&＆](結婚|離婚)')


class Person:
    def __init__(self, gender, displayText, textless):
        self.gender = gender
        self.displayText = displayText
        self.textless = textless
        self.deceased = False
        self.emphasis = False
        self.principal = False
        self.nodeId = ''

    def definition(self):
        return shapeDef(self.nodeId, self.displayText, GENDER_SHAPE[self.gender])

    def styleLine(self):
        if self.deceased and self.emphasis:
            return f'style {self.nodeId} fill:#000,color:#fff,stroke-width:3px'
        if self.deceased:
            return f'style {self.nodeId} fill:#000,color:#fff'
        if self.principal and self.emphasis:
            return f'style {self.nodeId} fill:#ff0,stroke-width:9px'
        if self.principal:
            return f'style {self.nodeId} stroke-width:9px'
        if self.emphasis:
            return f'style {self.nodeId} fill:#ff0,stroke-width:3px'
        return None


def parsePerson(text, lineNo):
    text = text.strip(' \t')
    if text == '' or text[0] not in GENDER_MAP:
        raise ConditionError(f'{lineNo}行目: 人物「{text}」が性別記号（m / f / q）で始まらない')
    gender = GENDER_MAP[text[0]]
    namePart = text[1:].strip(' \t')
    textless = namePart == '' or (len(namePart) == 1 and GENDER_MAP.get(namePart) == gender)
    person = Person(gender, FULL_SPACE if textless else namePart, textless)
    if not textless:
        display = namePart
        person.deceased = display.startswith('亡')
        person.emphasis = display.endswith('＊')
        core = display[:-1] if person.emphasis else display
        core = core.split('\\n', 1)[0]
        person.principal = core == '本人'
    return person


class Household:
    def __init__(self, node):
        self.node = node
        matches = list(SEPARATOR_PATTERN.finditer(node.text))
        if len(matches) > 1:
            raise ConditionError(f'{node.lineNo}行目: 1つの節に区切り（&結婚 / &離婚）が'
                                 f'{len(matches)}個ある（高々1個であること）')
        nodeId = node.nodeId
        if matches:
            match = matches[0]
            self.left = parsePerson(node.text[:match.start()], node.lineNo)
            self.right = parsePerson(node.text[match.end():], node.lineNo)
            self.divorce = match.group(1) == '離婚'
            self.couple = True
            self.mainIsLeft = not (self.left.textless and not self.right.textless)
            self.main = self.left if self.mainIsLeft else self.right
            self.spouse = self.right if self.mainIsLeft else self.left
            self.main.nodeId = nodeId
            self.spouse.nodeId = nodeId + 's'
            self.marriageId = 'M' + nodeId[1:]
            self.anchorId = self.marriageId
        else:
            self.left = parsePerson(node.text, node.lineNo)
            self.right = None
            self.couple = False
            self.mainIsLeft = True
            self.main = self.left
            self.spouse = None
            self.main.nodeId = nodeId
            self.marriageId = None
            self.anchorId = nodeId
        self.children = []
        self.extent = 1 if self.couple else 0
        self.width = 0
        self.anchor = 0
        self.childBases = []
        self.mainCol = 0

    def marriageDefinition(self):
        return f'{self.marriageId}(("//"))' if self.divorce else f'{self.marriageId}((" "))'


def layoutHousehold(house):
    for child in house.children:
        layoutHousehold(child)
    extent = house.extent
    kids = house.children
    if kids:
        bases = []
        total = 0
        for child in kids:
            bases.append(total)
            total += child.width
        anchor = (bases[0] + kids[0].mainCol + bases[-1] + kids[-1].mainCol) // 2
    else:
        bases = []
        total = 0
        anchor = extent
    shift = max(0, extent - anchor)
    bases = [b + shift for b in bases]
    anchor += shift
    if kids:
        width = max(total + shift, anchor + extent + 1)
    else:
        width = 2 * extent + 1
    house.childBases = bases
    house.anchor = anchor
    house.width = width
    if house.couple:
        house.mainCol = anchor - 1 if house.mainIsLeft else anchor + 1
    else:
        house.mainCol = anchor


def generateGenogram(roots, opts, ctx, typeId):
    requireSingleRoot(roots, typeId)

    def build(node):
        house = Household(node)
        house.children = [build(child) for child in node.children]
        return house

    rootHouse = build(roots[0])
    layoutHousehold(rootHouse)

    placements = []  # (level, col(1始まり), definition)

    def place(house, base):
        level = house.node.level
        anchorCol = base + house.anchor + 1
        if house.couple:
            placements.append((level, anchorCol - 1, house.left.definition()))
            placements.append((level, anchorCol, house.marriageDefinition()))
            placements.append((level, anchorCol + 1, house.right.definition()))
        else:
            placements.append((level, anchorCol, house.main.definition()))
        for child, childBase in zip(house.children, house.childBases):
            place(child, base + childBase)

    place(rootHouse, 0)
    gridWidth = rootHouse.width
    depth = max(level for level, col, definition in placements)

    layout = opts.layout
    spacers = {'tight': 0, 'normal': 1, 'spacyX': 1, 'spacyY': 2, 'spacyXY': 2,
               'spacyPadding': 1}[layout]
    doubleCols = layout in ('spacyX', 'spacyXY')
    width = 2 * gridWidth - 1 if doubleCols else gridWidth

    rowsByLevel = {}
    for level, col, definition in placements:
        outCol = 2 * col - 1 if doubleCols else col
        rowsByLevel.setdefault(level, {})[outCol] = definition

    lines = []
    if layout == 'spacyPadding':
        lines.extend(BLOCK_FRONTMATTER)
    lines.extend(['block', f'columns {width}'])
    for level in range(1, depth + 1):
        if level > 1:
            lines.extend([spaceToken(width)] * spacers)
        rowCells = rowsByLevel.get(level, {})
        lines.append(renderRow([rowCells.get(col) for col in range(1, width + 1)]))

    def internalEdges(house):
        if not house.couple:
            return []
        return [f'{house.main.nodeId} --- {house.marriageId}',
                f'{house.marriageId} --- {house.spouse.nodeId}']

    edgeLines = internalEdges(rootHouse)
    queue = [rootHouse]
    index = 0
    while index < len(queue):
        parent = queue[index]
        index += 1
        for child in parent.children:
            edgeLines.append(f'{parent.anchorId} --- {child.main.nodeId}')
            edgeLines.extend(internalEdges(child))
            queue.append(child)
    appendSection(lines, edgeLines)

    styleLines = []

    def collectStyles(house):
        for person in (house.main, house.spouse):
            if person is not None:
                styleLine = person.styleLine()
                if styleLine:
                    styleLines.append(styleLine)
        if house.couple:
            fill = '#fff' if house.divorce else '#000'
            styleLines.append(f'style {house.marriageId} fill:{fill}')
        for child in house.children:
            collectStyles(child)

    collectStyles(rootHouse)
    appendSection(lines, styleLines)
    return lines


# ---------------------------------------------------------------------------
# ブロックの処理
# ---------------------------------------------------------------------------

GENERATORS = {
    'hier-mind': generateMindmap,
    'hier-mindlabel': generateMindmap,
    'hier-block': generateHierBlock,
    'hier-flow': generateHierFlow,
    'fishBone': generateFishBone,
    'pie': generatePie,
    'venn': generateVenn,
    'struct-flow': generateStructFlow,
    'quadrant': generateQuadrant,
    'star': generateStar,
    'genogram': generateGenogram,
}
for _tableType in TABLE_TYPES:
    GENERATORS[_tableType] = generateTable


def processBlock(block):
    """1つのheading2diagramブロックを処理し、置き換え後の行リストを返す。

    エラー終了の事象が生じた場合は BlockError を送出する。
    """
    startLine = block['startLine']
    try:
        opts = parseBlockOptions(block['options'])
    except BlockOptionError as exc:
        raise BlockError(f'{startLine}行目のheading2diagramブロック: ブロックオプションのエラー: {exc}')

    explicit = bool(opts.types)
    ctx = BlockContext(startLine, explicit)
    raws = scanHeadingLines(block['body'], ctx)

    targetTypes = list(opts.types) if explicit else list(DEFAULT_TYPES)
    needsNormalParse = any(t != 'genogram' for t in targetTypes)
    needsGenogram = 'genogram' in targetTypes

    entries, normalWarnings = parseEntries(raws, False)
    if needsNormalParse:
        for message in normalWarnings:
            ctx.warn(message)
    genogramEntries = None
    if needsGenogram:
        genogramEntries, genogramWarnings = parseEntries(raws, True)
        for message in genogramWarnings:
            ctx.warn(message)

    validEntries = genogramEntries if not needsNormalParse else entries
    if not any(entry.text != '' for entry in validEntries):
        raise BlockError(f'{startLine}行目のheading2diagramブロック: 有効な見出し行が1行も無い')

    if any(t not in TABLE_TYPES for t in targetTypes):
        for entry in entries:
            if entry.text == '':
                ctx.warn(f'{entry.lineNo}行目: 内容（テキスト）が空の見出し行である'
                         f'（table系以外の図種では無視し、table系では空セルとして扱う）')

    trees = {}

    def getTree(kind):
        if kind not in trees:
            if kind == 'table':
                trees[kind] = buildTree(entries, True, ctx)
            elif kind == 'genogram':
                trees[kind] = buildTree(genogramEntries, False, ctx)
            else:
                trees[kind] = buildTree(entries, False, ctx)
        return trees[kind]

    if not explicit:
        hasLabel = any(node.label for node in iterDfs(getTree('normal')))
        if hasLabel:
            targetTypes[0] = 'hier-mindlabel'

    units = []
    errors = []
    for typeId in targetTypes:
        if typeId in TABLE_TYPES:
            roots = getTree('table')
        elif typeId == 'genogram':
            roots = getTree('genogram')
        else:
            roots = getTree('normal')
        try:
            bodyLines = GENERATORS[typeId](roots, opts, ctx, typeId)
        except ConditionError as exc:
            message = f'{startLine}行目のheading2diagramブロック: 図種 {typeId} の入力条件違反: {exc}'
            if explicit:
                errors.append(message)
            else:
                ctx.warn(message + '。この図種をスキップする')
            continue
        fence = '```plantuml' if typeId in PLANTUML_TYPES else '```mermaid'
        units.append([fence] + bodyLines + ['```'])

    if errors:
        raise BlockError('\n'.join(errors))
    if not units:
        raise BlockError(f'{startLine}行目のheading2diagramブロック: 生成できた図種が1つも無い')

    result = []
    for index, unit in enumerate(units):
        if index > 0:
            result.append('')
        result.extend(unit)
    return result


# ---------------------------------------------------------------------------
# Markdown の走査（4.0）
# ---------------------------------------------------------------------------

OPEN_FENCE_PATTERN = re.compile(r'^(`{3,}|~{3,})(.*)$')


def scanDocument(lines):
    """入力行を、そのまま出力する行とheading2diagramブロックの列に分ける。"""
    segments = []
    index = 0
    total = len(lines)
    while index < total:
        line = lines[index]
        match = OPEN_FENCE_PATTERN.match(line)
        if match and not (match.group(1)[0] == '`' and '`' in match.group(2)):
            fenceChar = match.group(1)[0]
            fenceCount = len(match.group(1))
            info = match.group(2)
            closePattern = re.compile('^' + re.escape(fenceChar) + '{' + str(fenceCount) + r',}[ \t]*$')
            endIndex = None
            for j in range(index + 1, total):
                if closePattern.match(lines[j]):
                    endIndex = j
                    break
            if endIndex is None:
                printWarning(f'{index + 1}行目: コードブロックの終了フェンス行が無いままファイル末尾に達した。'
                             f'ファイル末尾までを本文とする')
                bodyEnd = total
                nextIndex = total
            else:
                bodyEnd = endIndex
                nextIndex = endIndex + 1
            stripped = info.strip(' \t')
            isTarget = stripped == 'heading2diagram' or re.match(r'heading2diagram[ \t]', stripped)
            if isTarget:
                segments.append({
                    'kind': 'block',
                    'startLine': index + 1,
                    'options': stripped[len('heading2diagram'):],
                    'body': [(j + 1, lines[j]) for j in range(index + 1, bodyEnd)],
                })
            else:
                for j in range(index, nextIndex):
                    segments.append({'kind': 'text', 'line': lines[j]})
            index = nextIndex
            continue
        segments.append({'kind': 'text', 'line': line})
        index += 1
    return segments


def convertDocument(content):
    """入力文書全体を変換し、(出力文字列 or None, 終了コード) を返す。"""
    lines = content.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    segments = scanDocument(lines)
    outputLines = []
    hasBlock = False
    hasError = False
    for segment in segments:
        if segment['kind'] == 'text':
            outputLines.append(segment['line'])
            continue
        hasBlock = True
        try:
            outputLines.extend(processBlock(segment))
        except BlockError as exc:
            hasError = True
            for message in str(exc).split('\n'):
                printError(message)
    if hasError:
        return None, 1
    if not hasBlock:
        printWarning('入力ファイルにheading2diagramブロックが1つも無い。入力をそのまま出力する')
    if not outputLines:
        return '', 0
    return '\n'.join(outputLines) + '\n', 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(
        prog='heading2diagram.py',
        description='見出し形式Markdownからダイアグラム定義（PlantUML / Mermaid）を生成する')
    parser.add_argument('input', metavar='INPUT.md', help='入力Markdownファイル')
    parser.add_argument('-o', '--output', help='出力ファイル（省略時は標準出力）')
    args = parser.parse_args(argv)

    try:
        with open(args.input, 'r', encoding='utf-8') as inputFile:
            content = inputFile.read()
    except (OSError, UnicodeDecodeError) as exc:
        printError(f'入力ファイルを読み込めない: {args.input}: {exc}')
        return 1

    output, exitCode = convertDocument(content)
    if exitCode != 0:
        return exitCode

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8', newline='\n') as outputFile:
                outputFile.write(output)
        except OSError as exc:
            printError(f'出力ファイルへ書き込めない: {args.output}: {exc}')
            return 1
    else:
        sys.stdout.buffer.write(output.encode('utf-8'))
        sys.stdout.flush()
    return 0


if __name__ == '__main__':
    sys.exit(main())
