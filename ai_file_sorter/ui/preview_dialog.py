"""
AI File Sorter - Preview Dialog
Shows preview of file movements before applying.
"""

from pathlib import Path
from typing import List

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTreeWidget, QTreeWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QColor


class PreviewDialog(QDialog):
    """Dialog showing preview of file organization."""
    
    def __init__(self, operations: List[dict], parent=None):
        super().__init__(parent)
        
        self.operations = operations
        self._init_ui()
        self._populate_tree()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Visualização da Organização")
        self.setMinimumSize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel(f"<b>{len(self.operations)}</b> arquivos serão organizados:")
        layout.addWidget(header)
        
        # Tree view
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Estrutura de Pastas / Arquivo"])
        self.tree.setColumnCount(1)
        
        header = self.tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        
        layout.addWidget(self.tree)
        
        # Legend
        legend_layout = QHBoxLayout()
        legend_layout.addWidget(QLabel("📁 Nova pasta"))
        legend_layout.addWidget(QLabel("📄 Arquivo movido"))
        legend_layout.addWidget(QLabel("✏️ Renomeado"))
        legend_layout.addStretch()
        layout.addLayout(legend_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.close_btn = QPushButton("Fechar")
        self.close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.close_btn)
        
        layout.addLayout(btn_layout)
    
    def _populate_tree(self):
        """Build the tree structure from operations."""
        # Build folder structure
        structure = {}
        
        for op in self.operations:
            dest = Path(op['destination'])
            source = Path(op['source'])
            
            # Get relative parts for tree
            parts = dest.parts
            current = structure
            
            for i, part in enumerate(parts[:-1]):  # All but filename
                if part not in current:
                    current[part] = {'_is_folder': True, '_children': {}}
                current = current[part]['_children']
            
            # Add file
            filename = dest.name
            original = source.name
            is_renamed = filename != original
            
            current[filename] = {
                '_is_folder': False,
                '_original': original,
                '_renamed': is_renamed,
                '_source': str(source)
            }
        
        # Build tree items
        self._build_tree_items(structure, None)
        
        # Expand first two levels
        self.tree.expandToDepth(1)
    
    def _build_tree_items(self, structure: dict, parent):
        """Recursively build tree items."""
        for name, data in sorted(structure.items()):
            if name.startswith('_'):
                continue
            
            if parent:
                item = QTreeWidgetItem(parent)
            else:
                item = QTreeWidgetItem(self.tree)
            
            if data.get('_is_folder'):
                item.setText(0, f"📁 {name}")
                item.setForeground(0, QColor(0, 100, 200))
                self._build_tree_items(data['_children'], item)
            else:
                if data.get('_renamed'):
                    item.setText(0, f"✏️ {data['_original']} → {name}")
                    item.setForeground(0, QColor(150, 100, 0))
                else:
                    item.setText(0, f"📄 {name}")
                
                item.setToolTip(0, f"Origem: {data['_source']}")
