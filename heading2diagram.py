#!/usr/bin/env python3
"""heading2diagram: 見出し形式Markdownからダイアグラム定義を生成するCLIプログラム。

Markdown文書中の ```heading2diagram コードフェンスに記述した見出し形式の階層データを、
開始フェンス行のブロックオプションに従って PlantUML（mindmap / salt）および
Mermaid（flowchart / block / ishikawa / pie / venn / quadrantChart）の図定義に置き換える。

使い方:
    python heading2diagram.py INPUT.md [-o OUTPUT.md]

標準ライブラリのみを使用する（Python 3.10以上）。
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

TYPE_IDS = [
    'hier-mind', 'hier-mindlabel', 'hier-block', 'hier-flow', 'fishBone', 'pie', 'venn',
    'table', 'tablec', 'table1', 'table1c', 'table2', 'table2c', 'table3', 'table3c',
    'struct-flow', 'quadrant', 'star', 'genogram',
]
DEFAULT_TYPES = [
    'hier-mind', 'hier-mindlabel', 'hier-block', 'hier-flow', 'fishBone', 'pie', 'venn',
    'table', 'struct-flow', 'quadrant', 'star',
]
TABLE_TYPES = ['table', 'tablec', 'table1', 'table1c', 'table2', 'table2c', 'table3', 'table3c']
PLANTUML_TYPES = {'hier-mind', 'hier-mindlabel'} | set(TABLE_TYPES)

DIRECTIONS = ['TB', 'TD', 'BT', 'LR', 'RL']
LAYOUTS = ['tight', 'normal', 'spacyX', 'spacyY', 'spacyXY', 'spacyPadding']
LINE_STYLES = [
    'dotted', 'solid', 'thick', 'dottedArrow', 'solidArrow', 'thickArrow',
    'solidReverseArrow', 'dottedReverseArrow', 'thickReverseArrow',
    'solidBidirectionalArrow', 'dottedBidirectionalArrow', 'thickBidirectionalArrow',
]
ARROW_DIRECTIONS = ['default', 'reverse']
CURVES = ['default', 'linear', 'bumpX', 'bumpY', 'cardinal', 'catmullRom', 'monotoneX',
          'monotoneY', 'natural', 'step']

LINE_NAME_MAP = {
    '実線': 'solid', '点線': 'dotted', '太線': 'thick',
    '実線矢印': 'solidArrow', '点線矢印': 'dottedArrow', '太線矢印': 'thickArrow',
    '実線逆矢印': 'solidReverseArrow', '点線逆矢印': 'dottedReverseArrow',
    '太線逆矢印': 'thickReverseArrow',
    '実線双方向矢印': 'solidBidirectionalArrow', '点線双方向矢印': 'dottedBidirectionalArrow',
    '太線双方向矢印': 'thickBidirectionalArrow',
}
for _lineStyle in LINE_STYLES:
    LINE_NAME_MAP[_lineStyle] = _lineStyle

# (日本語名, 英語名, Mermaid書式の前半, 後半)
SHAPE_TABLE = [
    ('四角', 'rect', '["', '"]'),
    ('角丸', 'rounded', '("', '")'),
    ('スタ', 'stadium', '(["', '"])'),
    ('サブ', 'fr-rect', '[["', '"]]'),
    ('円柱', 'cyl', '[("', '")]'),
    ('円形', 'circle', '(("', '"))'),
    ('非対', 'odd', '>"', '"]'),
    ('ひし', 'diam', '{"', '"}'),
    ('六角', 'hex', '{{"', '"}}'),
    ('四右', 'lean-r', '[/"', '"/]'),
    ('四左', 'lean-l', '[\\"', '"\\]'),
    ('台形', 'trap-b', '[/"', '"\\]'),
    ('逆台', 'trap-t', '[\\"', '"/]'),
    ('重円', 'dbl-circ', '((("', '")))'),
    ('無枠', 'borderless', '["', '"]'),
]
SHAPE_NAME_MAP = {}
SHAPE_FORMAT = {}
for _jaName, _enName, _pre, _post in SHAPE_TABLE:
    SHAPE_NAME_MAP[_jaName] = _enName
    SHAPE_NAME_MAP[_enName] = _enName
    SHAPE_FORMAT[_enName] = (_pre, _post)

FLOW_SYMBOLS = {
    'solid': '---', 'dotted': '-.-', 'thick': '===',
    'solidArrow': '-->', 'dottedArrow': '-.->', 'thickArrow': '==>',
}
BLOCK_SYMBOLS = {
    'solid': '---', 'dotted': '-.-', 'thick': '===',
    'solidArrow': '--->', 'dottedArrow': '-.->', 'thickArrow': '===>',
    'solidReverseArrow': '<---', 'dottedReverseArrow': '<-.-', 'thickReverseArrow': '<===',
    'solidBidirectionalArrow': '<--->', 'dottedBidirectionalArrow': '<-.->',
    'thickBidirectionalArrow': '<===>',
}
BLOCK_REVERSED_SYMBOLS = dict(BLOCK_SYMBOLS)
BLOCK_REVERSED_SYMBOLS.update({
    'solidArrow': '<---', 'dottedArrow': '<-.-', 'thickArrow': '<===',
    'solidReverseArrow': '--->', 'dottedReverseArrow': '-.->', 'thickReverseArrow': '===>',
})
REVERSE_OR_BIDIRECTIONAL = {
    'solidReverseArrow': 'solid', 'solidBidirectionalArrow': 'solid',
    'dottedReverseArrow': 'dotted', 'dottedBidirectionalArrow': 'dotted',
    'thickReverseArrow': 'thick', 'thickBidirectionalArrow': 'thick',
}
ARROW_STRIP = dict(REVERSE_OR_BIDIRECTIONAL)
ARROW_STRIP.update({'solidArrow': 'solid', 'dottedArrow': 'dotted', 'thickArrow': 'thick'})
FLOW_REVERSE_DIRECTION = {'TB': 'BT', 'TD': 'BT', 'BT': 'TB', 'LR': 'RL', 'RL': 'LR'}

BLOCK_SPACY_FRONTMATTER = ['---', 'config:', '  block:', '    padding: 30', '---']

# star（10.9.1）
WIDE_CHAR_WIDTH = 16
NARROW_CHAR_WIDTH = 9
BLOCK_PADDING_X = 30
BLOCK_HEIGHT = 40
LABEL_PADDING_X = 8
LABEL_HEIGHT = 24
ANGLE_WEIGHT = 2.0
SIZE_PENALTY = 0.5
SEARCH_RANGE = 1.5
STAR_LAYOUT_VALUES = {  # minLineLength, labelMargin, minBlockGap, cellGap
    'normal': (30, 16, 16, 8),
    'spacyX': (60, 32, 32, 8),
    'spacyY': (60, 32, 32, 8),
    'spacyXY': (60, 32, 32, 8),
    'spacyPadding': (30, 16, 16, 30),
}
TIGHT_SCALE_X = 1.2
TIGHT_SCALE_Y = 1.7
TIGHT_MAX_SCALE = 1000

# genogram（10.11）
GENDER_MAP = {'m': 'm', 'ｍ': 'm', 'f': 'f', 'ｆ': 'f', 'q': 'q', 'ｑ': 'q'}
GENDER_SHAPE = {'m': 'rect', 'f': 'trap-b', 'q': 'circle'}
GENDER_SELF_SHAPE = {'m': 'fr-rect', 'f': 'hex', 'q': 'dbl-circ'}
GENOGRAM_SEPARATOR_RE = re.compile(r'[&＆](結婚|離婚)')

FULL_WIDTH_SPACE = '　'

HEADING_RE = re.compile(r'^(#+)(?:[ \t]+(.*))?$')
HEADING_TYPO_RE = re.compile(r'^#+\S')
COLOR_RE = re.compile(r'^(.*):(#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{3}))$', re.S)
COLOR_TYPO_RE = re.compile(r':#\S*$')
MODIFIER_RE = re.compile(r'^([^ \t;]*);')
NUMBER_RE = re.compile(r'[0-9]+(\.[0-9]+)?')
OPEN_FENCE_RE = re.compile(r'^(`{3,}|~{3,})(.*)$')


# ---------------------------------------------------------------------------
# 例外・警告
# ---------------------------------------------------------------------------

class FatalError(Exception):
    """エラー終了（終了コード1）となる事象。"""


class BlockOptionError(Exception):
    """ブロックオプションの解析エラー。"""


class ConditionError(Exception):
    """図種の入力条件違反。"""


class Reporter:
    """警告を stderr へ出力する（同じ内容の警告は1回のみ）。"""

    def __init__(self):
        self.seenMessages = set()

    def warn(self, message):
        if message in self.seenMessages:
            return
        self.seenMessages.add(message)
        sys.stderr.write('warning: ' + message + '\n')


def printError(message):
    sys.stderr.write('error: ' + message + '\n')


# ---------------------------------------------------------------------------
# データ構造
# ---------------------------------------------------------------------------

class Heading:
    """解析済みの見出し行。"""

    def __init__(self, lineNo, level, label, lineStyle, shape, text, color):
        self.lineNo = lineNo
        self.level = level
        self.label = label
        self.lineStyle = lineStyle
        self.shape = shape
        self.text = text
        self.color = color

    @property
    def isEmpty(self):
        return self.text == ''


class Node:
    """木の節。"""

    def __init__(self, heading, level):
        self.lineNo = heading.lineNo
        self.label = heading.label
        self.lineStyle = heading.lineStyle
        self.shape = heading.shape
        self.text = heading.text
        self.color = heading.color
        self.level = level
        self.children = []
        self.parent = None
        self.nodeId = ''


class Block:
    """heading2diagramブロック。"""

    def __init__(self, startLineNo, optionString, bodyLines, closed):
        self.startLineNo = startLineNo
        self.optionString = optionString
        self.bodyLines = bodyLines  # [(行番号, 行文字列), ...]
        self.closed = closed


# ---------------------------------------------------------------------------
# ブロックオプションの解析（3章）
# ---------------------------------------------------------------------------

class RaisingArgumentParser(argparse.ArgumentParser):
    """error() で終了せず例外を送出する ArgumentParser。"""

    def error(self, message):
        raise BlockOptionError(message)

    def exit(self, status=0, message=None):
        raise BlockOptionError(message or 'ブロックオプションの解析に失敗した')


def degreeValue(value):
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"--degree の値 '{value}' は数値でない")
    if not math.isfinite(number):
        raise argparse.ArgumentTypeError(f"--degree の値 '{value}' は数値でない")
    return number


def spanValue(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"--span の値 '{value}' は1以上の整数でない")
    if number < 1:
        raise argparse.ArgumentTypeError(f"--span の値 '{value}' は1以上の整数でない")
    return number


def makePositiveRatio(optionName):
    def positiveRatio(value):
        try:
            number = float(value)
        except ValueError:
            raise argparse.ArgumentTypeError(f"{optionName} の値 '{value}' は正の数でない")
        if not math.isfinite(number) or number <= 0:
            raise argparse.ArgumentTypeError(f"{optionName} の値 '{value}' は正の数でない")
        return number
    return positiveRatio


def makeBlockOptionParser():
    parser = RaisingArgumentParser(prog='heading2diagram', add_help=False)
    parser.add_argument('-t', '--type', dest='types', action='extend', nargs='+', default=None)
    parser.add_argument('--direction', default='TB')
    parser.add_argument('--layout', default='normal')
    parser.add_argument('--line', default='solid')
    parser.add_argument('--arrowDirection', default='default')
    parser.add_argument('--curve', default='default')
    parser.add_argument('--degree', type=degreeValue, default=0.0)
    parser.add_argument('--span', type=spanValue, default=4)
    parser.add_argument('--radius', type=makePositiveRatio('--radius'), default=None)
    parser.add_argument('--blockWidth', type=makePositiveRatio('--blockWidth'), default=None)
    return parser


def parseBlockOptions(optionString):
    try:
        tokens = shlex.split(optionString, posix=True)
    except ValueError as exc:
        raise BlockOptionError(f'引用符の対応が誤っている（{exc}）')
    options = makeBlockOptionParser().parse_args(tokens)
    choiceChecks = [
        ('--direction', options.direction, DIRECTIONS),
        ('--layout', options.layout, LAYOUTS),
        ('--line', options.line, LINE_STYLES),
        ('--arrowDirection', options.arrowDirection, ARROW_DIRECTIONS),
        ('--curve', options.curve, CURVES),
    ]
    for optionName, value, choices in choiceChecks:
        if value not in choices:
            raise BlockOptionError(
                f"{optionName} の値 '{value}' は選択肢外である（選択肢: {', '.join(choices)}）")
    if options.types is not None:
        uniqueTypes = []
        for typeId in options.types:
            if typeId not in TYPE_IDS:
                raise BlockOptionError(f"未知の図種ID '{typeId}' が指定された")
            if typeId not in uniqueTypes:
                uniqueTypes.append(typeId)
        options.types = uniqueTypes
    return options


# ---------------------------------------------------------------------------
# Markdown のコードフェンス認識（4.0）
# ---------------------------------------------------------------------------

def splitLines(text):
    if text == '':
        return []
    lines = text.split('\n')
    if text.endswith('\n'):
        lines.pop()
    return lines


def scanDocument(lines, reporter):
    """行の列を、そのまま出力する行（str）と Block の列に分ける。"""
    items = []
    index = 0
    lineCount = len(lines)
    while index < lineCount:
        line = lines[index]
        match = OPEN_FENCE_RE.match(line)
        if not match:
            items.append(line)
            index += 1
            continue
        fence, info = match.group(1), match.group(2)
        if fence[0] == '`' and '`' in info:
            items.append(line)
            index += 1
            continue
        closeRe = re.compile('^' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}[ \t]*$')
        endIndex = index + 1
        while endIndex < lineCount and not closeRe.match(lines[endIndex]):
            endIndex += 1
        closed = endIndex < lineCount
        if not closed:
            reporter.warn(f'{index + 1}行目: コードブロックの終了フェンス行が無いため、ファイル末尾までを本文とする')
        infoStripped = info.strip(' \t')
        isTarget = (infoStripped == 'heading2diagram'
                    or re.match(r'heading2diagram[ \t]', infoStripped) is not None)
        if isTarget:
            bodyLines = [(k + 1, lines[k]) for k in range(index + 1, endIndex)]
            items.append(Block(index + 1, infoStripped[len('heading2diagram'):], bodyLines, closed))
        else:
            stop = endIndex + 1 if closed else endIndex
            items.extend(lines[index:stop])
        index = endIndex + 1 if closed else lineCount
    return items


# ---------------------------------------------------------------------------
# 見出し行の解析（4.1）
# ---------------------------------------------------------------------------

def parseContent(content, lineNo, reporter):
    """見出し行の内容を (label, lineStyle, shape, text, color) に分解する。"""
    label = None
    rest = content
    if rest.startswith('|'):
        closeIndex = rest.find('|', 1)
        if closeIndex < 0:
            reporter.warn(f'{lineNo}行目: ラベルを閉じる「|」が無いため、先頭の「|」を含めてテキストとして扱う')
        else:
            labelText = rest[1:closeIndex].strip(' \t')
            rest = rest[closeIndex + 1:]
            if labelText == '':
                reporter.warn(f'{lineNo}行目: ラベルが空（||）のため、ラベル無しとして扱う')
            else:
                label = labelText
    rest = rest.strip(' \t')
    color = None
    colorMatch = COLOR_RE.match(rest)
    if colorMatch:
        rest = colorMatch.group(1)
        color = colorMatch.group(2)
    elif COLOR_TYPO_RE.search(rest):
        reporter.warn(f'{lineNo}行目: 「:#」の後が16進3桁・6桁の色ではない（色の書き間違いの可能性）。テキストの一部として扱う')
    rest = rest.lstrip(' \t')
    lineStyle = None
    shape = None
    for _ in range(2):
        modifierMatch = MODIFIER_RE.match(rest)
        if not modifierMatch:
            break
        name = modifierMatch.group(1)
        if name in LINE_NAME_MAP:
            if lineStyle is not None:
                reporter.warn(f'{lineNo}行目: 線種名が2回続いているため、2つ目の「{name};」をテキストの一部として扱う')
                break
            lineStyle = LINE_NAME_MAP[name]
        elif name in SHAPE_NAME_MAP:
            if shape is not None:
                reporter.warn(f'{lineNo}行目: 形状名が2回続いているため、2つ目の「{name};」をテキストの一部として扱う')
                break
            shape = SHAPE_NAME_MAP[name]
        else:
            reporter.warn(f'{lineNo}行目: 「{name};」は既知の線種名・形状名ではない（書き間違いの可能性）。テキストの一部として扱う')
            break
        rest = rest[modifierMatch.end():].lstrip(' \t')
    text = rest.strip(' \t')
    return label, lineStyle, shape, text, color


def parseHeadings(block, reporter, warnEmpty):
    headings = []
    for lineNo, line in block.bodyLines:
        if line.strip(' \t') == '':
            continue
        match = HEADING_RE.match(line)
        if match:
            level = len(match.group(1))
            content = match.group(2) or ''
            label, lineStyle, shape, text, color = parseContent(content, lineNo, reporter)
            heading = Heading(lineNo, level, label, lineStyle, shape, text, color)
            if heading.isEmpty and warnEmpty:
                reporter.warn(f'{lineNo}行目: テキストが空の見出し行である（table系以外の図種では無視し、table系では空セルとして扱う）')
            headings.append(heading)
        elif HEADING_TYPO_RE.match(line):
            reporter.warn(f'{lineNo}行目: 「#」の直後に空白が無い（見出し行の書き間違いの可能性）。この行を無視する')
        else:
            reporter.warn(f'{lineNo}行目: 見出し行でも空行でもないため無視する')
    return headings


# ---------------------------------------------------------------------------
# 木の構築（4.2）
# ---------------------------------------------------------------------------

def buildForest(headings, includeEmpty, reporter):
    roots = []
    stack = []
    previousLevel = 0
    for heading in headings:
        if heading.isEmpty and not includeEmpty:
            continue
        level = heading.level
        if level > previousLevel + 1:
            reporter.warn(f'{heading.lineNo}行目: 見出しのレベルが飛んでいるため、直前の見出し行の節の子（先頭行ならルート）として扱う')
            level = previousLevel + 1
        node = Node(heading, level)
        del stack[level - 1:]
        if level == 1:
            roots.append(node)
        else:
            parent = stack[level - 2]
            parent.children.append(node)
            node.parent = parent
        stack.append(node)
        previousLevel = level
    return roots


def assignNodeIds(roots):
    def assign(node, nodeId):
        node.nodeId = nodeId
        for index, child in enumerate(node.children, 1):
            assign(child, f'{nodeId}_{index}')
    for index, root in enumerate(roots, 1):
        assign(root, f'N{index}')


def iterDepthFirst(roots):
    for root in roots:
        stack = [root]
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.children))


def iterBreadthFirst(roots):
    queue = list(roots)
    position = 0
    while position < len(queue):
        node = queue[position]
        position += 1
        yield node
        queue.extend(node.children)


def maxLevel(roots):
    return max((node.level for node in iterDepthFirst(roots)), default=0)


def requireSingleRoot(roots):
    if len(roots) != 1:
        raise ConditionError(f'ルートがちょうど1個でない（ルートが{len(roots)}個ある）')
    return roots[0]


# ---------------------------------------------------------------------------
# 共通の出力補助
# ---------------------------------------------------------------------------

def mermaidQuote(text):
    return text.replace('"', '#quot;')


def mermaidNodeDef(nodeId, text, shape):
    prefix, suffix = SHAPE_FORMAT[shape or 'rect']
    return nodeId + prefix + mermaidQuote(text) + suffix


def nodeDefinition(node):
    return mermaidNodeDef(node.nodeId, node.text, node.shape)


def flowEdge(left, right, lineStyle, label):
    symbol = FLOW_SYMBOLS[lineStyle]
    if label:
        return f'{left} {symbol} |"{mermaidQuote(label)}"|{right}'
    return f'{left} {symbol} {right}'


def blockEdge(left, right, lineStyle, label, reverse):
    symbol = (BLOCK_REVERSED_SYMBOLS if reverse else BLOCK_SYMBOLS)[lineStyle]
    if label:
        return f'{left} -- "{mermaidQuote(label)}" {symbol} {right}'
    return f'{left} {symbol} {right}'


def colorStyleLines(nodes):
    lines = []
    for node in nodes:
        borderless = node.shape == 'borderless'
        if node.color and borderless:
            lines.append(f'style {node.nodeId} fill:{node.color},stroke:none')
        elif node.color:
            lines.append(f'style {node.nodeId} fill:{node.color}')
        elif borderless:
            lines.append(f'style {node.nodeId} fill:none,stroke:none')
    return lines


def spaceToken(count):
    if count <= 0:
        return None
    return 'space' if count == 1 else f'space:{count}'


def renderGridRow(items, width):
    """items: [(開始列(0始まり), 列数, 文字列), ...] を1行の block グリッド行にする。"""
    parts = []
    current = 0
    for column, span, text in sorted(items, key=lambda item: item[0]):
        token = spaceToken(column - current)
        if token:
            parts.append(token)
        parts.append(text)
        current = column + span
    token = spaceToken(width - current)
    if token:
        parts.append(token)
    return ' '.join(parts)


def tightLevelCoordinates(roots, depth):
    """10.1 の tight 時のレベル座標 t(L) と T を返す。"""
    labeledLevels = set()
    for node in iterDepthFirst(roots):
        if node.level >= 2 and node.label:
            labeledLevels.add(node.level)
    coords = {1: 1}
    for level in range(1, depth):
        gap = 1 if (level + 1) in labeledLevels else 0
        coords[level + 1] = coords[level] + 1 + gap
    return coords, coords[depth]


class TypeContext:
    """図種の生成に必要な情報。"""

    def __init__(self, forest, tableForest, options, reporter, fenceLineNo):
        self.forest = forest
        self.tableForest = tableForest
        self.options = options
        self.reporter = reporter
        self.fenceLineNo = fenceLineNo

    def blockLabel(self):
        return f'{self.fenceLineNo}行目のブロック'

    def resolveLineStyle(self, node, warnTypeId=None):
        """節の線種（無ければ --line）。warnTypeId 指定時は逆矢印・双方向矢印を外す。"""
        lineStyle = node.lineStyle if (node is not None and node.lineStyle) else self.options.line
        if warnTypeId and lineStyle in REVERSE_OR_BIDIRECTIONAL:
            self.reporter.warn(
                f'{self.blockLabel()}: 図種 {warnTypeId} では逆矢印・双方向矢印を表現できないため、矢印を外した線種として扱う')
            lineStyle = REVERSE_OR_BIDIRECTIONAL[lineStyle]
        return lineStyle


# ---------------------------------------------------------------------------
# hier-mind / hier-mindlabel（6.1, 6.2）
# ---------------------------------------------------------------------------

def generateMindmap(ctx, typeId, withLabel):
    root = requireSingleRoot(ctx.forest)
    options = ctx.options
    reporter = ctx.reporter
    direction = options.direction
    if direction == 'BT':
        reporter.warn(f'{ctx.blockLabel()}: 図種 {typeId} では --direction BT はサポートされていないため、TB として扱う')
        direction = 'TB'
    directionLine = {
        'TB': 'top to bottom direction', 'TD': 'top to bottom direction',
        'LR': 'left to right direction', 'RL': 'right to left direction',
    }[direction]
    lineStyle = options.line
    if lineStyle in ARROW_STRIP:
        reporter.warn(f'{ctx.blockLabel()}: 図種 {typeId} では矢印を表現できないため、--line {lineStyle} を {ARROW_STRIP[lineStyle]} として扱う')
        lineStyle = ARROW_STRIP[lineStyle]
    nodes = list(iterDepthFirst([root]))
    if any(node.shape not in (None, 'borderless', 'rounded') for node in nodes):
        reporter.warn(f'{ctx.blockLabel()}: 図種 {typeId}: PlantUML mindmapでは枠の形状を表現できない（「無枠」「角丸」以外の形状指定を無視する）')
    if any(node.lineStyle for node in nodes):
        reporter.warn(f'{ctx.blockLabel()}: 図種 {typeId}: PlantUML mindmapでは節ごとの線種を変更できない（線種名指定を無視する）')
    if withLabel and root.label:
        reporter.warn(f'{root.lineNo}行目: 図種 {typeId} ではルートのラベルを表現できないため無視する')

    if options.layout == 'tight':
        padding, margin = 3, 2
    elif options.layout == 'normal':
        padding, margin = 3, 5
    else:
        padding, margin = 5, 10

    lines = ['@startmindmap', '<style>', 'mindmapDiagram {', '  node {', '    RoundCorner 0',
             f'    Padding {padding}', f'    Margin {margin}', '  }']
    for node in nodes:
        if node.shape == 'rounded' or node.color:
            lines.append(f'  .{node.nodeId}Node {{')
            if node.shape == 'rounded':
                lines.append('    RoundCorner 8')
            if node.color:
                lines.append(f'    BackgroundColor {node.color}')
            lines.append('  }')
    if lineStyle == 'dotted':
        lines += ['  arrow {', '    LineStyle 2-2', '  }']
    elif lineStyle == 'thick':
        lines += ['  arrow {', '    LineThickness 4', '  }']
    lines += ['}', '</style>', directionLine]

    vertical = direction in ('TB', 'TD')
    if vertical:
        altLabel = ':' if lineStyle == 'dotted' else '|'
    else:
        altLabel = '…' if lineStyle == 'dotted' else '-'

    def emit(node, depth):
        stars = '*' * depth + ('_' if node.shape == 'borderless' else '')
        line = f'{stars} {node.text}'
        if node.shape == 'rounded' or node.color:
            line += f' <<{node.nodeId}Node>>'
        lines.append(line)
        labeledGroup = withLabel and any(child.label for child in node.children)
        for child in node.children:
            if labeledGroup:
                lines.append('*' * (depth + 1) + '_ ' + (child.label or altLabel))
                emit(child, depth + 2)
            else:
                emit(child, depth + 1)

    emit(root, 1)
    lines.append('@endmindmap')
    return lines


# ---------------------------------------------------------------------------
# hier-flow（6.3）
# ---------------------------------------------------------------------------

def generateHierFlow(ctx):
    root = requireSingleRoot(ctx.forest)
    options = ctx.options
    direction = options.direction
    vertical = direction in ('TB', 'TD', 'BT')
    reverse = options.arrowDirection == 'reverse'
    padding, nodeSpacing, rankSpacing = 8, 30, 30
    layout = options.layout
    if layout == 'tight':
        nodeSpacing, rankSpacing = 15, 15
    elif layout == 'spacyXY':
        nodeSpacing, rankSpacing = 50, 50
    elif layout == 'spacyX':
        if vertical:
            nodeSpacing = 50
        else:
            rankSpacing = 50
    elif layout == 'spacyY':
        if vertical:
            rankSpacing = 50
        else:
            nodeSpacing = 50
    elif layout == 'spacyPadding':
        padding = 16
    lines = ['---', 'config:', '  flowchart:', f'    padding: {padding}',
             f'    nodeSpacing: {nodeSpacing}', f'    rankSpacing: {rankSpacing}',
             '    diagramPadding: 5', '---']
    if options.curve != 'default':
        lines.append('%%{init:{"flowchart":{"curve":"' + options.curve + '"}}}%%')
    lines.append('flowchart ' + (FLOW_REVERSE_DIRECTION[direction] if reverse else direction))

    defined = set()

    def reference(node):
        if node.nodeId in defined:
            return node.nodeId
        defined.add(node.nodeId)
        return nodeDefinition(node)

    edgeCount = 0
    for parent in iterBreadthFirst([root]):
        for child in parent.children:
            lineStyle = ctx.resolveLineStyle(child, 'hier-flow')
            if reverse:
                left = reference(child)
                right = reference(parent)
            else:
                left = reference(parent)
                right = reference(child)
            lines.append(flowEdge(left, right, lineStyle, child.label))
            edgeCount += 1
    if edgeCount == 0:
        ctx.resolveLineStyle(None, 'hier-flow')
        lines.append(nodeDefinition(root))
    styles = colorStyleLines(iterDepthFirst([root]))
    if styles:
        lines.append('')
        lines += styles
    return lines


# ---------------------------------------------------------------------------
# hier-block（6.4, 10.2〜10.4）
# ---------------------------------------------------------------------------

def generateHierBlock(ctx):
    root = requireSingleRoot(ctx.forest)
    options = ctx.options
    layout = options.layout
    direction = 'TB' if options.direction == 'TD' else options.direction
    reverse = options.arrowDirection == 'reverse'
    depth = maxLevel([root])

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
    tightCoords, tightTotal = tightLevelCoordinates([root], depth)
    spacyX = layout in ('spacyX', 'spacyXY')
    spacyY = layout in ('spacyY', 'spacyXY')

    if direction in ('TB', 'BT'):
        width = 2 * leafCount - 1 if spacyX else leafCount
        if layout == 'tight':
            rowOfLevel = {level: tightCoords[level] for level in range(1, depth + 1)}
            rowCount = tightTotal
        elif spacyY:
            rowOfLevel = {level: 3 * level - 2 for level in range(1, depth + 1)}
            rowCount = 3 * depth - 2
        else:
            rowOfLevel = {level: 2 * level - 1 for level in range(1, depth + 1)}
            rowCount = 2 * depth - 1
        if direction == 'BT':
            rowOfLevel = {level: rowCount + 1 - row for level, row in rowOfLevel.items()}

        def cellOf(node):
            position = positions[node.nodeId]
            column = 2 * position - 1 if spacyX else position
            return rowOfLevel[node.level], column
    else:
        if layout == 'tight':
            columnOfLevel = {level: tightCoords[level] for level in range(1, depth + 1)}
            width = tightTotal
        elif spacyX:
            columnOfLevel = {level: 3 * level - 2 for level in range(1, depth + 1)}
            width = 3 * depth - 2
        else:
            columnOfLevel = {level: 2 * level - 1 for level in range(1, depth + 1)}
            width = 2 * depth - 1
        if direction == 'RL':
            columnOfLevel = {level: width + 1 - column for level, column in columnOfLevel.items()}
        rowCount = 2 * leafCount - 1 if spacyY else leafCount

        def cellOf(node):
            position = positions[node.nodeId]
            row = 2 * position - 1 if spacyY else position
            return row, columnOfLevel[node.level]

    rows = [[] for _ in range(rowCount)]
    for node in iterDepthFirst([root]):
        row, column = cellOf(node)
        rows[row - 1].append((column - 1, 1, nodeDefinition(node)))

    lines = []
    if layout == 'spacyPadding':
        lines += BLOCK_SPACY_FRONTMATTER
    lines += ['block', f'columns {width}']
    lines += [renderGridRow(items, width) for items in rows]
    edges = []
    for parent in iterBreadthFirst([root]):
        for child in parent.children:
            edges.append(blockEdge(parent.nodeId, child.nodeId, ctx.resolveLineStyle(child),
                                   child.label, reverse))
    if edges:
        lines.append('')
        lines += edges
    styles = colorStyleLines(iterDepthFirst([root]))
    if styles:
        lines.append('')
        lines += styles
    return lines


# ---------------------------------------------------------------------------
# fishBone（7章）
# ---------------------------------------------------------------------------

def generateFishBone(ctx):
    root = requireSingleRoot(ctx.forest)
    lines = ['ishikawa-beta']
    for node in iterDepthFirst([root]):
        lines.append('  ' * node.level + node.text)
    return lines


# ---------------------------------------------------------------------------
# pie（8.1）
# ---------------------------------------------------------------------------

def generatePie(ctx):
    root = requireSingleRoot(ctx.forest)
    slices = root.children
    if not slices:
        raise ConditionError('レベル2の節が1個も無い')
    if maxLevel([root]) >= 3:
        raise ConditionError('レベル3以上の節が存在する')
    parsedSlices = []
    for node in slices:
        text = node.text
        colonIndex = text.rfind(':')
        name = text[:colonIndex].strip(' \t') if colonIndex >= 0 else ''
        value = text[colonIndex + 1:].strip(' \t') if colonIndex >= 0 else ''
        if colonIndex < 0 or not NUMBER_RE.fullmatch(value) or name == '':
            raise ConditionError(f'{node.lineNo}行目のレベル2の節「{text}」が「名称:数値」形式でない')
        parsedSlices.append((name, value, node.color))
    if len(parsedSlices) >= 13:
        ctx.reporter.warn(f'{ctx.blockLabel()}: 図種 pie のスライスが13個以上ある（色は12個目まで割り当て、13個目以降の色指定は無視する）')
    themeItems = []
    for index, (name, value, color) in enumerate(parsedSlices[:12], 1):
        if color:
            themeItems.append(f'"pie{index}":"{color}"')
    themeItems.append('"pieOpacity":1')
    lines = ['%%{init: {"theme":"base","themeVariables":{']
    for index, item in enumerate(themeItems):
        lines.append('  ' + item + (',' if index < len(themeItems) - 1 else ''))
    lines.append('}}}%%')
    lines.append('pie showData')
    lines.append('title ' + root.text)
    for name, value, color in parsedSlices:
        lines.append(f'"{mermaidQuote(name)}" : {value}')
    return lines


# ---------------------------------------------------------------------------
# venn（8.2）
# ---------------------------------------------------------------------------

def generateVenn(ctx):
    roots = ctx.forest
    nodes = list(iterDepthFirst(roots))
    if maxLevel(roots) > 3:
        raise ConditionError('レベル4以上の節が存在する（レベルは3以下）')
    level1Count = sum(1 for node in nodes if node.level == 1)
    level2Count = sum(1 for node in nodes if node.level == 2)
    level3Count = sum(1 for node in nodes if node.level == 3)
    if not 1 <= level1Count <= 3:
        raise ConditionError(f'レベル1の節が{level1Count}個ある（1個以上3個以下）')
    if level2Count > 3:
        raise ConditionError(f'レベル2の節が{level2Count}個ある（高々3個）')
    if level3Count > 1:
        raise ConditionError(f'レベル3の節が{level3Count}個ある（高々1個）')
    level2Sets = [(1, 2), (1, 3), (2, 3)]
    bodyLines = []
    styleLines = []
    seenSets = 0
    seenLevel2 = 0
    for node in nodes:
        text = node.text
        colonIndex = text.rfind(':')
        number = None
        name = text
        if colonIndex >= 0:
            candidate = text[colonIndex + 1:].strip(' \t')
            if NUMBER_RE.fullmatch(candidate):
                number = candidate
                name = text[:colonIndex]
        name = name.strip(' \t')
        if name == '':
            raise ConditionError(f'{node.lineNo}行目の節の名称が空である')
        if node.level == 1:
            seenSets += 1
            region = f'N{seenSets}'
            line = f'  set {region}["{mermaidQuote(name)}"]'
        else:
            if node.level == 2:
                required = level2Sets[seenLevel2]
                seenLevel2 += 1
            else:
                required = (1, 2, 3)
            if max(required) > seenSets:
                needed = '・'.join(f'N{k}' for k in required)
                raise ConditionError(
                    f'{node.lineNo}行目の節に対応する集合（{needed}）がその節より前にすべて出現していない')
            region = ','.join(f'N{k}' for k in required)
            line = f'  union {region}["{mermaidQuote(name)}"]'
        if number is not None:
            line += ':' + number
        bodyLines.append(line)
        if node.color:
            styleLines.append(f'  style {region} fill:{node.color}')
    lines = ['venn-beta'] + bodyLines
    if styleLines:
        lines.append('')
        lines += styleLines
    return lines


# ---------------------------------------------------------------------------
# table系（8.3）
# ---------------------------------------------------------------------------

def displayWidth(text):
    return sum(2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1 for ch in text)


def generateTable(ctx, typeId):
    roots = ctx.tableForest
    if not roots:
        raise ConditionError('ルートが1個も無い')
    if maxLevel(roots) >= 3:
        raise ConditionError('レベル3以上の節が存在する（レベルは2以下）')
    boldColumn = int(typeId[5]) if len(typeId) > 5 and typeId[5].isdigit() else None
    centering = typeId.endswith('c')
    tableRows = []
    for root in roots:
        cells = [root.text] + [child.text for child in root.children]
        cells = [FULL_WIDTH_SPACE if cell.replace(' ', '').replace('\t', '') == '' else cell
                 for cell in cells]
        tableRows.append(cells)
    columnWidths = {}
    for cells in tableRows:
        for columnIndex, cell in enumerate(cells):
            columnWidths[columnIndex] = max(columnWidths.get(columnIndex, 0), displayWidth(cell))
    lines = ['@startsalt', '{#']
    for rowIndex, cells in enumerate(tableRows):
        outCells = []
        for columnIndex, cell in enumerate(cells):
            text = cell
            if boldColumn is not None and (rowIndex == 0 or columnIndex == boldColumn - 1):
                text = f'<b>{text}</b>'
            if centering:
                padWidth = columnWidths[columnIndex] - displayWidth(cell)
                padCount = padWidth // 2
                leftCount = padCount // 2
                rightCount = padCount - leftCount
                if columnIndex == len(cells) - 1:
                    rightCount = 0
                text = FULL_WIDTH_SPACE * leftCount + text + FULL_WIDTH_SPACE * rightCount
            outCells.append(text)
        lines.append('| ' + ' | '.join(outCells))
    lines += ['}', '@endsalt']
    return lines


# ---------------------------------------------------------------------------
# struct-flow（10.5〜10.6）
# ---------------------------------------------------------------------------

def generateStructFlow(ctx):
    roots = ctx.forest
    options = ctx.options
    layout = options.layout
    depth = maxLevel(roots)
    tightCoords, tightTotal = tightLevelCoordinates(roots, depth)
    if layout == 'tight':
        columnOfLevel = {level: tightCoords[level] for level in range(1, depth + 1)}
        width = tightTotal
    elif layout in ('spacyX', 'spacyXY'):
        columnOfLevel = {level: 3 * level - 2 for level in range(1, depth + 1)}
        width = 3 * depth - 2
    else:
        columnOfLevel = {level: 2 * level - 1 for level in range(1, depth + 1)}
        width = 2 * depth - 1
    spacyY = layout in ('spacyY', 'spacyXY')
    blankRow = renderGridRow([], width)

    groups = []
    for root in roots:
        rows = []

        def visit(node, sameRow):
            if not sameRow:
                rows.append([])
            rows[-1].append((columnOfLevel[node.level] - 1, 1, nodeDefinition(node)))
            for index, child in enumerate(node.children):
                visit(child, index == 0)

        visit(root, False)
        groups.append(rows)

    lines = []
    if layout == 'spacyPadding':
        lines += BLOCK_SPACY_FRONTMATTER
    lines += ['block', f'columns {width}']
    for groupIndex, rows in enumerate(groups):
        if groupIndex > 0:
            lines.append('')
            if spacyY:
                lines.append(blankRow)
        for rowIndex, items in enumerate(rows):
            if rowIndex > 0 and spacyY:
                lines.append(blankRow)
            lines.append(renderGridRow(items, width))

    edges = []

    def visitEdges(node):
        for index, child in enumerate(node.children):
            lineStyle = ctx.resolveLineStyle(child, 'struct-flow')
            if child.label or index == 0:
                source = node
            else:
                source = node.children[index - 1]
            edges.append(blockEdge(source.nodeId, child.nodeId, lineStyle, child.label, False))
            visitEdges(child)

    for rootIndex, root in enumerate(roots):
        if rootIndex > 0:
            if edges:
                edges.append('')
            lineStyle = ctx.resolveLineStyle(root, 'struct-flow')
            edges.append(blockEdge(roots[rootIndex - 1].nodeId, root.nodeId, lineStyle, None, False))
        visitEdges(root)
    if options.line in REVERSE_OR_BIDIRECTIONAL:
        ctx.resolveLineStyle(None, 'struct-flow')
    if edges:
        lines.append('')
        lines += edges
    styles = colorStyleLines(iterDepthFirst(roots))
    if styles:
        lines.append('')
        lines += styles
    return lines


# ---------------------------------------------------------------------------
# quadrant（9章）
# ---------------------------------------------------------------------------

def formatHundredths(value):
    if value % 10 == 0:
        return f'{value // 100}.{(value % 100) // 10}'
    return f'{value // 100}.{value % 100:02d}'


def generateQuadrant(ctx):
    roots = ctx.forest
    if len(roots) != 2:
        raise ConditionError(f'ルートがちょうど2個でない（ルートが{len(roots)}個ある）')
    for root in roots:
        if len(root.children) != 2:
            raise ConditionError(f'{root.lineNo}行目のルートのレベル2の節がちょうど2個でない')
        for child in root.children:
            if not 1 <= len(child.children) <= 9:
                raise ConditionError(f'{child.lineNo}行目のレベル2の節のレベル3の節が1個以上9個以下でない')
    if maxLevel(roots) >= 4:
        raise ConditionError('レベル4以上の節が存在する')
    quadrantOf = {(0, 0): 3, (0, 1): 2, (1, 0): 4, (1, 1): 1}
    quadrantNodes = {}
    for rootIndex, root in enumerate(roots):
        for childIndex, child in enumerate(root.children):
            quadrantNodes[quadrantOf[(rootIndex, childIndex)]] = child
    lines = []
    fills = [f'    quadrant{k}Fill: "{quadrantNodes[k].color}"'
             for k in range(1, 5) if quadrantNodes[k].color]
    if fills:
        lines += ['---', 'config:', '  themeVariables:'] + fills + ['---']
    lines.append('quadrantChart')
    lines.append(f'  x-axis "{mermaidQuote(roots[0].text)}" --> "{mermaidQuote(roots[1].text)}"')
    lines.append(f'  y-axis "{mermaidQuote(roots[0].children[0].text)}" --> '
                 f'"{mermaidQuote(roots[0].children[1].text)}"')
    for k in range(1, 5):
        lines.append(f'  quadrant-{k} "{mermaidQuote(quadrantNodes[k].children[0].text)}"')
    for rootIndex, root in enumerate(roots):
        xValue = 25 if rootIndex == 0 else 75
        for childIndex, child in enumerate(root.children):
            baseY = 40 if childIndex == 0 else 90
            for pointIndex, point in enumerate(child.children[1:], 1):
                yValue = baseY - 5 * (pointIndex - 1)
                lines.append(f'  "{mermaidQuote(point.text)}": '
                             f'[{formatHundredths(xValue)}, {formatHundredths(yValue)}] radius:0')
    return lines


# ---------------------------------------------------------------------------
# star（10.8〜10.9）
# ---------------------------------------------------------------------------

def roundHalfAway(value):
    if value == 0:
        return 0
    sign = 1 if value > 0 else -1
    return sign * int(math.floor(abs(value) + 0.5))


def estimatedTextWidth(text):
    return sum(WIDE_CHAR_WIDTH if unicodedata.east_asian_width(ch) in ('W', 'F')
               else NARROW_CHAR_WIDTH for ch in text)


def estimatedBlockSize(node):
    textWidth = estimatedTextWidth(node.text)
    shape = node.shape or 'rect'
    if shape == 'cyl':
        return textWidth + 6, 43 + 0.18 * textWidth
    if shape == 'circle':
        diameter = math.hypot(textWidth, LABEL_HEIGHT) + 6
        return diameter, diameter
    if shape == 'dbl-circ':
        diameter = math.hypot(textWidth, LABEL_HEIGHT) + 24
        return diameter, diameter
    if shape == 'diam':
        return textWidth + 38, textWidth + 38
    return textWidth + BLOCK_PADDING_X, BLOCK_HEIGHT


def starAngles(degree, count):
    return [degree + 360 * (index - 1) / count for index in range(1, count + 1)]


def searchStarPlacement(center, peripherals, options, span):
    minLineLength, labelMargin, minBlockGap, cellGap = STAR_LAYOUT_VALUES[options.layout]
    blockWidthRatio = options.blockWidth if options.blockWidth is not None else 1
    sizes = [estimatedBlockSize(node) for node in [center] + peripherals]
    naturalWidth = max(size[0] for size in sizes) * blockWidthRatio
    cellHeight = max(size[1] for size in sizes)
    columnWidth = naturalWidth / span
    colPitch = columnWidth + cellGap
    rowPitch = cellHeight + cellGap
    drawnWidth = columnWidth * span + cellGap * (span - 1)
    needs = []
    for node in peripherals:
        if node.label:
            needs.append((estimatedTextWidth(node.label) + LABEL_PADDING_X + 2 * labelMargin,
                          LABEL_HEIGHT + 2 * labelMargin))
        else:
            needs.append((minLineLength, minLineLength))
    count = len(peripherals)
    degree = options.degree
    angles = starAngles(degree, count)

    def cellsFor(radius):
        cells = []
        for angle in angles:
            theta = math.radians(angle)
            x = radius * math.sin(theta)
            y = -radius * math.cos(theta)
            cells.append((roundHalfAway(x / colPitch), roundHalfAway(y / rowPitch)))
        return cells

    def gaps(cellA, cellB):
        gapX = abs(cellA[0] - cellB[0]) * colPitch - drawnWidth
        gapY = abs(cellA[1] - cellB[1]) * rowPitch - cellHeight
        return gapX, gapY

    def isValid(cells, relaxed):
        for index, cell in enumerate(cells):
            gapX, gapY = gaps(cell, (0, 0))
            if relaxed:
                if not (gapX >= 0 or gapY >= 0):
                    return False
            elif not (gapX >= needs[index][0] or gapY >= needs[index][1]):
                return False
        threshold = 0 if relaxed else minBlockGap
        for i in range(count):
            for j in range(i + 1, count):
                gapX, gapY = gaps(cells[i], cells[j])
                if not (gapX >= threshold or gapY >= threshold):
                    return False
        return True

    def distortion(cells):
        step = 360 / count
        deltas = []
        rhos = []
        for index, (column, row) in enumerate(cells):
            realX = column * colPitch
            realY = row * rowPitch
            alpha = math.degrees(math.atan2(realX, -realY)) % 360
            tau = (degree + step * index) % 360
            diff = abs(alpha - tau) % 360
            deltas.append(min(diff, 360 - diff))
            rhos.append(math.hypot(realX, realY))
        meanRho = sum(rhos) / len(rhos)
        return ANGLE_WEIGHT * max(deltas) / step + (max(rhos) - min(rhos)) / meanRho

    radiusStep = min(colPitch, rowPitch) / 8
    firstRadius = None
    bestCells = None
    bestScore = None
    bestRadius = None
    k = 0
    while True:
        radius = rowPitch + k * radiusStep
        if radius > rowPitch * 1000:
            raise ConditionError('放射状の有効な配置が見つからない')
        cells = cellsFor(radius)
        if isValid(cells, False):
            if firstRadius is None:
                firstRadius = radius
            score = distortion(cells) + SIZE_PENALTY * (radius / firstRadius - 1)
            if bestCells is None or score < bestScore - 1e-9:
                bestCells, bestScore, bestRadius = cells, score, radius
        if firstRadius is not None and radius > firstRadius * SEARCH_RANGE:
            break
        k += 1

    if options.radius is None:
        return bestCells
    radius = bestRadius * options.radius
    cells = cellsFor(radius)
    if not isValid(cells, True):
        raise ConditionError(
            f'--radius の倍率ではブロックどうしが重なる（間隔が0px未満となる。指定された倍率: {options.radius:g}）')
    return cells


def tightStarPlacement(peripherals, degree):
    count = len(peripherals)
    angles = starAngles(degree, count)
    cells = None
    for scale in range(1, TIGHT_MAX_SCALE + 1):
        candidate = []
        for angle in angles:
            theta = math.radians(angle)
            candidate.append((roundHalfAway(math.sin(theta) * TIGHT_SCALE_X * scale),
                              roundHalfAway(-math.cos(theta) * TIGHT_SCALE_Y * scale)))
        if len(set(candidate)) == count and (0, 0) not in candidate:
            cells = candidate
            break
    if cells is None:
        raise ConditionError('--layout tight の放射状の配置が見つからない')
    # 手順2: ブロックの無い行・列を除去して詰める
    usedRows = sorted({row for _, row in cells} | {0})
    usedColumns = sorted({column for column, _ in cells} | {0})
    rowZero = usedRows.index(0)
    columnZero = usedColumns.index(0)
    rowMap = {row: index - rowZero for index, row in enumerate(usedRows)}
    columnMap = {column: index - columnZero for index, column in enumerate(usedColumns)}
    cells = [(columnMap[column], rowMap[row]) for column, row in cells]
    # 手順3: 線ラベルの空き
    gapUp = gapDown = gapLeft = gapRight = 0
    for node, (column, row) in zip(peripherals, cells):
        if not node.label:
            continue
        if row < 0:
            gapUp = 1
        elif row > 0:
            gapDown = 1
        elif column < 0:
            gapLeft = 1
        elif column > 0:
            gapRight = 1
    moved = []
    for column, row in cells:
        if row < 0:
            row -= gapUp
        elif row > 0:
            row += gapDown
        elif column < 0:
            column -= gapLeft
        elif column > 0:
            column += gapRight
        moved.append((column, row))
    return moved


def generateStar(ctx):
    center = requireSingleRoot(ctx.forest)
    peripherals = center.children
    if not peripherals:
        raise ConditionError('レベル2の節が1個も無い')
    if maxLevel([center]) >= 3:
        raise ConditionError('レベル3以上の節が存在する')
    options = ctx.options
    tight = options.layout == 'tight'
    if tight:
        span = 1
        cells = tightStarPlacement(peripherals, options.degree)
    else:
        span = options.span
        cells = searchStarPlacement(center, peripherals, options, span)
    placed = [(center, (0, 0))] + list(zip(peripherals, cells))
    minColumn = min(cell[0] for _, cell in placed)
    endColumn = max(cell[0] for _, cell in placed) + span
    width = endColumn - minColumn
    minRow = min(cell[1] for _, cell in placed)
    maxRow = max(cell[1] for _, cell in placed)
    suffix = f':{span}' if span >= 2 else ''
    lines = []
    if options.layout == 'spacyPadding':
        lines += BLOCK_SPACY_FRONTMATTER
    lines += ['block', f'columns {width}']
    for row in range(minRow, maxRow + 1):
        items = [(cell[0] - minColumn, span, nodeDefinition(node) + suffix)
                 for node, cell in placed if cell[1] == row]
        lines.append(renderGridRow(items, width))
    lines.append('')
    reverse = options.arrowDirection == 'reverse'
    for node in peripherals:
        lines.append(blockEdge(center.nodeId, node.nodeId, ctx.resolveLineStyle(node),
                               node.label, reverse))
    styles = colorStyleLines([center] + peripherals)
    if styles:
        lines.append('')
        lines += styles
    return lines


# ---------------------------------------------------------------------------
# genogram（10.11）
# ---------------------------------------------------------------------------

class Person:
    def __init__(self, gender, displayText, noText, deceased, emphasized, isSelf):
        self.gender = gender
        self.displayText = displayText
        self.noText = noText
        self.deceased = deceased
        self.emphasized = emphasized
        self.isSelf = isSelf
        self.nodeId = ''

    @property
    def shape(self):
        return (GENDER_SELF_SHAPE if self.isSelf else GENDER_SHAPE)[self.gender]

    def definition(self):
        return mermaidNodeDef(self.nodeId, self.displayText, self.shape)

    def styleLine(self):
        if self.deceased and self.emphasized:
            return f'style {self.nodeId} fill:#000,color:#fff,stroke-width:3px'
        if self.deceased:
            return f'style {self.nodeId} fill:#000,color:#fff'
        if self.emphasized:
            return f'style {self.nodeId} fill:#ff0,stroke-width:3px'
        return None


def parsePerson(text, lineNo):
    personText = text.strip(' \t')
    if personText == '' or personText[0] not in GENDER_MAP:
        raise ConditionError(f'{lineNo}行目の節: 人物「{personText}」が性別記号で始まらない（性別記号は m / f / q）')
    gender = GENDER_MAP[personText[0]]
    namePart = personText[1:].strip(' \t')
    noText = namePart == '' or (len(namePart) == 1 and GENDER_MAP.get(namePart) == gender)
    if noText:
        return Person(gender, FULL_WIDTH_SPACE, True, False, False, False)
    deceased = namePart.startswith('亡')
    emphasized = namePart.endswith('＊')
    core = namePart[:-1] if emphasized else namePart
    selfPart = core.split('\\n', 1)[0]
    return Person(gender, namePart, False, deceased, emphasized, selfPart == '本人')


class Household:
    def __init__(self, node, left, right, marriageKind):
        self.node = node
        self.left = left
        self.right = right
        self.marriageKind = marriageKind  # None / '結婚' / '離婚'
        if right is None:
            self.primary, self.spouse = left, None
        elif left.noText and not right.noText:
            self.primary, self.spouse = right, left
        else:
            self.primary, self.spouse = left, right
        self.primary.nodeId = node.nodeId
        if self.spouse is not None:
            self.spouse.nodeId = node.nodeId + 's'
        self.marriageId = 'M' + node.nodeId[1:]
        self.extent = 0 if right is None else 1

    @property
    def anchorId(self):
        return self.marriageId if self.right is not None else self.primary.nodeId

    def marriageDefinition(self):
        return self.marriageId + ('((" "))' if self.marriageKind == '結婚' else '(("//"))')


def parseHousehold(node):
    separators = list(GENOGRAM_SEPARATOR_RE.finditer(node.text))
    if len(separators) > 1:
        raise ConditionError(f'{node.lineNo}行目の節: 1つの節に区切り（&結婚 / &離婚）が2個以上ある')
    if not separators:
        return Household(node, parsePerson(node.text, node.lineNo), None, None)
    separator = separators[0]
    left = parsePerson(node.text[:separator.start()], node.lineNo)
    right = parsePerson(node.text[separator.end():], node.lineNo)
    return Household(node, left, right, separator.group(1))


def generateGenogram(ctx):
    root = requireSingleRoot(ctx.forest)
    nodes = list(iterDepthFirst([root]))
    households = {node.nodeId: parseHousehold(node) for node in nodes}
    layout = ctx.options.layout

    subtreeWidth = {}
    anchorColumn = {}
    childBases = {}
    primaryColumn = {}

    def layoutNode(node):
        household = households[node.nodeId]
        extent = household.extent
        for child in node.children:
            layoutNode(child)
        bases = []
        total = 0
        for child in node.children:
            bases.append(total)
            total += subtreeWidth[child.nodeId]
        if node.children:
            first, last = node.children[0], node.children[-1]
            anchor = (bases[0] + primaryColumn[first.nodeId]
                      + bases[-1] + primaryColumn[last.nodeId]) // 2
        else:
            anchor = extent
        shift = max(0, extent - anchor)
        bases = [base + shift for base in bases]
        anchor += shift
        if node.children:
            width = max(total + shift, anchor + extent + 1)
        else:
            width = 2 * extent + 1
        subtreeWidth[node.nodeId] = width
        anchorColumn[node.nodeId] = anchor
        childBases[node.nodeId] = bases
        if household.right is None:
            primaryColumn[node.nodeId] = anchor
        elif household.primary is household.left:
            primaryColumn[node.nodeId] = anchor - 1
        else:
            primaryColumn[node.nodeId] = anchor + 1

    layoutNode(root)
    width = subtreeWidth[root.nodeId]
    depth = maxLevel([root])
    rowCells = {level: [] for level in range(1, depth + 1)}

    def placeNode(node, base):
        household = households[node.nodeId]
        anchor = base + anchorColumn[node.nodeId]
        if household.right is None:
            rowCells[node.level].append((anchor, household.primary.definition()))
        else:
            rowCells[node.level].append((anchor - 1, household.left.definition()))
            rowCells[node.level].append((anchor, household.marriageDefinition()))
            rowCells[node.level].append((anchor + 1, household.right.definition()))
        for child, childBase in zip(node.children, childBases[node.nodeId]):
            placeNode(child, base + childBase)

    placeNode(root, 0)
    spacyX = layout in ('spacyX', 'spacyXY')
    blankCount = {'tight': 0, 'spacyY': 2, 'spacyXY': 2}.get(layout, 1)
    gridWidth = 2 * width - 1 if spacyX else width
    lines = []
    if layout == 'spacyPadding':
        lines += BLOCK_SPACY_FRONTMATTER
    lines += ['block', f'columns {gridWidth}']
    blankRow = renderGridRow([], gridWidth)
    for level in range(1, depth + 1):
        if level > 1:
            lines += [blankRow] * blankCount
        items = [((2 * column if spacyX else column), 1, text) for column, text in rowCells[level]]
        lines.append(renderGridRow(items, gridWidth))

    edges = []

    def householdEdges(household):
        if household.right is not None:
            edges.append(f'{household.primary.nodeId} --- {household.marriageId}')
            edges.append(f'{household.marriageId} --- {household.spouse.nodeId}')

    householdEdges(households[root.nodeId])
    for parent in iterBreadthFirst([root]):
        parentHousehold = households[parent.nodeId]
        for child in parent.children:
            childHousehold = households[child.nodeId]
            edges.append(f'{parentHousehold.anchorId} --- {childHousehold.primary.nodeId}')
            householdEdges(childHousehold)
    if edges:
        lines.append('')
        lines += edges

    styles = []
    for node in nodes:
        household = households[node.nodeId]
        for person in (household.primary, household.spouse):
            if person is not None and person.styleLine():
                styles.append(person.styleLine())
        if household.right is not None:
            fill = '#000' if household.marriageKind == '結婚' else '#fff'
            styles.append(f'style {household.marriageId} fill:{fill}')
    if styles:
        lines.append('')
        lines += styles
    return lines


# ---------------------------------------------------------------------------
# ブロックの処理
# ---------------------------------------------------------------------------

def generateType(ctx, typeId):
    if typeId == 'hier-mind':
        return generateMindmap(ctx, typeId, False)
    if typeId == 'hier-mindlabel':
        return generateMindmap(ctx, typeId, True)
    if typeId == 'hier-flow':
        return generateHierFlow(ctx)
    if typeId == 'hier-block':
        return generateHierBlock(ctx)
    if typeId == 'fishBone':
        return generateFishBone(ctx)
    if typeId == 'pie':
        return generatePie(ctx)
    if typeId == 'venn':
        return generateVenn(ctx)
    if typeId in TABLE_TYPES:
        return generateTable(ctx, typeId)
    if typeId == 'struct-flow':
        return generateStructFlow(ctx)
    if typeId == 'quadrant':
        return generateQuadrant(ctx)
    if typeId == 'star':
        return generateStar(ctx)
    if typeId == 'genogram':
        return generateGenogram(ctx)
    raise ValueError(typeId)


def processBlock(block, reporter):
    """ブロックを処理し、置き換え後の行のリストを返す。"""
    try:
        options = parseBlockOptions(block.optionString)
    except BlockOptionError as exc:
        raise FatalError(f'{block.startLineNo}行目のブロック: ブロックオプションのエラー: {exc}')
    explicit = options.types is not None
    targets = list(options.types) if explicit else list(DEFAULT_TYPES)
    warnEmpty = any(typeId not in TABLE_TYPES for typeId in targets)
    headings = parseHeadings(block, reporter, warnEmpty)
    forest = buildForest(headings, False, reporter)
    if not forest:
        raise FatalError(f'{block.startLineNo}行目のブロック: 有効な見出し行が1行も無い')
    assignNodeIds(forest)
    tableForest = None
    if any(typeId in TABLE_TYPES for typeId in targets):
        tableForest = buildForest(headings, True, reporter)
    ctx = TypeContext(forest, tableForest, options, reporter, block.startLineNo)
    hasLabel = any(node.label for node in iterDepthFirst(forest))

    if explicit:
        resolvedTargets = []
        for typeId in targets:
            if typeId == 'hier-mind' and hasLabel:
                reporter.warn(f'{block.startLineNo}行目のブロック: 入力にラベル（|x|）が含まれるため、hier-mind に代えて hier-mindlabel として生成する')
                typeId = 'hier-mindlabel'
            resolvedTargets.append(typeId)
    else:
        resolvedTargets = [typeId for typeId in DEFAULT_TYPES
                           if not (typeId == 'hier-mind' and hasLabel)
                           and not (typeId == 'hier-mindlabel' and not hasLabel)]

    units = []
    for typeId in resolvedTargets:
        try:
            bodyLines = generateType(ctx, typeId)
        except ConditionError as exc:
            message = f'{block.startLineNo}行目のブロック: 図種 {typeId} の入力条件を満たさない: {exc}'
            if explicit:
                raise FatalError(message)
            reporter.warn(message + '（この図種をスキップする）')
            continue
        fence = '```plantuml' if typeId in PLANTUML_TYPES else '```mermaid'
        units.append([fence] + bodyLines + ['```'])
    if not units:
        raise FatalError(f'{block.startLineNo}行目のブロック: 生成できた図種が1つも無い')
    replacement = []
    for index, unit in enumerate(units):
        if index > 0:
            replacement.append('')
        replacement += unit
    return replacement


def convertDocument(text, reporter):
    lines = splitLines(text)
    items = scanDocument(lines, reporter)
    blocks = [item for item in items if isinstance(item, Block)]
    if not blocks:
        reporter.warn('入力ファイルにheading2diagramブロックが1つも無いため、入力をそのまま出力する')
    outputLines = []
    for item in items:
        if isinstance(item, Block):
            outputLines += processBlock(item, reporter)
        else:
            outputLines.append(item)
    if not outputLines:
        return ''
    return '\n'.join(outputLines) + '\n'


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    argParser = argparse.ArgumentParser(
        prog='heading2diagram.py',
        description='見出し形式Markdownの heading2diagram ブロックからダイアグラム定義を生成する')
    argParser.add_argument('input', metavar='INPUT.md', help='入力のMarkdownファイル')
    argParser.add_argument('-o', '--output', metavar='OUTPUT.md', help='出力ファイル（省略時は標準出力）')
    args = argParser.parse_args(argv)

    try:
        with open(args.input, encoding='utf-8') as inputFile:
            text = inputFile.read()
    except (OSError, UnicodeDecodeError) as exc:
        printError(f'入力ファイル {args.input} を読み込めない: {exc}')
        return 1

    reporter = Reporter()
    try:
        outputText = convertDocument(text, reporter)
    except FatalError as exc:
        printError(str(exc))
        return 1

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8', newline='\n') as outputFile:
                outputFile.write(outputText)
        except OSError as exc:
            printError(f'出力ファイル {args.output} へ書き込めない: {exc}')
            return 1
    else:
        sys.stdout.buffer.write(outputText.encode('utf-8'))
        sys.stdout.flush()
    return 0


if __name__ == '__main__':
    sys.exit(main())
