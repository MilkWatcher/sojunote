import sys
import os
import re
import json
import shutil
import subprocess
from datetime import datetime

try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    _WEBENGINE = True
except ImportError:
    _WEBENGINE = False

_COLLAB_DIR   = os.path.join(os.path.expanduser('~'), 'collab-poc')
_COLLAB_INDEX = os.path.join(_COLLAB_DIR, 'dist-web', 'index.html')
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTextEdit, QTabWidget, QWidget,
    QVBoxLayout, QToolBar, QAction, QFileDialog, QMessageBox,
    QColorDialog, QDialog, QLabel, QLineEdit, QPushButton,
    QHBoxLayout, QCheckBox, QInputDialog, QSizePolicy, QToolButton,
    QComboBox, QSpinBox, QFormLayout, QMenu,
    QGraphicsView, QGraphicsScene, QGraphicsProxyWidget,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsPixmapItem,
    QGraphicsItem, QShortcut, QUndoStack, QUndoCommand
)
from PyQt5.QtGui import (
    QTextCharFormat, QColor, QFont, QTextCursor, QKeySequence,
    QIcon, QTextDocument, QPixmap, QPainter, QSyntaxHighlighter,
    QTextBlockFormat, QTextListFormat, QTextTableFormat, QImage,
    QBrush, QTextFrameFormat, QTextLength, QPainterPath, QPen
)
from PyQt5.QtCore import Qt, QSize, QRect, QTimer, QUrl, QByteArray, QBuffer, QIODevice, pyqtSignal, QPointF, QRectF
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog


DARK   = "#0d0d0d"
PANEL  = "#141414"
BORDER = "#1e1e1e"
TEXT   = "#d0d0d0"
DIM    = "#444"
ACCENT = "#2a2a2a"
CODE_BG = "#111111"

# (bg, letter, fg_contrast, display_name)
HIGHLIGHT_COLORS = [
    (None,      "×", "#555555", "Clear"),
    ("#ffea00", "Y", "#000000", "Yellow"),
    ("#00e676", "G", "#000000", "Green"),
    ("#00e5ff", "C", "#000000", "Cyan"),
    ("#ff6d00", "O", "#000000", "Orange"),
    ("#ff1744", "R", "#ffffff", "Red"),
    ("#2979ff", "B", "#ffffff", "Blue"),
    ("#d500f9", "P", "#ffffff", "Purple"),
]

# (hex, letter, display_name)
TEXT_COLORS = [
    ("#d0d0d0", "·", "Default"),
    ("#ffffff", "W", "White"),
    ("#ff5252", "R", "Red"),
    ("#ff9800", "O", "Orange"),
    ("#ffeb3b", "Y", "Yellow"),
    ("#69f0ae", "G", "Green"),
    ("#40c4ff", "B", "Blue"),
    ("#ea80fc", "P", "Purple"),
    ("#18ffff", "C", "Cyan"),
    ("#ff80ab", "K", "Pink"),
]

# Language index list — state = 100 + index means "in code block, this language"
LANGUAGES = ['', 'python', 'py', 'javascript', 'js', 'ts', 'typescript',
             'css', 'html', 'bash', 'sh', 'json', 'rust', 'go', 'cpp', 'c', 'java']

LANG_MAP = {lang: i for i, lang in enumerate(LANGUAGES)}

SYNTAX_RULES = {
    'python': [
        (r'\b(def|class|import|from|return|if|elif|else|for|while|try|except|finally|with|as|pass|break|continue|and|or|not|in|is|None|True|False|lambda|yield|async|await|raise|global|nonlocal|del|assert)\b', '#cc99cd'),
        (r'#[^\n]*',                            '#6a9955'),
        (r'"""[\s\S]*?"""',                     '#ce9178'),
        (r"'''[\s\S]*?'''",                     '#ce9178'),
        (r'"[^"\\]*(?:\\.[^"\\]*)*"',           '#ce9178'),
        (r"'[^'\\]*(?:\\.[^'\\]*)*'",           '#ce9178'),
        (r'\b\d+\.?\d*\b',                      '#b5cea8'),
        (r'\b(print|len|range|int|str|float|list|dict|set|tuple|type|open|super|self)\b', '#9cdcfe'),
    ],
    'javascript': [
        (r'\b(const|let|var|function|return|if|else|for|while|do|class|extends|import|export|from|async|await|new|this|typeof|instanceof|null|undefined|true|false|switch|case|break|continue|try|catch|finally|throw|of|in)\b', '#cc99cd'),
        (r'//[^\n]*',                           '#6a9955'),
        (r'/\*[\s\S]*?\*/',                     '#6a9955'),
        (r'`[^`]*`',                            '#ce9178'),
        (r'"[^"\\]*(?:\\.[^"\\]*)*"',           '#ce9178'),
        (r"'[^'\\]*(?:\\.[^'\\]*)*'",           '#ce9178'),
        (r'\b\d+\.?\d*\b',                      '#b5cea8'),
        (r'\b(console|document|window|Math|Array|Object|String|Promise|fetch)\b', '#9cdcfe'),
    ],
    'css': [
        (r'[a-zA-Z-]+(?=\s*:)',                 '#9cdcfe'),
        (r':\s*[^;{}\n]+',                      '#ce9178'),
        (r'#[0-9a-fA-F]{3,8}\b',               '#d4a76a'),
        (r'/\*[\s\S]*?\*/',                     '#6a9955'),
        (r'\b\d+\.?\d*(px|em|rem|vh|vw|%|s|ms|pt|fr|deg|turn)?\b', '#b5cea8'),
        (r'@[a-zA-Z-]+',                        '#c586c0'),
        (r':[a-zA-Z-]+',                        '#4ec9b0'),
    ],
    'html': [
        (r'<!--[\s\S]*?-->',                    '#6a9955'),
        (r'</?\w+',                             '#4ec9b0'),
        (r'>',                                  '#4ec9b0'),
        (r'\b[\w-]+=',                          '#9cdcfe'),
        (r'"[^"]*"',                            '#ce9178'),
        (r"'[^']*'",                            '#ce9178'),
        (r'&[a-zA-Z]+;',                        '#d4a76a'),
    ],
    'bash': [
        (r'#[^\n]*',                            '#6a9955'),
        (r'\b(if|then|else|elif|fi|for|while|do|done|case|esac|function|return|exit|echo|export|local|readonly|shift|source|alias|unset)\b', '#cc99cd'),
        (r'"[^"\\]*(?:\\.[^"\\]*)*"',           '#ce9178'),
        (r"'[^']*'",                            '#ce9178'),
        (r'\$\{?[\w@#?*!-]+\}?',               '#9cdcfe'),
        (r'\b\d+\b',                            '#b5cea8'),
    ],
    'json': [
        (r'"[^"\\]*(?:\\.[^"\\]*)*"\s*:',       '#9cdcfe'),
        (r':\s*"[^"\\]*(?:\\.[^"\\]*)*"',       '#ce9178'),
        (r'\b(true|false|null)\b',              '#cc99cd'),
        (r'\b\d+\.?\d*\b',                      '#b5cea8'),
    ],
}
SYNTAX_RULES['cpp'] = [
    (r'//[^\n]*',                           '#6a9955'),
    (r'/\*[\s\S]*?\*/',                     '#6a9955'),
    (r'\b(int|float|double|char|bool|void|long|short|unsigned|signed|auto|const|static|inline|virtual|override|explicit|extern|register|volatile|mutable|struct|class|enum|union|namespace|template|typename|public|private|protected|new|delete|return|if|else|for|while|do|switch|case|break|continue|try|catch|throw|using|typedef|nullptr|true|false|this|operator)\b', '#cc99cd'),
    (r'#\s*(include|define|pragma|ifdef|ifndef|endif|if|else|elif|undef)',  '#c586c0'),
    (r'<[a-zA-Z_/][^>]*>',                 '#ce9178'),
    (r'"[^"\\]*(?:\\.[^"\\]*)*"',           '#ce9178'),
    (r"'[^'\\]*(?:\\.[^'\\]*)*'",           '#ce9178'),
    (r'\b\d+\.?\d*[fFlLuU]*\b',            '#b5cea8'),
    (r'\b(std|cout|cin|endl|vector|string|map|set|pair|make_pair|push_back|size|begin|end)\b', '#9cdcfe'),
]
SYNTAX_RULES['java'] = [
    (r'//[^\n]*',                           '#6a9955'),
    (r'/\*[\s\S]*?\*/',                     '#6a9955'),
    (r'\b(int|float|double|char|boolean|void|long|short|byte|final|static|abstract|synchronized|volatile|transient|native|strictfp|class|interface|enum|extends|implements|new|return|if|else|for|while|do|switch|case|break|continue|try|catch|finally|throw|throws|import|package|public|private|protected|super|this|instanceof|null|true|false)\b', '#cc99cd'),
    (r'@[A-Za-z]+',                         '#c586c0'),
    (r'"[^"\\]*(?:\\.[^"\\]*)*"',           '#ce9178'),
    (r"'[^'\\]*(?:\\.[^'\\]*)*'",           '#ce9178'),
    (r'\b\d+\.?\d*[fFdDlL]?\b',            '#b5cea8'),
    (r'\b(System|String|Integer|Boolean|List|ArrayList|Map|HashMap|Set|HashSet|Object|Math|Arrays|Collections)\b', '#9cdcfe'),
]
SYNTAX_RULES['py']         = SYNTAX_RULES['python']
SYNTAX_RULES['js']         = SYNTAX_RULES['javascript']
SYNTAX_RULES['ts']         = SYNTAX_RULES['javascript']
SYNTAX_RULES['typescript'] = SYNTAX_RULES['javascript']
SYNTAX_RULES['sh']         = SYNTAX_RULES['bash']
SYNTAX_RULES['c']          = SYNTAX_RULES['cpp']

