"""
AI File Sorter - Review Dialog
Dialog for reviewing and adjusting categorization results before applying.
"""

from pathlib import Path
from typing import List, Optional
import logging

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QLineEdit, QCheckBox, QMessageBox, QProgressDialog,
    QAbstractItemView, QGroupBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor

from core.categorization import CategorizationResult, generate_destination_path
from core.file_operations import FileOperations
from core.taxonomy import get_all_categories, get_subcategories

logger = logging.getLogger(__name__)


class SortWorker(QThread):
    """Worker thread for file sorting."""
    progress = pyqtSignal(int, int, str)  # current, total, filename
    finished = pyqtSignal(dict)  # summary
    error = pyqtSignal(str)
    
    def __init__(self, operations: List[dict], file_ops: FileOperations,
                 base_folder: str, dry_run: bool = False):
        super().__init__()
        self.operations = operations
        self.file_ops = file_ops
        self.base_folder = base_folder
        self.dry_run = dry_run
    
    def run(self):
        try:
            self.file_ops.start_run()
            total = len(self.operations)
            
            for i, op in enumerate(self.operations):
                source = op['source']
                dest = op['destination']
                
                self.progress.emit(i + 1, total, Path(source).name)
                
                result = self.file_ops.move_file(source, dest, self.dry_run)
                
                if not result.success and not self.dry_run:
                    logger.warning(f"Failed to move {source}: {result.error}")
            
            summary = self.file_ops.get_run_summary()
            self.finished.emit(summary)
            
        except Exception as e:
            logger.error(f"Sort error: {e}")
            self.error.emit(str(e))


