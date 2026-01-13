"""
AI File Sorter - Settings Dialog
Application preferences and settings.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QGroupBox, QCheckBox, QSpinBox
)
from PyQt6.QtCore import Qt

from data.config import config_manager


class SettingsDialog(QDialog):
    """Application settings dialog."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.config = config_manager.config
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Preferências")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Language
        lang_group = QGroupBox("Idioma")
        lang_layout = QHBoxLayout(lang_group)
        
        lang_layout.addWidget(QLabel("Idioma da interface:"))
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Português (Brasil)", "pt-BR")
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("Español", "es")
        self.lang_combo.addItem("Français", "fr")
        self.lang_combo.addItem("Deutsch", "de")
        self.lang_combo.addItem("Italiano", "it")
        self.lang_combo.addItem("Nederlands", "nl")
        self.lang_combo.addItem("Türkçe", "tr")
        lang_layout.addWidget(self.lang_combo, 1)
        
        layout.addWidget(lang_group)
        
        # Appearance
        appearance_group = QGroupBox("Aparência")
        appearance_layout = QVBoxLayout(appearance_group)
        
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Tema:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Escuro", "dark")
        self.theme_combo.addItem("Claro", "light")
        self.theme_combo.addItem("Sistema", "system")
        theme_layout.addWidget(self.theme_combo, 1)
        appearance_layout.addLayout(theme_layout)
        
        layout.addWidget(appearance_group)
        
        # File scanning
        scan_group = QGroupBox("Varredura de Arquivos")
        scan_layout = QVBoxLayout(scan_group)
        
        self.include_hidden = QCheckBox("Incluir arquivos ocultos")
        scan_layout.addWidget(self.include_hidden)
        
        self.recursive_scan = QCheckBox("Varrer subpastas recursivamente")
        self.recursive_scan.setChecked(True)
        scan_layout.addWidget(self.recursive_scan)
        
        layout.addWidget(scan_group)
        
        # Cache
        cache_group = QGroupBox("Cache")
        cache_layout = QVBoxLayout(cache_group)
        
        self.use_cache = QCheckBox("Usar cache de categorizações anteriores")
        self.use_cache.setChecked(True)
        cache_layout.addWidget(self.use_cache)
        
        clear_btn = QPushButton("Limpar Cache")
        clear_btn.clicked.connect(self._clear_cache)
        cache_layout.addWidget(clear_btn)
        
        layout.addWidget(cache_group)
        
        # Spacer
        layout.addStretch()
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.ok_btn = QPushButton("OK")
        self.ok_btn.clicked.connect(self._save_and_close)
        btn_layout.addWidget(self.ok_btn)
        
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
    
    def _load_settings(self):
        """Load current settings."""
        # Language
        index = self.lang_combo.findData(self.config.language)
        if index >= 0:
            self.lang_combo.setCurrentIndex(index)
        
        # Theme
        index = self.theme_combo.findData(self.config.theme)
        if index >= 0:
            self.theme_combo.setCurrentIndex(index)
    
    def _clear_cache(self):
        """Clear the categorization cache."""
        from data.database import Database
        from PyQt6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self, "Limpar Cache",
            "Limpar todo o cache de categorizações?\n"
            "Isso não afeta os arquivos organizados.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            db = Database(self.config.db_path)
            db.clear_cache()
            QMessageBox.information(
                self, "Cache",
                "Cache limpo com sucesso."
            )
    
    def _save_and_close(self):
        """Save settings and close."""
        config_manager.update(
            language=self.lang_combo.currentData(),
            theme=self.theme_combo.currentData()
        )
        self.accept()