QSS = f"""
QMainWindow, QWidget {{ background: {DARK}; color: {TEXT}; }}
QMenuBar {{ background: {PANEL}; color: {TEXT}; border-bottom: 1px solid {BORDER}; padding: 2px; }}
QMenuBar::item {{ background: transparent; padding: 4px 10px; }}
QMenuBar::item:selected {{ background: {ACCENT}; }}
QMenu {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; }}
QMenu::item {{ padding: 6px 24px 6px 12px; }}
QMenu::item:selected {{ background: {ACCENT}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 0; }}
QToolBar {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; spacing: 1px; padding: 3px 6px; }}
QToolBar QToolButton {{ background: transparent; color: {TEXT}; border: none; padding: 4px 6px; border-radius: 3px; font-size: 12px; }}
QToolBar QToolButton:hover {{ background: {ACCENT}; }}
QToolBar QToolButton:checked {{ background: #1c2c1c; color: #66bb6a; }}
QToolBar::separator {{ background: {BORDER}; width: 1px; margin: 3px 3px; }}
QTabWidget::pane {{ border: none; background: {DARK}; }}
QTabBar {{ background: {PANEL}; }}
QTabBar::tab {{ background: {PANEL}; color: {DIM}; padding: 3px 10px; border: none; border-right: 1px solid {BORDER}; min-width: 50px; font-size: 11px; }}
QTabBar::tab:selected {{ background: {DARK}; color: {TEXT}; border-bottom: 2px solid #66bb6a; }}
QTabBar::tab:hover {{ background: {ACCENT}; color: {TEXT}; }}
QTextEdit {{ background: {DARK}; color: {TEXT}; border: none; padding: 32px 48px; font-family: 'Consolas'; font-size: 14px; selection-background-color: #1e3a1e; }}
QScrollBar:vertical {{ background: {DARK}; width: 6px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 20px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {DARK}; height: 6px; }}
QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 3px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QStatusBar {{ background: {PANEL}; color: {DIM}; border-top: 1px solid {BORDER}; font-size: 11px; }}
QLineEdit {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 3px; padding: 4px 8px; }}
QPushButton {{ background: {ACCENT}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 3px; padding: 5px 14px; }}
QPushButton:hover {{ background: #2e2e2e; }}
QPushButton:default {{ border-color: #66bb6a; }}
QDialog {{ background: {DARK}; color: {TEXT}; }}
QLabel {{ color: {TEXT}; }}
QCheckBox {{ color: {TEXT}; }}
QCheckBox::indicator {{ background: {PANEL}; border: 1px solid {BORDER}; width: 12px; height: 12px; border-radius: 2px; }}
QCheckBox::indicator:checked {{ background: #2a5a2a; border-color: #66bb6a; }}
QComboBox {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 3px; padding: 2px 6px; font-size: 11px; min-width: 80px; }}
QComboBox:hover {{ border-color: #333; }}
QComboBox::drop-down {{ border: none; width: 16px; }}
QComboBox QAbstractItemView {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; selection-background-color: {ACCENT}; }}
QSpinBox {{ background: {PANEL}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 3px; padding: 3px 6px; }}
QSpinBox::up-button, QSpinBox::down-button {{ background: {ACCENT}; border: none; width: 16px; }}
"""


def _swatch_icon(bg_hex, letter, fg_hex, size=22):
    px = QPixmap(size, size)
    px.fill(QColor(bg_hex) if bg_hex else QColor(DARK))
    painter = QPainter(px)
    if not bg_hex:
        painter.setPen(QColor("#333333"))
        painter.drawRect(0, 0, size - 1, size - 1)
    f = QFont("Arial", 9, QFont.Bold)
    painter.setFont(f)
    painter.setPen(QColor(fg_hex))
    painter.drawText(QRect(0, 0, size, size), Qt.AlignCenter, letter)
    painter.end()
    return QIcon(px)


# ── Syntax highlighter ────────────────────────────────────────────────────────

FENCE_HEADER_BG = "#161616"   # slightly lighter than CODE_BG for header/footer rows

class CodeHighlighter(QSyntaxHighlighter):
    def highlightBlock(self, text):
        prev = self.previousBlockState()
        in_block = prev >= 100
        lang_idx  = (prev - 100) if in_block else 0

        stripped = text.strip()
        is_fence = stripped.startswith('```')

        if is_fence:
            if not in_block:
                lang_str = stripped[3:].strip().lower()
                lang_idx = LANG_MAP.get(lang_str, 0)
                self.setCurrentBlockState(100 + lang_idx)
                # Header row: hide backticks, show language label
                tick_end = text.find('`', 0)
                lang_start = tick_end + 3  # after ```
                # Make backticks invisible
                invis = QTextCharFormat()
                invis.setBackground(QColor(FENCE_HEADER_BG))
                invis.setForeground(QColor(FENCE_HEADER_BG))
                invis.setFontFamily("Consolas")
                self.setFormat(0, lang_start, invis)
                # Language label — dim but readable
                if lang_start < len(text):
                    label_fmt = QTextCharFormat()
                    label_fmt.setBackground(QColor(FENCE_HEADER_BG))
                    label_fmt.setForeground(QColor("#606060"))
                    label_fmt.setFontFamily("Consolas")
                    label_fmt.setFontPointSize(10)
                    self.setFormat(lang_start, len(text) - lang_start, label_fmt)
            else:
                self.setCurrentBlockState(0)
                # Footer row: invisible
                foot = QTextCharFormat()
                foot.setBackground(QColor(FENCE_HEADER_BG))
                foot.setForeground(QColor(FENCE_HEADER_BG))
                foot.setFontFamily("Consolas")
                self.setFormat(0, len(text), foot)
            return

        if in_block:
            self.setCurrentBlockState(100 + lang_idx)
            base = QTextCharFormat()
            base.setBackground(QColor(CODE_BG))
            base.setForeground(QColor("#d4d4d4"))
            base.setFontFamily("Consolas")
            self.setFormat(0, len(text), base)
            lang_name = LANGUAGES[lang_idx] if lang_idx < len(LANGUAGES) else ''
            for pattern, color in SYNTAX_RULES.get(lang_name, []):
                for m in re.finditer(pattern, text):
                    fmt = QTextCharFormat()
                    fmt.setForeground(QColor(color))
                    self.setFormat(m.start(), m.end() - m.start(), fmt)
        else:
            self.setCurrentBlockState(0)


# ── Auto-pair editor ──────────────────────────────────────────────────────────

