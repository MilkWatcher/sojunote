import sys
import os
import re
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTextEdit, QTabWidget, QWidget,
    QVBoxLayout, QToolBar, QAction, QFileDialog, QMessageBox,
    QColorDialog, QDialog, QLabel, QLineEdit, QPushButton,
    QHBoxLayout, QCheckBox, QInputDialog, QSizePolicy, QToolButton
)
from PyQt5.QtGui import (
    QTextCharFormat, QColor, QFont, QTextCursor, QKeySequence,
    QIcon, QTextDocument, QPixmap, QPainter
)
from PyQt5.QtCore import Qt, QSize, QRect
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog


DARK   = "#0d0d0d"
PANEL  = "#141414"
BORDER = "#1e1e1e"
TEXT   = "#d0d0d0"
DIM    = "#444"
ACCENT = "#2a2a2a"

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
QTabBar::tab {{ background: {PANEL}; color: {DIM}; padding: 6px 16px; border: none; border-right: 1px solid {BORDER}; min-width: 80px; font-size: 12px; }}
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


class NoteTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.filepath = None
        self.modified = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.editor = QTextEdit()
        self.editor.setAcceptRichText(True)
        layout.addWidget(self.editor)

    def title(self):
        return os.path.basename(self.filepath) if self.filepath else "untitled"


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

        self.status = self.statusBar()
        self.status.showMessage("ready")

        self._build_menus()
        self._build_toolbar()
        self.new_tab()

    def current_editor(self):
        tab = self.tabs.currentWidget()
        return tab.editor if tab else None

    def current_tab(self):
        return self.tabs.currentWidget()

    # ── Menus ──────────────────────────────────────────────────────────────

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
        self._action(em, "Find & Replace…", self.find_replace, "Ctrl+H")
        em.addSeparator()
        self._action(em, "Insert Link…",    self.insert_link,  "Ctrl+K")

        vm = mb.addMenu("View")
        self._action(vm, "Zoom In",       self.zoom_in,        "Ctrl++")
        self._action(vm, "Zoom Out",      self.zoom_out,       "Ctrl+-")
        self._action(vm, "Reset Zoom",    self.zoom_reset,     "Ctrl+0")
        vm.addSeparator()
        self._action(vm, "Toggle Toolbar", self.toggle_toolbar)

        fmt = mb.addMenu("Format")
        self._action(fmt, "Bold",      self.toggle_bold,      "Ctrl+B")
        self._action(fmt, "Italic",    self.toggle_italic,    "Ctrl+I")
        self._action(fmt, "Underline", self.toggle_underline, "Ctrl+U")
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

    # ── Toolbar ────────────────────────────────────────────────────────────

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
        self.toolbar.addWidget(btn)
        return btn

    def _build_toolbar(self):
        self.toolbar = QToolBar("Format")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(22, 22))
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

        # Text color swatches — letter in the color, dark bg
        for hex_c, ltr, name in TEXT_COLORS[1:]:
            self._add_swatch_btn(DARK, ltr, hex_c, f"Text: {name}",
                                 lambda _, c=hex_c: self.set_text_color(c))
        self.toolbar.addSeparator()

        # Highlight swatches — bold bg color, contrasting letter
        for bg, ltr, fg, name in HIGHLIGHT_COLORS:
            self._add_swatch_btn(bg, ltr, fg, f"Highlight: {name}",
                                 lambda _, b=bg, f=fg: self.set_highlight(b, f))
        self.toolbar.addSeparator()

        tb("⌁", self.insert_link, "Ctrl+K", tip="Insert Link")
        self.toolbar.addSeparator()
        tb("A+", self.zoom_in,  "Ctrl++", tip="Zoom In")
        tb("A-", self.zoom_out, "Ctrl+-", tip="Zoom Out")

    def toggle_toolbar(self):
        self.toolbar.setVisible(not self.toolbar.isVisible())

    # ── Tabs ───────────────────────────────────────────────────────────────

    def new_tab(self, filepath=None):
        tab = NoteTab(self)
        tab.editor.textChanged.connect(lambda: self.on_text_changed(tab))
        tab.editor.cursorPositionChanged.connect(self.update_format_state)
        index = self.tabs.addTab(tab, tab.title())
        self.tabs.setCurrentIndex(index)
        if filepath:
            self._load_into(tab, filepath)
        tab.editor.setFocus()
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
            self.new_tab()

    def on_tab_change(self, _):
        self.update_format_state()

    def on_text_changed(self, tab):
        tab.modified = True
        idx = self.tabs.indexOf(tab)
        self.tabs.setTabText(idx, "• " + tab.title())

    # ── File ops ───────────────────────────────────────────────────────────

    def new_window(self):
        Pad().show()

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open", "",
            "Rich Text (*.html *.htm);;Plain Text (*.txt);;All Files (*)")
        if path:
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
                if path.lower().endswith((".html", ".htm")):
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

    # ── Format ─────────────────────────────────────────────────────────────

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
            luminance = 0.299 * r + 0.587 * g + 0.114 * b
            fg = "#000000" if luminance > 128 else "#ffffff"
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

    # ── Zoom ───────────────────────────────────────────────────────────────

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

    # ── Find ───────────────────────────────────────────────────────────────

    def find_replace(self):
        e = self.current_editor()
        if e:
            FindReplaceDialog(e, self).exec_()

    # ── State sync ─────────────────────────────────────────────────────────

    def update_format_state(self):
        e = self.current_editor()
        if not e:
            return
        self.act_bold.setChecked(e.fontWeight() == QFont.Bold)
        self.act_italic.setChecked(e.fontItalic())
        self.act_underline.setChecked(e.fontUnderline())

    # ── Close ──────────────────────────────────────────────────────────────

    def closeEvent(self, event):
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
