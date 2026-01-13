"""
AI File Sorter - Whitelist Management Dialog
Dialog for creating and managing category whitelists.
"""

from typing import List, Optional
import logging

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QLineEdit, QTextEdit,
    QGroupBox, QMessageBox, QInputDialog, QSplitter
)
from PyQt6.QtCore import Qt

from data.database import Database

logger = logging.getLogger(__name__)


class WhitelistDialog(QDialog):
    """Dialog for managing category whitelists."""
    
    def __init__(self, database: Database, parent=None):
        super().__init__(parent)
        
        self.db = database
        self.current_whitelist: Optional[str] = None
        
        self._init_ui()
        self._load_whitelists()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Gerenciar Whitelists de Categorias")
        self.setMinimumSize(600, 450)
        
        layout = QVBoxLayout(self)
        
        # Info
        info = QLabel(
            "Whitelists limitam as categorias que o modelo pode sugerir.\n"
            "Mantenha cada lista com 15-20 categorias para melhores resultados."
        )
        info.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(info)
        
        # Splitter for lists
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left: Whitelist list
        left_widget = QGroupBox("Whitelists")
        left_layout = QVBoxLayout(left_widget)
        
        self.whitelist_list = QListWidget()
        self.whitelist_list.currentItemChanged.connect(self._on_whitelist_selected)
        left_layout.addWidget(self.whitelist_list)
        
        # Whitelist buttons
        wl_btn_layout = QHBoxLayout()
        
        self.add_wl_btn = QPushButton("Nova")
        self.add_wl_btn.clicked.connect(self._add_whitelist)
        wl_btn_layout.addWidget(self.add_wl_btn)
        
        self.rename_wl_btn = QPushButton("Renomear")
        self.rename_wl_btn.clicked.connect(self._rename_whitelist)
        self.rename_wl_btn.setEnabled(False)
        wl_btn_layout.addWidget(self.rename_wl_btn)
        
        self.delete_wl_btn = QPushButton("Excluir")
        self.delete_wl_btn.clicked.connect(self._delete_whitelist)
        self.delete_wl_btn.setEnabled(False)
        wl_btn_layout.addWidget(self.delete_wl_btn)
        
        left_layout.addLayout(wl_btn_layout)
        splitter.addWidget(left_widget)
        
        # Right: Categories
        right_widget = QGroupBox("Categorias")
        right_layout = QVBoxLayout(right_widget)
        
        self.categories_edit = QTextEdit()
        self.categories_edit.setPlaceholderText(
            "Uma categoria por linha.\n"
            "Exemplo:\n"
            "Documentos\n"
            "Imagens\n"
            "Vídeos"
        )
        self.categories_edit.setEnabled(False)
        right_layout.addWidget(self.categories_edit)
        
        # Category count
        self.count_label = QLabel("0 categorias")
        self.count_label.setStyleSheet("color: gray;")
        right_layout.addWidget(self.count_label)
        
        # Save button
        self.save_btn = QPushButton("Salvar Alterações")
        self.save_btn.clicked.connect(self._save_categories)
        self.save_btn.setEnabled(False)
        right_layout.addWidget(self.save_btn)
        
        splitter.addWidget(right_widget)
        splitter.setSizes([200, 400])
        
        layout.addWidget(splitter)
        
        # Close button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
        
        # Connect text change
        self.categories_edit.textChanged.connect(self._on_categories_changed)
    
    def _load_whitelists(self):
        """Load whitelists from database."""
        self.whitelist_list.clear()
        
        whitelists = self.db.get_whitelists()
        
        for wl in whitelists:
            item = QListWidgetItem(wl['name'])
            item.setData(Qt.ItemDataRole.UserRole, wl['name'])
            self.whitelist_list.addItem(item)
    
    def _on_whitelist_selected(self, current, previous):
        """Handle whitelist selection."""
        if current is None:
            self.current_whitelist = None
            self.categories_edit.clear()
            self.categories_edit.setEnabled(False)
            self.rename_wl_btn.setEnabled(False)
            self.delete_wl_btn.setEnabled(False)
            self.save_btn.setEnabled(False)
            return
        
        name = current.data(Qt.ItemDataRole.UserRole)
        self.current_whitelist = name
        
        wl = self.db.get_whitelist(name)
        if wl:
            categories = wl.get('categories', [])
            self.categories_edit.setPlainText('\n'.join(categories))
        
        self.categories_edit.setEnabled(True)
        self.rename_wl_btn.setEnabled(True)
        self.delete_wl_btn.setEnabled(True)
        self.save_btn.setEnabled(True)
    
    def _on_categories_changed(self):
        """Update category count."""
        text = self.categories_edit.toPlainText()
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        count = len(lines)
        
        color = "gray"
        if count > 20:
            color = "orange"
        elif count > 30:
            color = "red"
        
        self.count_label.setText(f"{count} categorias")
        self.count_label.setStyleSheet(f"color: {color};")
    
    def _add_whitelist(self):
        """Add a new whitelist."""
        name, ok = QInputDialog.getText(
            self, "Nova Whitelist",
            "Nome da whitelist:"
        )
        
        if ok and name:
            # Check if exists
            if self.db.get_whitelist(name):
                QMessageBox.warning(
                    self, "Erro",
                    f"Uma whitelist com o nome '{name}' já existe."
                )
                return
            
            # Create with default categories
            self.db.save_whitelist(name, [
                "Documentos",
                "Imagens",
                "Vídeos",
                "Outros"
            ])
            
            self._load_whitelists()
            
            # Select the new one
            for i in range(self.whitelist_list.count()):
                item = self.whitelist_list.item(i)
                if item.data(Qt.ItemDataRole.UserRole) == name:
                    self.whitelist_list.setCurrentItem(item)
                    break
    
    def _rename_whitelist(self):
        """Rename current whitelist."""
        if not self.current_whitelist:
            return
        
        new_name, ok = QInputDialog.getText(
            self, "Renomear Whitelist",
            "Novo nome:",
            text=self.current_whitelist
        )
        
        if ok and new_name and new_name != self.current_whitelist:
            # Check if exists
            if self.db.get_whitelist(new_name):
                QMessageBox.warning(
                    self, "Erro",
                    f"Uma whitelist com o nome '{new_name}' já existe."
                )
                return
            
            # Get current categories
            wl = self.db.get_whitelist(self.current_whitelist)
            categories = wl.get('categories', []) if wl else []
            
            # Delete old, create new
            self.db.delete_whitelist(self.current_whitelist)
            self.db.save_whitelist(new_name, categories)
            
            self.current_whitelist = new_name
            self._load_whitelists()
    
    def _delete_whitelist(self):
        """Delete current whitelist."""
        if not self.current_whitelist:
            return
        
        reply = QMessageBox.question(
            self, "Excluir Whitelist",
            f"Excluir a whitelist '{self.current_whitelist}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_whitelist(self.current_whitelist)
            self.current_whitelist = None
            self._load_whitelists()
    
    def _save_categories(self):
        """Save categories to current whitelist."""
        if not self.current_whitelist:
            return
        
        text = self.categories_edit.toPlainText()
        categories = [l.strip() for l in text.split('\n') if l.strip()]
        
        if not categories:
            QMessageBox.warning(
                self, "Erro",
                "A whitelist deve ter pelo menos uma categoria."
            )
            return
        
        self.db.save_whitelist(self.current_whitelist, categories)
        
        QMessageBox.information(
            self, "Salvo",
            f"Whitelist '{self.current_whitelist}' salva com {len(categories)} categorias."
        )