class PadEditor(QTextEdit):
    PAIRS = {'(': ')', '[': ']', '{': '}', '"': '"', "'": "'"}
    CLOSE = set(PAIRS.values())

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fmt_applying = False
        self._fmt_timer = QTimer(self)
        self._fmt_timer.setSingleShot(True)
        self._fmt_timer.setInterval(120)
        self._fmt_timer.timeout.connect(self._apply_block_formats)
        self.document().contentsChanged.connect(self._schedule_fmt)
        # 4-space tab width
        from PyQt5.QtGui import QFontMetricsF
        self.setTabStopDistance(QFontMetricsF(self.font()).horizontalAdvance(' ') * 5)

    def _schedule_fmt(self):
        if not self._fmt_applying:
            self._fmt_timer.start()

    def _apply_block_formats(self):
        self._fmt_applying = True
        doc = self.document()
        block = doc.begin()
        in_code = False
        while block.isValid():
            stripped = block.text().strip()
            is_fence = stripped.startswith('```')
            if is_fence:
                is_header = not in_code
                in_code = not in_code
                bg = QColor(FENCE_HEADER_BG)
                top    = 8 if is_header else 0
                bottom = 0 if is_header else 8
            elif in_code:
                bg     = QColor(CODE_BG)
                top    = 0
                bottom = 0
            else:
                bg     = QColor(DARK)
                top    = 0
                bottom = 0
            cur_fmt = block.blockFormat()
            if cur_fmt.background().color() != bg or cur_fmt.topMargin() != top or cur_fmt.bottomMargin() != bottom:
                new_fmt = QTextBlockFormat(cur_fmt)
                new_fmt.setBackground(bg)
                new_fmt.setTopMargin(top)
                new_fmt.setBottomMargin(bottom)
                c = QTextCursor(block)
                c.setBlockFormat(new_fmt)
            block = block.next()
        self._fmt_applying = False

    def keyPressEvent(self, event):
        key = event.text()
        cursor = self.textCursor()

        # Skip over existing closing char instead of inserting another
        if key in self.CLOSE and not cursor.hasSelection():
            peek = self.textCursor()
            peek.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 1)
            if peek.selectedText() == key:
                peek.clearSelection()
                self.setTextCursor(peek)
                return

        # Insert open + close and place cursor between them
        if key in self.PAIRS and not cursor.hasSelection():
            close = self.PAIRS[key]
            cursor.insertText(key + close)
            cursor.movePosition(QTextCursor.Left, QTextCursor.MoveAnchor, 1)
            self.setTextCursor(cursor)
            return

        # Smart backspace: delete both if cursor sits between an empty pair
        if event.key() == Qt.Key_Backspace and not cursor.hasSelection():
            pos = cursor.position()
            before_cur = self.textCursor()
            before_cur.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, 1)
            before_ch = before_cur.selectedText()
            after_cur = self.textCursor()
            after_cur.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 1)
            after_ch = after_cur.selectedText()
            if before_ch in self.PAIRS and after_ch == self.PAIRS[before_ch]:
                cursor.deletePreviousChar()
                cursor.deleteChar()
                return

        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            cursor = self.cursorForPosition(event.pos())
            for offset in (0, -1):
                c = QTextCursor(cursor)
                if offset:
                    c.movePosition(QTextCursor.Left)
                c.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 1)
                ch = c.selectedText()
                if ch in ('☐', '☑'):
                    c.insertText('☑' if ch == '☐' else '☐')
                    return
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        cursor = self.cursorForPosition(event.pos())
        # Check for image at click position (try char at and char before)
        img_cursor = None
        img_fmt = None
        for c in (cursor,):
            probe = QTextCursor(c)
            probe.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 1)
            cf = probe.charFormat()
            if cf.isImageFormat():
                img_cursor = probe
                img_fmt = cf.toImageFormat()
                break
            probe2 = QTextCursor(c)
            probe2.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, 1)
            cf2 = probe2.charFormat()
            if cf2.isImageFormat():
                img_cursor = probe2
                img_fmt = cf2.toImageFormat()
                break

        table = cursor.currentTable()

        if img_fmt:
            menu = QMenu(self)
            menu.setStyleSheet(self.styleSheet())
            menu.addAction("Resize…",        lambda: self._img_resize(img_cursor, img_fmt))
            menu.addAction("Align Left",     lambda: self._img_align(img_cursor, Qt.AlignLeft))
            menu.addAction("Align Centre",   lambda: self._img_align(img_cursor, Qt.AlignHCenter))
            menu.addAction("Align Right",    lambda: self._img_align(img_cursor, Qt.AlignRight))
            menu.exec_(event.globalPos())
            return

        if table:
            menu = QMenu(self)
            menu.setStyleSheet(self.styleSheet())
            menu.addAction("Set Column Width…", lambda: self._tbl_col_width(cursor, table))
            menu.addAction("Add Row",            lambda: table.insertRows(table.rows(), 1))
            menu.addAction("Add Column",         lambda: table.insertColumns(table.columns(), 1))
            menu.addAction("Remove Row",         lambda: table.removeRows(table.cellAt(cursor).row(), 1) if table.rows() > 1 else None)
            menu.addAction("Remove Column",      lambda: table.removeColumns(table.cellAt(cursor).column(), 1) if table.columns() > 1 else None)
            menu.exec_(event.globalPos())
            return

        super().contextMenuEvent(event)

    def _img_resize(self, img_cursor, img_fmt):
        cur_w = int(img_fmt.width()) or 400
        dlg = QDialog(self)
        dlg.setWindowTitle("Resize Image")
        dlg.setFixedSize(220, 110)
        layout = QFormLayout(dlg)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        w_spin = QSpinBox(); w_spin.setRange(10, 3000); w_spin.setValue(cur_w)
        layout.addRow("Width (px):", w_spin)
        btns = QHBoxLayout()
        ok = QPushButton("Apply"); ok.setDefault(True); ok.clicked.connect(dlg.accept)
        cn = QPushButton("Cancel"); cn.clicked.connect(dlg.reject)
        btns.addWidget(ok); btns.addWidget(cn)
        layout.addRow(btns)
        if dlg.exec_() != QDialog.Accepted:
            return
        new_fmt = QTextImageFormat()
        new_fmt.setName(img_fmt.name())
        new_fmt.setWidth(w_spin.value())
        img_cursor.setCharFormat(new_fmt)

    def _img_align(self, img_cursor, alignment):
        block_fmt = img_cursor.blockFormat()
        block_fmt.setAlignment(alignment)
        img_cursor.setBlockFormat(block_fmt)

    def _tbl_col_width(self, cursor, table):
        cell = table.cellAt(cursor)
        col = cell.column()
        w, ok = QInputDialog.getInt(self, "Column Width",
                                    f"Column {col + 1} width (px):", 100, 10, 2000)
        if not ok:
            return
        fmt = table.format()
        n = table.columns()
        existing = list(fmt.columnWidthConstraints())
        while len(existing) < n:
            existing.append(QTextLength())
        existing[col] = QTextLength(QTextLength.FixedLength, w)
        fmt.setColumnWidthConstraints(existing)
        table.setFormat(fmt)


# ── Table dialog ──────────────────────────────────────────────────────────────

class TableDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Insert Table")
        self.setFixedSize(220, 130)
        layout = QFormLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.rows = QSpinBox(); self.rows.setRange(1, 30); self.rows.setValue(3)
        self.cols = QSpinBox(); self.cols.setRange(1, 15); self.cols.setValue(3)
        layout.addRow("Rows:", self.rows)
        layout.addRow("Columns:", self.cols)
        btns = QHBoxLayout()
        ok = QPushButton("Insert"); ok.setDefault(True); ok.clicked.connect(self.accept)
        cn = QPushButton("Cancel"); cn.clicked.connect(self.reject)
        btns.addWidget(ok); btns.addWidget(cn)
        layout.addRow(btns)


# ── Line number gutter ───────────────────────────────────────────────────────

class LineNumberGutter(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self._w = 36
        self.setFixedWidth(self._w)
        self.setVisible(False)
        editor.verticalScrollBar().valueChanged.connect(self.update)
        editor.document().blockCountChanged.connect(self._update_width)
        editor.document().contentsChanged.connect(self.update)

    def _update_width(self, count):
        digits = len(str(max(1, count)))
        w = 14 + digits * 8
        if w != self._w:
            self._w = w
            self.setFixedWidth(w)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(DARK))
        painter.setFont(QFont("Consolas", 9))
        painter.setPen(QColor("#282828"))

        vp_offset = self.editor.viewport().pos().y()
        page_bottom = vp_offset + self.editor.viewport().height()

        block = self.editor.document().begin()
        n = 0
        while block.isValid():
            n += 1
            cursor = QTextCursor(block)
            rect = self.editor.cursorRect(cursor)
            y = rect.top() + vp_offset
            h = max(rect.height(), 1)
            if y > page_bottom:
                break
            if y + h >= 0:
                painter.drawText(
                    QRect(0, y, self._w - 5, h),
                    Qt.AlignRight | Qt.AlignVCenter, str(n)
                )
            block = block.next()
        painter.end()


# ── Find & Replace dialog ─────────────────────────────────────────────────────