class ReviewDialog(QDialog):
    """Dialog for reviewing categorization results."""
    
    def __init__(self, results: List[CategorizationResult], 
                 file_ops: FileOperations,
                 parent=None):
        super().__init__(parent)
        
        self.results = results
        self.file_ops = file_ops
        self.base_folder = str(Path(results[0].file_info.path).parent) if results else ""
        
        self._init_ui()
        self._populate_table()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Revisar Categorização")
        self.setMinimumSize(900, 600)
        
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel(f"<b>{len(self.results)}</b> arquivos para revisar")
        layout.addWidget(header)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Arquivo", "Extensão", "Categoria", "Subcategoria", 
            "Nome Sugerido", "Selecionar"
        ])
        
        # Configure table
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(True)
        
        layout.addWidget(self.table)
        
        # Destination folder selection
        dest_group = QGroupBox("Pasta de Destino")
        dest_layout = QHBoxLayout(dest_group)
        
        dest_layout.addWidget(QLabel("Organizar em:"))
        self.dest_input = QLineEdit(self.base_folder)
        dest_layout.addWidget(self.dest_input, 1)
        
        self.browse_btn = QPushButton("Procurar...")
        self.browse_btn.clicked.connect(self._browse_destination)
        dest_layout.addWidget(self.browse_btn)
        
        layout.addWidget(dest_group)
        
        # Options
        options_layout = QHBoxLayout()
        
        self.use_subcategory = QCheckBox("Criar subpastas para subcategorias")
        self.use_subcategory.setChecked(True)
        options_layout.addWidget(self.use_subcategory)
        
        self.apply_rename = QCheckBox("Aplicar nomes sugeridos")
        self.apply_rename.setChecked(True)
        options_layout.addWidget(self.apply_rename)
        
        options_layout.addStretch()
        
        self.dry_run_check = QCheckBox("Apenas visualizar (não mover arquivos)")
        options_layout.addWidget(self.dry_run_check)
        
        layout.addLayout(options_layout)
        
        # Selection buttons
        sel_layout = QHBoxLayout()
        
        self.select_all_btn = QPushButton("Selecionar Todos")
        self.select_all_btn.clicked.connect(self._select_all)
        sel_layout.addWidget(self.select_all_btn)
        
        self.deselect_all_btn = QPushButton("Desmarcar Todos")
        self.deselect_all_btn.clicked.connect(self._deselect_all)
        sel_layout.addWidget(self.deselect_all_btn)
        
        sel_layout.addStretch()
        
        layout.addLayout(sel_layout)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.preview_btn = QPushButton("Visualizar")
        self.preview_btn.clicked.connect(self._preview_sort)
        btn_layout.addWidget(self.preview_btn)
        
        self.apply_btn = QPushButton("Aplicar")
        self.apply_btn.setDefault(True)
        self.apply_btn.clicked.connect(self._apply_sort)
        btn_layout.addWidget(self.apply_btn)
        
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
    
    def _populate_table(self):
        """Populate the table with results."""
        self.table.setRowCount(len(self.results))
        
        categories = get_all_categories()
        
        for row, result in enumerate(self.results):
            file_info = result.file_info
            
            # Filename
            name_item = QTableWidgetItem(file_info.name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            name_item.setData(Qt.ItemDataRole.UserRole, file_info.path)
            self.table.setItem(row, 0, name_item)
            
            # Extension
            ext_item = QTableWidgetItem(file_info.extension)
            ext_item.setFlags(ext_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 1, ext_item)
            
            # Category combo
            cat_combo = QComboBox()
            cat_combo.addItems(categories)
            if result.category in categories:
                cat_combo.setCurrentText(result.category)
            cat_combo.currentTextChanged.connect(
                lambda text, r=row: self._on_category_changed(r, text)
            )
            self.table.setCellWidget(row, 2, cat_combo)
            
            # Subcategory combo
            subcat_combo = QComboBox()
            subcats = get_subcategories(result.category)
            subcat_combo.addItems(subcats)
            if result.subcategory in subcats:
                subcat_combo.setCurrentText(result.subcategory)
            self.table.setCellWidget(row, 3, subcat_combo)
            
            # Suggested name (editable)
            suggested = result.suggested_name or ""
            name_edit = QLineEdit(suggested)
            name_edit.setPlaceholderText("(manter nome original)")
            self.table.setCellWidget(row, 4, name_edit)
            
            # Checkbox
            check = QCheckBox()
            check.setChecked(True)
            self.table.setCellWidget(row, 5, check)
            
            # Color code by confidence
            if result.confidence < 0.5:
                for col in range(2):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(QColor(255, 230, 230))
    
    def _on_category_changed(self, row: int, category: str):
        """Update subcategories when category changes."""
        subcat_combo = self.table.cellWidget(row, 3)
        if subcat_combo:
            subcat_combo.clear()
            subcat_combo.addItems(get_subcategories(category))
    
    def _browse_destination(self):
        """Browse for destination folder."""
        from PyQt6.QtWidgets import QFileDialog
        
        folder = QFileDialog.getExistingDirectory(
            self, "Selecionar Pasta de Destino",
            self.dest_input.text()
        )
        if folder:
            self.dest_input.setText(folder)
    
    def _select_all(self):
        """Select all files."""
        for row in range(self.table.rowCount()):
            check = self.table.cellWidget(row, 5)
            if check:
                check.setChecked(True)
    
    def _deselect_all(self):
        """Deselect all files."""
        for row in range(self.table.rowCount()):
            check = self.table.cellWidget(row, 5)
            if check:
                check.setChecked(False)
    
    def _get_selected_operations(self) -> List[dict]:
        """Get list of operations for selected files."""
        operations = []
        base = self.dest_input.text()
        use_subcat = self.use_subcategory.isChecked()
        apply_rename = self.apply_rename.isChecked()
        
        for row in range(self.table.rowCount()):
            check = self.table.cellWidget(row, 5)
            if not check or not check.isChecked():
                continue
            
            # Get values from table
            source = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            ext = self.table.item(row, 1).text()
            
            cat_combo = self.table.cellWidget(row, 2)
            category = cat_combo.currentText() if cat_combo else "Outros"
            
            subcat_combo = self.table.cellWidget(row, 3)
            subcategory = subcat_combo.currentText() if subcat_combo else ""
            
            name_edit = self.table.cellWidget(row, 4)
            suggested_name = name_edit.text() if name_edit else ""
            
            # Build destination path
            dest_folder = Path(base) / category
            if use_subcat and subcategory:
                dest_folder = dest_folder / subcategory
            
            # Determine filename
            if apply_rename and suggested_name:
                filename = suggested_name
                if not filename.lower().endswith(ext.lower()):
                    filename += ext
            else:
                filename = Path(source).name
            
            dest = str(dest_folder / filename)
            
            operations.append({
                'source': source,
                'destination': dest,
                'category': category,
                'subcategory': subcategory
            })
        
        return operations
    
    def _preview_sort(self):
        """Preview the sorting without making changes."""
        operations = self._get_selected_operations()
        
        if not operations:
            QMessageBox.information(
                self, "Visualização",
                "Nenhum arquivo selecionado."
            )
            return
        
        # Show preview dialog
        from .preview_dialog import PreviewDialog
        
        dialog = PreviewDialog(operations, self)
        dialog.exec()
    
    def _apply_sort(self):
        """Apply the sorting."""
        operations = self._get_selected_operations()
        
        if not operations:
            QMessageBox.information(
                self, "Organizar",
                "Nenhum arquivo selecionado."
            )
            return
        
        dry_run = self.dry_run_check.isChecked()
        
        # Confirmation
        msg = f"{'[SIMULAÇÃO] ' if dry_run else ''}Mover {len(operations)} arquivos?"
        reply = QMessageBox.question(
            self, "Confirmar",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Create progress dialog
        progress = QProgressDialog(
            "Organizando arquivos...", "Cancelar",
            0, len(operations), self
        )
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setAutoClose(True)
        
        # Run worker
        self.worker = SortWorker(
            operations, self.file_ops, 
            self.dest_input.text(), dry_run
        )
        
        def on_progress(current, total, filename):
            progress.setValue(current)
            progress.setLabelText(f"Movendo: {filename}")
        
        def on_finished(summary):
            progress.close()
            
            if dry_run:
                QMessageBox.information(
                    self, "Simulação Concluída",
                    f"Simulação: {summary['successful']} arquivos seriam movidos.\n"
                    f"Falhas: {summary['failed']}"
                )
            else:
                QMessageBox.information(
                    self, "Concluído",
                    f"Arquivos movidos: {summary['successful']}\n"
                    f"Falhas: {summary['failed']}"
                )
                self.accept()
        
        def on_error(error):
            progress.close()
            QMessageBox.critical(self, "Erro", f"Erro ao organizar:\n{error}")
        
        self.worker.progress.connect(on_progress)
        self.worker.finished.connect(on_finished)
        self.worker.error.connect(on_error)
        
        self.worker.start()
