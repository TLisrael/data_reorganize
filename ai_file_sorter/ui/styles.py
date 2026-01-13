"""
AI File Sorter - UI Styles
Qt stylesheets for the application.
"""


def get_stylesheet() -> str:
    """Get the application stylesheet."""
    return """
    /* Main Window */
    QMainWindow {
        background-color: #1e1e2e;
    }
    
    /* General Widgets */
    QWidget {
        background-color: #1e1e2e;
        color: #cdd6f4;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 10pt;
    }
    
    /* Group Boxes */
    QGroupBox {
        border: 1px solid #45475a;
        border-radius: 8px;
        margin-top: 12px;
        padding: 10px;
        font-weight: bold;
    }
    
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 8px;
        color: #89b4fa;
    }
    
    /* Buttons */
    QPushButton {
        background-color: #45475a;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        color: #cdd6f4;
        font-weight: bold;
    }
    
    QPushButton:hover {
        background-color: #585b70;
    }
    
    QPushButton:pressed {
        background-color: #313244;
    }
    
    QPushButton:disabled {
        background-color: #313244;
        color: #6c7086;
    }
    
    QPushButton:default {
        background-color: #89b4fa;
        color: #1e1e2e;
    }
    
    QPushButton:default:hover {
        background-color: #b4befe;
    }
    
    /* Line Edits */
    QLineEdit {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
        padding: 8px;
        color: #cdd6f4;
    }
    
    QLineEdit:focus {
        border: 1px solid #89b4fa;
    }
    
    QLineEdit:disabled {
        background-color: #1e1e2e;
        color: #6c7086;
    }
    
    /* Combo Boxes */
    QComboBox {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
        padding: 6px 12px;
        color: #cdd6f4;
    }
    
    QComboBox:hover {
        border: 1px solid #585b70;
    }
    
    QComboBox::drop-down {
        border: none;
        width: 24px;
    }
    
    QComboBox QAbstractItemView {
        background-color: #313244;
        border: 1px solid #45475a;
        selection-background-color: #45475a;
    }
    
    /* Radio Buttons & Checkboxes */
    QRadioButton, QCheckBox {
        spacing: 8px;
        color: #cdd6f4;
    }
    
    QRadioButton::indicator, QCheckBox::indicator {
        width: 18px;
        height: 18px;
        border-radius: 4px;
        border: 2px solid #45475a;
        background-color: #313244;
    }
    
    QRadioButton::indicator:checked, QCheckBox::indicator:checked {
        background-color: #89b4fa;
        border-color: #89b4fa;
    }
    
    QRadioButton::indicator {
        border-radius: 9px;
    }
    
    /* Progress Bar */
    QProgressBar {
        border: none;
        border-radius: 6px;
        background-color: #313244;
        height: 12px;
        text-align: center;
    }
    
    QProgressBar::chunk {
        border-radius: 6px;
        background-color: #89b4fa;
    }
    
    /* Tables */
    QTableWidget {
        background-color: #1e1e2e;
        border: 1px solid #45475a;
        border-radius: 6px;
        gridline-color: #313244;
    }
    
    QTableWidget::item {
        padding: 6px;
        border-bottom: 1px solid #313244;
    }
    
    QTableWidget::item:selected {
        background-color: #45475a;
    }
    
    QHeaderView::section {
        background-color: #313244;
        color: #89b4fa;
        padding: 8px;
        border: none;
        border-right: 1px solid #45475a;
        font-weight: bold;
    }
    
    /* List Widget */
    QListWidget {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
        padding: 4px;
    }
    
    QListWidget::item {
        padding: 8px;
        border-radius: 4px;
    }
    
    QListWidget::item:selected {
        background-color: #45475a;
    }
    
    QListWidget::item:hover {
        background-color: #3b3d50;
    }
    
    /* Tree Widget */
    QTreeWidget {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
    }
    
    QTreeWidget::item {
        padding: 4px;
    }
    
    QTreeWidget::item:selected {
        background-color: #45475a;
    }
    
    /* Text Edit */
    QTextEdit {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
        padding: 8px;
        color: #cdd6f4;
    }
    
    QTextEdit:focus {
        border: 1px solid #89b4fa;
    }
    
    /* Tab Widget */
    QTabWidget::pane {
        border: 1px solid #45475a;
        border-radius: 6px;
        background-color: #1e1e2e;
    }
    
    QTabBar::tab {
        background-color: #313244;
        border: none;
        padding: 10px 20px;
        margin-right: 2px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
    }
    
    QTabBar::tab:selected {
        background-color: #45475a;
        color: #89b4fa;
    }
    
    QTabBar::tab:hover:!selected {
        background-color: #3b3d50;
    }
    
    /* Status Bar */
    QStatusBar {
        background-color: #181825;
        color: #6c7086;
        border-top: 1px solid #313244;
    }
    
    /* Menu Bar */
    QMenuBar {
        background-color: #181825;
        color: #cdd6f4;
        border-bottom: 1px solid #313244;
    }
    
    QMenuBar::item {
        padding: 6px 12px;
    }
    
    QMenuBar::item:selected {
        background-color: #313244;
    }
    
    QMenu {
        background-color: #313244;
        border: 1px solid #45475a;
        border-radius: 6px;
        padding: 4px;
    }
    
    QMenu::item {
        padding: 8px 24px;
        border-radius: 4px;
    }
    
    QMenu::item:selected {
        background-color: #45475a;
    }
    
    QMenu::separator {
        height: 1px;
        background-color: #45475a;
        margin: 4px 8px;
    }
    
    /* Scrollbars */
    QScrollBar:vertical {
        background-color: #1e1e2e;
        width: 12px;
        border-radius: 6px;
    }
    
    QScrollBar::handle:vertical {
        background-color: #45475a;
        border-radius: 6px;
        min-height: 30px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: #585b70;
    }
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0;
    }
    
    QScrollBar:horizontal {
        background-color: #1e1e2e;
        height: 12px;
        border-radius: 6px;
    }
    
    QScrollBar::handle:horizontal {
        background-color: #45475a;
        border-radius: 6px;
        min-width: 30px;
    }
    
    QScrollBar::handle:horizontal:hover {
        background-color: #585b70;
    }
    
    /* Dialogs */
    QDialog {
        background-color: #1e1e2e;
    }
    
    /* Splitter */
    QSplitter::handle {
        background-color: #45475a;
    }
    
    QSplitter::handle:horizontal {
        width: 2px;
    }
    
    QSplitter::handle:vertical {
        height: 2px;
    }
    
    /* Tooltips */
    QToolTip {
        background-color: #313244;
        color: #cdd6f4;
        border: 1px solid #45475a;
        border-radius: 4px;
        padding: 4px;
    }
    
    /* Message Box */
    QMessageBox {
        background-color: #1e1e2e;
    }
    
    QMessageBox QLabel {
        color: #cdd6f4;
    }
    """


def get_light_stylesheet() -> str:
    """Get the light theme stylesheet."""
    return """
    QWidget {
        background-color: #eff1f5;
        color: #4c4f69;
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 10pt;
    }
    
    QGroupBox {
        border: 1px solid #bcc0cc;
        border-radius: 8px;
        margin-top: 12px;
        padding: 10px;
        font-weight: bold;
    }
    
    QGroupBox::title {
        color: #1e66f5;
    }
    
    QPushButton {
        background-color: #ccd0da;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        color: #4c4f69;
        font-weight: bold;
    }
    
    QPushButton:hover {
        background-color: #bcc0cc;
    }
    
    QPushButton:default {
        background-color: #1e66f5;
        color: white;
    }
    
    QLineEdit, QComboBox, QListWidget, QTextEdit, QTreeWidget {
        background-color: #e6e9ef;
        border: 1px solid #bcc0cc;
        border-radius: 6px;
        padding: 8px;
    }
    
    QTableWidget {
        background-color: #eff1f5;
        border: 1px solid #bcc0cc;
        gridline-color: #ccd0da;
    }
    
    QHeaderView::section {
        background-color: #e6e9ef;
        color: #1e66f5;
    }
    """