class FindReplaceDialog(QDialog):
    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.setWindowTitle("Find & Replace")
        self.setFixedSize(400, 160)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(16, 16, 16, 16)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Find:"))
        self.find_input = QLineEdit()
        row1.addWidget(self.find_input)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Replace:"))
        self.replace_input = QLineEdit()
        row2.addWidget(self.replace_input)
        layout.addLayout(row2)

        self.case_check = QCheckBox("Match case")
        layout.addWidget(self.case_check)

        btns = QHBoxLayout()
        for label, fn in [("Find Next", self.find_next), ("Replace", self.replace_one), ("Replace All", self.replace_all)]:
            b = QPushButton(label)
            b.clicked.connect(fn)
            btns.addWidget(b)
        layout.addLayout(btns)

    def find_next(self):
        text = self.find_input.text()
        if not text:
            return
        flags = QTextDocument.FindFlags()
        if self.case_check.isChecked():
            flags |= QTextDocument.FindCaseSensitively
        if not self.editor.find(text, flags):
            cursor = self.editor.textCursor()
            cursor.movePosition(QTextCursor.Start)
            self.editor.setTextCursor(cursor)
            self.editor.find(text, flags)

    def replace_one(self):
        cursor = self.editor.textCursor()
        if cursor.hasSelection() and cursor.selectedText() == self.find_input.text():
            cursor.insertText(self.replace_input.text())
        self.find_next()

    def replace_all(self):
        find = self.find_input.text()
        replace = self.replace_input.text()
        if not find:
            return
        content = self.editor.toHtml()
        count = content.count(find)
        self.editor.setHtml(content.replace(find, replace))
        if self.parent():
            self.parent().status.showMessage(f"Replaced {count} occurrence(s)", 3000)


# ── Canvas ────────────────────────────────────────────────────────────────────

def _cvs_sep():
    w = QWidget()
    w.setFixedSize(1, 20)
    w.setStyleSheet(f"background: {BORDER};")
    return w


class AddItemCmd(QUndoCommand):
    def __init__(self, scene, item):
        super().__init__("Add")
        self._scene = scene
        self._item = item
    def redo(self): self._scene.addItem(self._item)
    def undo(self): self._scene.removeItem(self._item)


class RemoveItemCmd(QUndoCommand):
    def __init__(self, scene, item):
        super().__init__("Remove")
        self._scene = scene
        self._item = item
    def redo(self): self._scene.removeItem(self._item)
    def undo(self): self._scene.addItem(self._item)


class MoveItemCmd(QUndoCommand):
    def __init__(self, item, old_pos, new_pos):
        super().__init__("Move")
        self._item = item
        self._old = old_pos
        self._new = new_pos
    def redo(self): self._item.setPos(self._new)
    def undo(self): self._item.setPos(self._old)


class CanvasTextBox(QGraphicsItem):
    HEADER_H = 24
    W, H = 220, 160

    def __init__(self, pos, bg="#1e2030"):
        super().__init__()
        self.bg = bg
        self._w, self._h = self.W, self.H

        self._proxy = QGraphicsProxyWidget(self)
        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        vl = QVBoxLayout(inner)
        vl.setContentsMargins(2, 2, 2, 2)
        self.edit = QTextEdit()
        self.edit.setStyleSheet(
            "QTextEdit { background: transparent; color: #d0d0d0; border: none; "
            "font-family: Consolas; font-size: 12px; }"
        )
        self.edit.setFrameStyle(0)
        vl.addWidget(self.edit)
        inner.resize(self._w - 8, self._h - self.HEADER_H - 4)
        self._proxy.setWidget(inner)
        self._proxy.setPos(4, self.HEADER_H + 2)

        self.setPos(pos)
        self.setFlags(
            QGraphicsItem.ItemIsMovable |
            QGraphicsItem.ItemIsSelectable |
            QGraphicsItem.ItemSendsGeometryChanges
        )

    def boundingRect(self):
        return QRectF(0, 0, self._w, self._h)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)
        # Card body
        painter.setBrush(QBrush(QColor(self.bg)))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(0, 0, self._w, self._h), 8, 8)
        # Header strip (darker)
        hcol = QColor(self.bg).darker(160)
        painter.setBrush(QBrush(hcol))
        painter.drawRoundedRect(QRectF(0, 0, self._w, self.HEADER_H + 6), 8, 8)
        painter.drawRect(QRectF(0, self.HEADER_H - 2, self._w, 8))
        # Drag-handle dots
        painter.setBrush(QBrush(QColor(255, 255, 255, 60)))
        painter.setPen(Qt.NoPen)
        for xi in range(3):
            for yi in range(2):
                painter.drawEllipse(
                    int(self._w // 2 - 8 + xi * 8),
                    int(self.HEADER_H // 2 - 3 + yi * 6), 3, 3)
        # Selection border
        if int(option.state) & 1:
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor("#66bb6a"), 1.5))
            painter.drawRoundedRect(QRectF(0.75, 0.75, self._w - 1.5, self._h - 1.5), 8, 8)

    def to_dict(self):
        p = self.pos()
        return {"kind": "text", "x": p.x(), "y": p.y(),
                "w": self._w, "h": self._h,
                "bg": self.bg, "html": self.edit.toHtml()}

    @staticmethod
    def from_dict(d):
        item = CanvasTextBox(QPointF(d["x"], d["y"]), d.get("bg", "#1e2030"))
        item.edit.setHtml(d.get("html", ""))
        return item


class CanvasImageItem(QGraphicsPixmapItem):
    def __init__(self, pixmap, pos, source_path=""):
        super().__init__(pixmap)
        self.source_path = source_path
        self._orig = pixmap
        self.setPos(pos)
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable)

    def to_dict(self):
        p = self.pos()
        s = self.pixmap().size()
        d = {"kind": "image", "x": p.x(), "y": p.y(),
             "w": s.width(), "h": s.height(), "path": self.source_path}
        if not os.path.exists(self.source_path):
            ba = QByteArray()
            buf = QBuffer(ba)
            buf.open(QIODevice.WriteOnly)
            self._orig.save(buf, "PNG")
            buf.close()
            d["b64"] = bytes(ba.toBase64()).decode("ascii")
        return d

    @staticmethod
    def from_dict(d):
        pix = None
        if d.get("path") and os.path.exists(d["path"]):
            pix = QPixmap(d["path"])
        elif d.get("b64"):
            ba = QByteArray.fromBase64(d["b64"].encode("ascii"))
            pix = QPixmap()
            pix.loadFromData(ba, "PNG")
        if not pix or pix.isNull():
            return None
        w, h = int(d.get("w", pix.width())), int(d.get("h", pix.height()))
        pix = pix.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return CanvasImageItem(pix, QPointF(d["x"], d["y"]), d.get("path", ""))


class CanvasStroke(QGraphicsPathItem):
    def __init__(self, path, color="#e0e0e0", width=2):
        super().__init__(path)
        self.stroke_color = color
        self.stroke_width = width
        self.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        self.setBrush(Qt.NoBrush)

    def to_dict(self):
        path = self.path()
        pts = [[path.elementAt(i).x, path.elementAt(i).y]
               for i in range(path.elementCount())]
        return {"kind": "stroke", "color": self.stroke_color,
                "width": self.stroke_width, "pts": pts}

    @staticmethod
    def from_dict(d):
        pts = d.get("pts", [])
        if len(pts) < 2:
            return None
        path = QPainterPath(QPointF(pts[0][0], pts[0][1]))
        for p in pts[1:]:
            path.lineTo(QPointF(p[0], p[1]))
        return CanvasStroke(path, d.get("color", "#e0e0e0"), d.get("width", 2))


class CanvasView(QGraphicsView):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self._scene.setSceneRect(-5000, -5000, 10000, 10000)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QBrush(QColor(DARK)))

        self.undo_stack = QUndoStack(self)

        self.tool = "select"
        self.pen_color = "#e0e0e0"
        self.pen_width = 2
        self._draw_path = None
        self._draw_item = None
        self._draw_prev = None
        self._drag_start = {}

        sc_undo = QShortcut(QKeySequence.Undo, self)
        sc_undo.setContext(Qt.WidgetWithChildrenShortcut)
        sc_undo.activated.connect(self.undo_stack.undo)
        sc_redo = QShortcut(QKeySequence("Ctrl+Shift+Z"), self)
        sc_redo.setContext(Qt.WidgetWithChildrenShortcut)
        sc_redo.activated.connect(self.undo_stack.redo)

    def set_tool(self, tool):
        self.tool = tool
        if tool == "select":
            self.setDragMode(QGraphicsView.RubberBandDrag)
            self.setCursor(Qt.ArrowCursor)
        else:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.CrossCursor if tool in ("text", "image", "draw") else Qt.ForbiddenCursor)

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        new_scale = self.transform().m11() * factor
        if 0.2 <= new_scale <= 4.0:
            self.scale(factor, factor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            sp = self.mapToScene(event.pos())
            if self.tool == "text":
                self._add_text_box(sp); return
            elif self.tool == "image":
                self._add_image(); return
            elif self.tool == "draw":
                self._draw_path = QPainterPath(sp)
                self._draw_prev = sp
                self._draw_item = CanvasStroke(self._draw_path, self.pen_color, self.pen_width)
                self._scene.addItem(self._draw_item); return
            elif self.tool == "erase":
                self._erase_at(sp); return
            else:
                self._drag_start = {item: item.pos() for item in self._scene.selectedItems()}
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        sp = self.mapToScene(event.pos())
        if self.tool == "draw" and self._draw_path and event.buttons() & Qt.LeftButton:
            prev = self._draw_prev
            mid = QPointF((prev.x() + sp.x()) / 2, (prev.y() + sp.y()) / 2)
            self._draw_path.quadTo(prev, mid)
            self._draw_prev = sp
            self._draw_item.setPath(self._draw_path)
            self.viewport().update()
            return
        elif self.tool == "erase" and event.buttons() & Qt.LeftButton:
            self._erase_at(sp); return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.tool == "draw" and self._draw_item:
                self._scene.removeItem(self._draw_item)
                stroke = CanvasStroke(self._draw_path, self.pen_color, self.pen_width)
                self.undo_stack.push(AddItemCmd(self._scene, stroke))
                self._draw_path = None
                self._draw_item = None
                self._draw_prev = None
                self.changed.emit(); return
            elif self.tool == "select" and self._drag_start:
                for item, old_pos in self._drag_start.items():
                    if item.pos() != old_pos:
                        self.undo_stack.push(MoveItemCmd(item, old_pos, item.pos()))
                        self.changed.emit()
                self._drag_start = {}
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            for item in self._scene.selectedItems():
                self.undo_stack.push(RemoveItemCmd(self._scene, item))
            self.changed.emit()
        super().keyPressEvent(event)

    def _add_text_box(self, pos):
        color = QColorDialog.getColor(QColor("#1e2030"), self, "Card Colour")
        if not color.isValid():
            color = QColor("#1e2030")
        box = CanvasTextBox(pos, color.name())
        self.undo_stack.push(AddItemCmd(self._scene, box))
        self.changed.emit()

    def _add_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Insert Image", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            QMessageBox.warning(self, "Image", "Could not load image.")
            return
        if pix.width() > 600:
            pix = pix.scaledToWidth(600, Qt.SmoothTransformation)
        centre = self.mapToScene(self.viewport().rect().center())
        place = centre - QPointF(pix.width() / 2, pix.height() / 2)
        self.undo_stack.push(AddItemCmd(self._scene, CanvasImageItem(pix, place, path)))
        self.changed.emit()

    def _erase_at(self, pos):
        hit = QPainterPath()
        hit.addEllipse(pos, 12, 12)
        for item in self._scene.items(hit):
            if isinstance(item, CanvasStroke):
                self.undo_stack.push(RemoveItemCmd(self._scene, item))
                self.changed.emit()

    def serialize(self):
        items = [item.to_dict() for item in self._scene.items() if hasattr(item, "to_dict")]
        return {"type": "canvas", "items": items}

    def deserialize(self, data):
        self._scene.clear()
        for d in data.get("items", []):
            kind = d.get("kind")
            item = None
            if kind == "text":    item = CanvasTextBox.from_dict(d)
            elif kind == "image": item = CanvasImageItem.from_dict(d)
            elif kind == "stroke":item = CanvasStroke.from_dict(d)
            if item:
                self._scene.addItem(item)
        self.undo_stack.clear()


class CanvasTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.filepath = None
        self.modified = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.canvas = CanvasView()
        self.canvas.changed.connect(self._on_changed)

        # ── Canvas toolbar (QToolBar for overflow support) ──
        tb = QToolBar()
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setContextMenuPolicy(Qt.PreventContextMenu)
        tb.setIconSize(QSize(16, 16))

        self._tool_btns = {}
        for tool, label, tip in [
            ("select", "↖ Select", "Select / Move  (drag from header to move cards)"),
            ("text",   "T Card",   "Add Text Card"),
            ("draw",   "✎ Draw",   "Freehand Draw"),
            ("erase",  "⌫ Erase",  "Erase Strokes"),
            ("image",  "⬜ Image",  "Insert Image"),
        ]:
            btn = QToolButton()
            btn.setText(label)
            btn.setToolTip(tip)
            btn.setCheckable(True)
            btn.setStyleSheet(
                f"QToolButton {{ background: transparent; color: {TEXT}; border: none; "
                f"border-radius: 3px; padding: 4px 7px; font-size: 12px; }}"
                f"QToolButton:hover {{ background: {ACCENT}; }}"
                f"QToolButton:checked {{ background: {ACCENT}; color: #ffffff; }}"
            )
            btn.clicked.connect(lambda _, t=tool: self._set_tool(t))
            tb.addWidget(btn)
            self._tool_btns[tool] = btn

        tb.addSeparator()

        self._pen_swatch = QToolButton()
        self._pen_swatch.setFixedSize(22, 22)
        self._pen_swatch.setToolTip("Draw colour")
        self._pen_swatch.setStyleSheet(
            "QToolButton { background: #e0e0e0; border-radius: 3px; "
            f"border: 1px solid {BORDER}; margin: 3px; }}"
        )
        self._pen_swatch.clicked.connect(self._pick_pen_color)
        tb.addWidget(self._pen_swatch)

        self._pen_width = QSpinBox()
        self._pen_width.setRange(1, 20)
        self._pen_width.setValue(2)
        self._pen_width.setFixedWidth(52)
        self._pen_width.setToolTip("Pen width")
        self._pen_width.valueChanged.connect(lambda v: setattr(self.canvas, "pen_width", v))
        tb.addWidget(self._pen_width)

        tb.addSeparator()

        for label, slot, tip in [
            ("↩ Undo", self.canvas.undo_stack.undo, "Undo  Ctrl+Z"),
            ("↪ Redo", self.canvas.undo_stack.redo, "Redo  Ctrl+Shift+Z"),
        ]:
            btn = QToolButton()
            btn.setText(label)
            btn.setToolTip(tip)
            btn.setStyleSheet(
                f"QToolButton {{ background: transparent; color: {TEXT}; border: none; "
                f"border-radius: 3px; padding: 4px 7px; font-size: 12px; }}"
                f"QToolButton:hover {{ background: {ACCENT}; }}"
            )
            btn.clicked.connect(slot)
            tb.addWidget(btn)

        root.addWidget(tb)
        root.addWidget(self.canvas)

        self._set_tool("select")

        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(2000)
        self._auto_timer.timeout.connect(self._auto_save)

    def _set_tool(self, tool):
        self.canvas.set_tool(tool)
        for t, btn in self._tool_btns.items():
            btn.setChecked(t == tool)

    def _pick_pen_color(self):
        color = QColorDialog.getColor(QColor(self.canvas.pen_color), self, "Pen Colour")
        if color.isValid():
            self.canvas.pen_color = color.name()
            self._pen_swatch.setStyleSheet(
                f"QToolButton {{ background: {color.name()}; border-radius: 3px; "
                f"border: 1px solid {BORDER}; }}"
            )

    def _on_changed(self):
        self.modified = True
        idx = self._find_tab_index()
        if idx >= 0:
            mw = self._main_window()
            if mw:
                mw.tabs.setTabText(idx, "• " + self.title())
        self._auto_timer.start()

    def _auto_save(self):
        if not self.filepath:
            return
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.canvas.serialize(), f)
            self.modified = False
            mw = self._main_window()
            if mw:
                mw.status.showMessage(f"Auto-saved {datetime.now().strftime('%H:%M')}", 3000)
                idx = self._find_tab_index()
                if idx >= 0:
                    mw.tabs.setTabText(idx, self.title())
        except Exception:
            pass

    def _main_window(self):
        p = self.parent()
        while p and not isinstance(p, QMainWindow):
            p = p.parent()
        return p

    def _find_tab_index(self):
        mw = self._main_window()
        if mw:
            return mw.tabs.indexOf(self)
        return -1

    def title(self):
        return os.path.basename(self.filepath) if self.filepath else "canvas"


# ── Collab tab ────────────────────────────────────────────────────────────────

class CollabTab(QWidget):
    """Embeds the collab-poc web client in a QWebEngineView."""

    def __init__(self, parent=None, server_url="http://localhost:3000"):
        super().__init__(parent)
        self.modified = False
        self.filepath = None
        self._server_url = server_url

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Thin status bar
        bar = QWidget()
        bar.setFixedHeight(26)
        bar.setStyleSheet(f"background:{PANEL};border-bottom:1px solid {BORDER};")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(10, 0, 8, 0)
        self._status = QLabel("Loading…")
        self._status.setStyleSheet(f"color:{DIM};font-size:11px;")
        bl.addWidget(self._status)
        bl.addStretch()
        reload_btn = QPushButton("↺")
        reload_btn.setFixedSize(22, 22)
        reload_btn.setToolTip("Reload")
        reload_btn.setStyleSheet(
            f"QPushButton{{background:transparent;color:{DIM};border:none;font-size:13px;}}"
            f"QPushButton:hover{{color:{TEXT};}}"
        )
        reload_btn.clicked.connect(self._reload)
        bl.addWidget(reload_btn)
        root.addWidget(bar)

        if _WEBENGINE:
            self.view = QWebEngineView()
            self.view.loadFinished.connect(
                lambda ok: self._status.setText("Ready" if ok else "⚠ Could not load — is the server running?")
            )
            self._load_page()
            root.addWidget(self.view)
        else:
            lbl = QLabel(
                "PyQtWebEngine is not installed.\n\n"
                "Run:  pip install PyQtWebEngine\n"
                "then restart sojunote."
            )
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(f"color:{DIM};font-size:13px;")
            root.addWidget(lbl)

    def _load_page(self):
        # Prefer file:// from the local build; fall back to the HTTP server URL.
        if os.path.exists(_COLLAB_INDEX):
            self.view.load(QUrl.fromLocalFile(_COLLAB_INDEX))
            self._status.setText("Loading from local build…")
        else:
            self.view.load(QUrl(self._server_url))
            self._status.setText(f"Loading from {self._server_url}…")

    def _reload(self):
        if _WEBENGINE:
            self._load_page()

    def title(self):
        return "Collab"


# ── Tab widget ────────────────────────────────────────────────────────────────

class NoteTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.filepath = None
        self.modified = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.editor = PadEditor()
        self.editor.setAcceptRichText(True)
        self._highlighter = CodeHighlighter(self.editor.document())
        self.gutter = LineNumberGutter(self.editor)
        row.addWidget(self.gutter)
        row.addWidget(self.editor)
        outer.addLayout(row)

    def title(self):
        return os.path.basename(self.filepath) if self.filepath else "untitled"


# ── Main window ───────────────────────────────────────────────────────────────

class Pad(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("pad")
        self.resize(960, 680)
        self.setStyleSheet(QSS)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_change)
        self.setCentralWidget(self.tabs)

        add_btn = QToolButton()
        add_btn.setText(" + ")
        add_btn.setToolTip("New Tab  (Ctrl+T)")
        add_btn.setStyleSheet(
            f"QToolButton {{ background: transparent; color: {DIM}; border: none; "
            f"padding: 2px 6px; font-size: 13px; }}"
            f"QToolButton:hover {{ color: {TEXT}; background: {ACCENT}; border-radius: 3px; }}"
        )
        add_btn.clicked.connect(self._new_tab_prompt)
        self.tabs.setCornerWidget(add_btn, Qt.TopRightCorner)

        self.status = self.statusBar()
        self.status.showMessage("ready")
        self._line_nums = False

        self._build_menus()
        self._build_toolbar()
        self._collab_proc = None
        self._start_collab_server()
        self.new_tab()

    def current_editor(self):
        tab = self.tabs.currentWidget()
        return tab.editor if isinstance(tab, NoteTab) else None

    def current_tab(self):
        return self.tabs.currentWidget()

    # ── Menus ─────────────────────────────────────────────────────────────────

    def _build_menus(self):
        mb = self.menuBar()

        fm = mb.addMenu("File")
        self._action(fm, "New Tab",    self.new_tab,      "Ctrl+T")
        self._action(fm, "New Window", self.new_window,   "Ctrl+N")
        fm.addSeparator()
        self._action(fm, "Open…",      self.open_file,    "Ctrl+O")
        fm.addSeparator()
        self._action(fm, "Save",       self.save_file,    "Ctrl+S")
        self._action(fm, "Save As…",   self.save_file_as, "Ctrl+Shift+S")
        fm.addSeparator()
        self._action(fm, "Print…",     self.print_doc,    "Ctrl+P")
        fm.addSeparator()
        self._action(fm, "Exit",       self.close,        "Ctrl+Q")

        em = mb.addMenu("Edit")
        self._action(em, "Undo",       lambda: self.current_editor().undo(),      "Ctrl+Z")
        self._action(em, "Redo",       lambda: self.current_editor().redo(),      "Ctrl+Y")
        em.addSeparator()
        self._action(em, "Cut",        lambda: self.current_editor().cut(),       "Ctrl+X")
        self._action(em, "Copy",       lambda: self.current_editor().copy(),      "Ctrl+C")
        self._action(em, "Paste",      lambda: self.current_editor().paste(),     "Ctrl+V")
        self._action(em, "Select All", lambda: self.current_editor().selectAll(), "Ctrl+A")
        em.addSeparator()
        self._action(em, "Find & Replace…", self.find_replace,  "Ctrl+H")
        em.addSeparator()
        self._action(em, "Insert Link…",    self.insert_link,   "Ctrl+K")
        self._action(em, "Insert Code Block", self.insert_code_block, "Ctrl+Shift+K")
        em.addSeparator()
        ins = em.addMenu("Insert")
        self._action(ins, "Table…",         self.insert_table)
        self._action(ins, "Bullet List",    self.insert_bullet_list)
        self._action(ins, "Numbered List",  self.insert_numbered_list)
        self._action(ins, "Checkbox",       self.insert_checkbox)
        self._action(ins, "Image…",         self.insert_image)

        vm = mb.addMenu("View")
        self._action(vm, "Zoom In",           self.zoom_in,            "Ctrl++")
        self._action(vm, "Zoom Out",          self.zoom_out,           "Ctrl+-")
        self._action(vm, "Reset Zoom",        self.zoom_reset,         "Ctrl+0")
        vm.addSeparator()
        self._action(vm, "Toggle Line Numbers", self.toggle_line_numbers, "Ctrl+L")
        self._action(vm, "Toggle Toolbar",    self.toggle_toolbar)

        fmt = mb.addMenu("Format")
        self._action(fmt, "Bold",      self.toggle_bold,      "Ctrl+B")
        self._action(fmt, "Italic",    self.toggle_italic,    "Ctrl+I")
        self._action(fmt, "Underline", self.toggle_underline, "Ctrl+U")
        fmt.addSeparator()
        self._action(fmt, "Heading 1", lambda: self.set_heading(22), "Ctrl+1")
        self._action(fmt, "Heading 2", lambda: self.set_heading(17), "Ctrl+2")
        self._action(fmt, "Heading 3", lambda: self.set_heading(13), "Ctrl+3")
        fmt.addSeparator()
        fm_sub = fmt.addMenu("Font")
        for fname in ("Consolas", "Times New Roman", "Helvetica"):
            a = QAction(fname, self)
            a.triggered.connect(lambda _, f=fname: self.set_font_family(f))
            fm_sub.addAction(a)
        fmt.addSeparator()
        tc = fmt.addMenu("Text Color")
        for hex_c, _, name in TEXT_COLORS:
            a = QAction(name, self)
            a.setIcon(_swatch_icon(hex_c, "", hex_c))
            a.triggered.connect(lambda _, c=hex_c: self.set_text_color(c))
            tc.addAction(a)
        self._action(fmt, "Custom Text Color…", self.custom_text_color)
        fmt.addSeparator()
        hc = fmt.addMenu("Highlight")
        for bg, ltr, fg, name in HIGHLIGHT_COLORS:
            a = QAction(name, self)
            a.setIcon(_swatch_icon(bg, "", fg if bg else "#555"))
            a.triggered.connect(lambda _, b=bg, f=fg: self.set_highlight(b, f))
            hc.addAction(a)
        self._action(fmt, "Custom Highlight…", self.custom_highlight)

    def _action(self, menu, label, fn, shortcut=None):
        a = QAction(label, self)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        a.triggered.connect(fn)
        menu.addAction(a)
        return a

    # ── Toolbar ───────────────────────────────────────────────────────────────

    def _add_swatch_btn(self, bg, letter, fg, tip, fn):
        btn = QToolButton()
        btn.setIcon(_swatch_icon(bg, letter, fg))
        btn.setIconSize(QSize(22, 22))
        btn.setFixedSize(28, 28)
        btn.setToolTip(tip)
        btn.clicked.connect(fn)
        btn.setStyleSheet(
            f"QToolButton {{ border: none; border-radius: 3px; padding: 2px; }}"
            f"QToolButton:hover {{ background: {ACCENT}; }}"
        )
        return self.toolbar.addWidget(btn)  # returns QWidgetAction

    def _collapse_btn(self, label):
        btn = QToolButton()
        btn.setText(label)
        btn.setToolTip("Collapse / expand")
        btn.setStyleSheet(
            f"QToolButton {{ background: transparent; color: {DIM}; border: none; "
            f"padding: 1px 3px; font-size: 10px; border-radius: 2px; }}"
            f"QToolButton:hover {{ background: {ACCENT}; color: {TEXT}; }}"
        )
        self.toolbar.addWidget(btn)
        return btn

    def _toggle_section(self, btn, actions):
        if not actions:
            return
        show = not actions[0].isVisible()
        for a in actions:
            a.setVisible(show)
        t = btn.text()
        btn.setText(t.replace("◀", "▶") if not show else t.replace("▶", "◀"))

    def _build_toolbar(self):
        self.toolbar = QToolBar("Format")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(22, 22))
        self.toolbar.setContextMenuPolicy(Qt.PreventContextMenu)
        self.addToolBar(self.toolbar)

        def tb(label, fn, shortcut=None, checkable=False, tip=None):
            a = QAction(label, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.setCheckable(checkable)
            a.triggered.connect(fn)
            if tip:
                a.setToolTip(tip)
            self.toolbar.addAction(a)
            return a

        self.act_bold      = tb("B", self.toggle_bold,      "Ctrl+B", True, "Bold")
        self.act_italic    = tb("I", self.toggle_italic,    "Ctrl+I", True, "Italic")
        self.act_underline = tb("U", self.toggle_underline, "Ctrl+U", True, "Underline")
        self.toolbar.addSeparator()

        tc_btn = self._collapse_btn("◀ color")
        self._tc_widgets = []
        for hex_c, ltr, name in TEXT_COLORS[1:]:
            w = self._add_swatch_btn(DARK, ltr, hex_c, f"Text: {name}",
                                     lambda _, c=hex_c: self.set_text_color(c))
            self._tc_widgets.append(w)
        tc_btn.clicked.connect(lambda: self._toggle_section(tc_btn, self._tc_widgets))
        self.toolbar.addSeparator()

        hl_btn = self._collapse_btn("◀ hl")
        self._hl_widgets = []
        for bg, ltr, fg, name in HIGHLIGHT_COLORS:
            w = self._add_swatch_btn(bg, ltr, fg, f"Highlight: {name}",
                                     lambda _, b=bg, f=fg: self.set_highlight(b, f))
            self._hl_widgets.append(w)
        hl_btn.clicked.connect(lambda: self._toggle_section(hl_btn, self._hl_widgets))
        self.toolbar.addSeparator()

        tb("⌁",  self.insert_link,         "Ctrl+K",       tip="Insert Link")
        tb("</>", self.insert_code_block,   "Ctrl+Shift+K", tip="Insert Code Block")
        self.toolbar.addSeparator()

        ins_btn = self._collapse_btn("◀ insert")
        self._ins_widgets = []
        self._ins_widgets.append(tb("▦",  self.insert_table,        tip="Insert Table"))
        self._ins_widgets.append(tb("•",  self.insert_bullet_list,  tip="Bullet List"))
        self._ins_widgets.append(tb("1.", self.insert_numbered_list, tip="Numbered List"))
        self._ins_widgets.append(tb("☐",  self.insert_checkbox,     tip="Insert Checkbox"))
        ins_btn.clicked.connect(lambda: self._toggle_section(ins_btn, self._ins_widgets))
        tb("⬜", self.insert_image, tip="Insert Image")
        self.toolbar.addSeparator()

        tb("H1", lambda: self.set_heading(22), tip="Heading 1")
        tb("H2", lambda: self.set_heading(17), tip="Heading 2")
        tb("H3", lambda: self.set_heading(13), tip="Heading 3")
        self.toolbar.addSeparator()

        self.font_combo = QComboBox()
        self.font_combo.addItems(["Consolas", "Times New Roman", "Helvetica"])
        self.font_combo.setToolTip("Font")
        self.font_combo.currentTextChanged.connect(self.set_font_family)
        self.toolbar.addWidget(self.font_combo)

    def toggle_toolbar(self):
        self.toolbar.setVisible(not self.toolbar.isVisible())

    def toggle_line_numbers(self):
        self._line_nums = not self._line_nums
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if isinstance(tab, NoteTab):
                tab.gutter.setVisible(self._line_nums)

    # ── Tabs ──────────────────────────────────────────────────────────────────

    def _new_tab_prompt(self):
        has_collab = _WEBENGINE and os.path.exists(_COLLAB_INDEX)
        dlg = QDialog(self)
        dlg.setWindowTitle("New Tab")
        dlg.setFixedSize(320 if has_collab else 240, 110)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        layout.addWidget(QLabel("Choose tab type:"))
        btns = QHBoxLayout()
        txt = QPushButton("Text Note")
        cvs = QPushButton("Canvas")
        txt.setDefault(True)
        txt.clicked.connect(lambda: (dlg.accept(), self.new_tab()))
        cvs.clicked.connect(lambda: (dlg.accept(), self.new_canvas_tab()))
        btns.addWidget(txt)
        btns.addWidget(cvs)
        if has_collab:
            col = QPushButton("Collab")
            col.clicked.connect(lambda: (dlg.accept(), self.new_collab_tab()))
            btns.addWidget(col)
        layout.addLayout(btns)
        dlg.exec_()

    def new_canvas_tab(self, filepath=None):
        tab = CanvasTab(self)
        index = self.tabs.addTab(tab, tab.title())
        self.tabs.setCurrentIndex(index)
        if filepath:
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                tab.canvas.deserialize(data)
                tab.filepath = filepath
                tab.modified = False
                self.tabs.setTabText(index, tab.title())
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))
        tab.canvas.setFocus()
        return tab

    def new_tab(self, filepath=None):
        tab = NoteTab(self)
        tab.editor.textChanged.connect(lambda: self.on_text_changed(tab))
        tab.editor.cursorPositionChanged.connect(self.update_format_state)
        tab.gutter.setVisible(self._line_nums)
        index = self.tabs.addTab(tab, tab.title())
        self.tabs.setCurrentIndex(index)
        if filepath:
            self._load_into(tab, filepath)
        tab.editor.setFocus()
        return tab

    # ── Collab server lifecycle ───────────────────────────────────────────────

    def _start_collab_server(self):
        npx = shutil.which('npx')
        tsx = os.path.join(_COLLAB_DIR, 'src', 'start.ts')
        if not npx or not os.path.exists(tsx):
            return
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        try:
            self._collab_proc = subprocess.Popen(
                [npx, 'tsx', tsx],
                cwd=_COLLAB_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
        except Exception:
            self._collab_proc = None

    def _stop_collab_server(self):
        if self._collab_proc:
            self._collab_proc.terminate()
            try:
                self._collab_proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._collab_proc.kill()
            self._collab_proc = None

    def new_collab_tab(self):
        tab = CollabTab(self)
        index = self.tabs.addTab(tab, tab.title())
        self.tabs.setCurrentIndex(index)
        return tab

    def close_tab(self, index):
        tab = self.tabs.widget(index)
        if tab.modified:
            r = QMessageBox.question(self, "Unsaved changes",
                f'Save "{tab.title()}" before closing?',
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if r == QMessageBox.Save:
                self.tabs.setCurrentIndex(index)
                if not self.save_file():
                    return
            elif r == QMessageBox.Cancel:
                return
        self.tabs.removeTab(index)
        if self.tabs.count() == 0:
            self._new_tab_prompt()

    def on_tab_change(self, _):
        is_note = isinstance(self.tabs.currentWidget(), NoteTab)
        self.toolbar.setVisible(is_note)
        self.update_format_state()

    def on_text_changed(self, tab):
        if tab.editor._fmt_applying:
            return
        tab.modified = True
        idx = self.tabs.indexOf(tab)
        self.tabs.setTabText(idx, "• " + tab.title())

    # ── File ops ──────────────────────────────────────────────────────────────

    def new_window(self):
        Pad().show()

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open", "",
            "All Supported (*.html *.htm *.txt *.canvas);;Rich Text (*.html *.htm);;"
            "Plain Text (*.txt);;Canvas (*.canvas);;All Files (*)")
        if path:
            if path.lower().endswith(".canvas"):
                self.new_canvas_tab(path)
            else:
                self.new_tab(path)

    def _load_into(self, tab, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            if path.lower().endswith((".html", ".htm")):
                tab.editor.setHtml(content)
            else:
                tab.editor.setPlainText(content)
            tab.filepath = path
            tab.modified = False
            idx = self.tabs.indexOf(tab)
            self.tabs.setTabText(idx, tab.title())
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def save_file(self):
        tab = self.current_tab()
        if not tab:
            return False
        if not tab.filepath:
            return self.save_file_as()
        self._write(tab, tab.filepath)
        return True

    def save_file_as(self):
        tab = self.current_tab()
        if not tab:
            return False
        if isinstance(tab, CanvasTab):
            path, _ = QFileDialog.getSaveFileName(self, "Save As", tab.title(),
                "Canvas (*.canvas);;All Files (*)")
        else:
            path, _ = QFileDialog.getSaveFileName(self, "Save As", tab.title(),
                "Rich Text (*.html);;Plain Text (*.txt);;All Files (*)")
        if not path:
            return False
        self._write(tab, path)
        tab.filepath = path
        idx = self.tabs.indexOf(tab)
        self.tabs.setTabText(idx, tab.title())
        return True

    def _write(self, tab, path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                if isinstance(tab, CanvasTab):
                    json.dump(tab.canvas.serialize(), f)
                elif path.lower().endswith((".html", ".htm")):
                    f.write(tab.editor.toHtml())
                else:
                    f.write(tab.editor.toPlainText())
            tab.modified = False
            idx = self.tabs.indexOf(tab)
            self.tabs.setTabText(idx, tab.title())
            self.status.showMessage(f"Saved {path}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def print_doc(self):
        printer = QPrinter()
        dlg = QPrintDialog(printer, self)
        if dlg.exec_() == QPrintDialog.Accepted:
            self.current_editor().print_(printer)

    # ── Format ────────────────────────────────────────────────────────────────

    def toggle_bold(self):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Bold if e.fontWeight() != QFont.Bold else QFont.Normal)
        self._apply_format(fmt)

    def toggle_italic(self):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextCharFormat()
        fmt.setFontItalic(not e.fontItalic())
        self._apply_format(fmt)

    def toggle_underline(self):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextCharFormat()
        fmt.setFontUnderline(not e.fontUnderline())
        self._apply_format(fmt)

    def set_text_color(self, hex_color):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(hex_color))
        self._apply_format(fmt)

    def custom_text_color(self):
        color = QColorDialog.getColor(QColor(TEXT), self, "Text Color")
        if color.isValid():
            self.set_text_color(color.name())

    def set_highlight(self, bg_hex, fg_hex=None):
        fmt = QTextCharFormat()
        if bg_hex:
            fmt.setBackground(QColor(bg_hex))
            if fg_hex:
                fmt.setForeground(QColor(fg_hex))
        else:
            fmt.setBackground(QColor(DARK))
            fmt.setForeground(QColor(TEXT))
        self._apply_format(fmt)

    def custom_highlight(self):
        color = QColorDialog.getColor(QColor(PANEL), self, "Highlight Color")
        if color.isValid():
            r, g, b = color.red(), color.green(), color.blue()
            fg = "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 128 else "#ffffff"
            self.set_highlight(color.name(), fg)

    def _apply_format(self, fmt):
        e = self.current_editor()
        if not e:
            return
        cursor = e.textCursor()
        if cursor.hasSelection():
            cursor.mergeCharFormat(fmt)
        else:
            e.mergeCurrentCharFormat(fmt)

    def insert_link(self):
        e = self.current_editor()
        if not e:
            return
        cursor = e.textCursor()
        selected = cursor.selectedText()
        url, ok = QInputDialog.getText(self, "Insert Link", "URL:", text="https://")
        if ok and url:
            fmt = QTextCharFormat()
            fmt.setAnchor(True)
            fmt.setAnchorHref(url)
            fmt.setForeground(QColor("#40c4ff"))
            fmt.setFontUnderline(True)
            cursor.insertText(selected or url, fmt)

    def insert_code_block(self):
        e = self.current_editor()
        if not e:
            return
        lang, ok = QInputDialog.getText(self, "Code Block", "Language (e.g. python, css, js):", text="python")
        if not ok:
            return
        cursor = e.textCursor()
        # Insert on its own lines
        cursor.insertText(f"```{lang}\n\n```")
        # Move cursor to the blank line inside the block
        cursor.movePosition(QTextCursor.Left, QTextCursor.MoveAnchor, 4)
        e.setTextCursor(cursor)

    def insert_table(self):
        e = self.current_editor()
        if not e:
            return
        dlg = TableDialog(self)
        if dlg.exec_() != QDialog.Accepted:
            return
        rows, cols = dlg.rows.value(), dlg.cols.value()
        fmt = QTextTableFormat()
        fmt.setCellPadding(4)
        fmt.setCellSpacing(0)
        fmt.setBorder(1)
        fmt.setWidth(QTextLength(QTextLength.PercentageLength, 100))
        e.textCursor().insertTable(rows, cols, fmt)

    def insert_bullet_list(self):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextListFormat()
        fmt.setStyle(QTextListFormat.ListDisc)
        fmt.setIndent(1)
        e.textCursor().insertList(fmt)

    def insert_numbered_list(self):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextListFormat()
        fmt.setStyle(QTextListFormat.ListDecimal)
        fmt.setIndent(1)
        e.textCursor().insertList(fmt)

    def insert_checkbox(self):
        e = self.current_editor()
        if not e:
            return
        e.textCursor().insertText("☐ ")

    def insert_image(self):
        e = self.current_editor()
        if not e:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Insert Image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.svg *.webp)")
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            QMessageBox.warning(self, "Insert Image", "Could not load image.")
            return
        if pix.width() > 600:
            pix = pix.scaledToWidth(600, Qt.SmoothTransformation)
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.WriteOnly)
        pix.save(buf, "PNG")
        buf.close()
        b64 = bytes(ba.toBase64()).decode('ascii')
        e.textCursor().insertHtml(f'<img src="data:image/png;base64,{b64}">')

    def set_heading(self, pt_size):
        fmt = QTextCharFormat()
        fmt.setFontPointSize(pt_size)
        fmt.setFontWeight(QFont.Bold)
        self._apply_format(fmt)

    def set_font_family(self, family):
        e = self.current_editor()
        if not e:
            return
        fmt = QTextCharFormat()
        fmt.setFontFamily(family)
        self._apply_format(fmt)

    # ── Zoom (menu only) ──────────────────────────────────────────────────────

    def zoom_in(self):
        e = self.current_editor()
        if e:
            e.zoomIn(1)

    def zoom_out(self):
        e = self.current_editor()
        if e:
            e.zoomOut(1)

    def zoom_reset(self):
        e = self.current_editor()
        if e:
            font = e.font()
            font.setPointSize(14)
            e.setFont(font)

    # ── Find ──────────────────────────────────────────────────────────────────

    def find_replace(self):
        e = self.current_editor()
        if e:
            FindReplaceDialog(e, self).exec_()

    # ── State sync ────────────────────────────────────────────────────────────

    def update_format_state(self):
        e = self.current_editor()
        if not e:
            return
        self.act_bold.setChecked(e.fontWeight() == QFont.Bold)
        self.act_italic.setChecked(e.fontItalic())
        self.act_underline.setChecked(e.fontUnderline())

    # ── Close ─────────────────────────────────────────────────────────────────

    def closeEvent(self, event):
        self._stop_collab_server()
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if tab.modified:
                r = QMessageBox.question(self, "Unsaved changes",
                    f'Save "{tab.title()}" before exiting?',
                    QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
                if r == QMessageBox.Save:
                    self.tabs.setCurrentIndex(i)
                    self.save_file()
                elif r == QMessageBox.Cancel:
                    event.ignore()
                    return
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("pad")
    app.setStyleSheet(QSS)
    w = Pad()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
