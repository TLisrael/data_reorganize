"""
AI File Sorter - Main Window
Primary application window with file selection and categorization controls.
"""

import os
from pathlib import Path
from typing import Optional, List
import logging

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QComboBox, QCheckBox,
    QRadioButton, QButtonGroup, QGroupBox, QFileDialog,
    QStatusBar, QMenuBar, QMenu, QMessageBox, QProgressBar,
    QFrame, QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSettings
from PyQt6.QtGui import QAction, QIcon, QDragEnterEvent, QDropEvent

from core.file_scanner import FileScanner, FileInfo
from core.categorization import CategorizationEngine, generate_destination_path
from core.file_operations import FileOperations, UndoManager
from data.config import config_manager
from data.database import Database
from llm.base import MockLLM

logger = logging.getLogger(__name__)


class AnalysisWorker(QThread):
    """Worker thread for file analysis."""
    progress = pyqtSignal(int, int)  # current, total
    finished = pyqtSignal(list)  # results
    error = pyqtSignal(str)
    
    def __init__(self, folder: str, scanner: FileScanner, 
                 engine: CategorizationEngine,
                 analyze_images: bool = False,
                 suggest_rename: bool = False):
        super().__init__()
        self.folder = folder
        self.scanner = scanner
        self.engine = engine
        self.analyze_images = analyze_images
        self.suggest_rename = suggest_rename
        self._cancelled = False
    
    def run(self):
        try:
            # Scan files
            files = self.scanner.scan(self.folder)
            
            if not files:
                self.finished.emit([])
                return
            
            # Categorize files
            results = self.engine.categorize_files(
                files,
                progress_callback=lambda c, t: self.progress.emit(c, t),
                analyze_images=self.analyze_images,
                suggest_rename=self.suggest_rename
            )
            
            self.finished.emit(results)
            
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            self.error.emit(str(e))
    
    def cancel(self):
        self._cancelled = True


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        self.config = config_manager.config
        self.db = Database(self.config.db_path)
        
        # Initialize components
        self.llm = MockLLM()  # Start with mock, can be changed
        self.scanner = FileScanner()
        self.engine = CategorizationEngine(llm=self.llm)
        self.file_ops = FileOperations(database=self.db)
        self.undo_manager = UndoManager(self.db)
        
        # Analysis results
        self.current_results = []
        self.worker: Optional[AnalysisWorker] = None
        
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("AI File Sorter")
        self.setMinimumSize(700, 500)
        self.setAcceptDrops(True)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # === Folder Selection ===
        folder_group = QGroupBox("Pasta de Origem")
        folder_layout = QHBoxLayout(folder_group)
        
        self.folder_input = QLineEdit()
        self.folder_input.setPlaceholderText("Arraste uma pasta aqui ou clique em Procurar...")
        self.folder_input.setReadOnly(True)
        folder_layout.addWidget(self.folder_input)
        
        self.browse_btn = QPushButton("Procurar...")
        self.browse_btn.clicked.connect(self._browse_folder)
        folder_layout.addWidget(self.browse_btn)
        
        layout.addWidget(folder_group)
        
        # === LLM Selection ===
        llm_group = QGroupBox("Modelo de IA")
        llm_layout = QHBoxLayout(llm_group)
        
        llm_layout.addWidget(QLabel("Modelo:"))
        self.llm_combo = QComboBox()
        self.llm_combo.addItem("Mock (Teste)", "mock")
        self.llm_combo.addItem("Ollama (Recomendado)", "ollama")
        self.llm_combo.addItem("LLM Local (GGUF)", "local")
        self.llm_combo.addItem("OpenAI (API)", "openai")
        self.llm_combo.addItem("Gemini (API)", "gemini")
        self.llm_combo.currentIndexChanged.connect(self._on_llm_changed)
        llm_layout.addWidget(self.llm_combo, 1)
        
        self.llm_config_btn = QPushButton("Configurar...")
        self.llm_config_btn.clicked.connect(self._configure_llm)
        llm_layout.addWidget(self.llm_config_btn)
        
        layout.addWidget(llm_group)
        
        # === Categorization Options ===
        cat_group = QGroupBox("Opções de Categorização")
        cat_layout = QVBoxLayout(cat_group)
        
        # Mode selection
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Modo:"))
        
        self.mode_group = QButtonGroup(self)
        self.refined_radio = QRadioButton("Mais Refinado")
        self.refined_radio.setToolTip("Modo flexível, categorias mais específicas")
        self.consistent_radio = QRadioButton("Mais Consistente")
        self.consistent_radio.setToolTip("Modo uniforme, mantém padrões da sessão")
        
        self.mode_group.addButton(self.refined_radio, 0)
        self.mode_group.addButton(self.consistent_radio, 1)
        self.refined_radio.setChecked(True)
        
        mode_layout.addWidget(self.refined_radio)
        mode_layout.addWidget(self.consistent_radio)
        mode_layout.addStretch()
        
        cat_layout.addLayout(mode_layout)
        
        # Whitelist option
        whitelist_layout = QHBoxLayout()
        self.use_whitelist_check = QCheckBox("Usar whitelist de categorias")
        self.use_whitelist_check.toggled.connect(self._on_whitelist_toggled)
        whitelist_layout.addWidget(self.use_whitelist_check)
        
        self.whitelist_combo = QComboBox()
        self.whitelist_combo.setEnabled(False)
        self._load_whitelists()
        whitelist_layout.addWidget(self.whitelist_combo, 1)
        
        self.manage_whitelists_btn = QPushButton("Gerenciar...")
        self.manage_whitelists_btn.clicked.connect(self._manage_whitelists)
        whitelist_layout.addWidget(self.manage_whitelists_btn)
        
        cat_layout.addLayout(whitelist_layout)
        
        layout.addWidget(cat_group)
        
        # === Image Analysis Options ===
        img_group = QGroupBox("Análise de Imagens")
        img_layout = QVBoxLayout(img_group)
        
        self.analyze_images_check = QCheckBox("Analisar conteúdo de imagens (pode ser lento)")
        self.analyze_images_check.toggled.connect(self._on_analyze_images_toggled)
        img_layout.addWidget(self.analyze_images_check)
        
        self.images_only_check = QCheckBox("Processar apenas imagens (ignorar outros arquivos)")
        self.images_only_check.toggled.connect(self._on_images_only_toggled)
        img_layout.addWidget(self.images_only_check)
        
        self.offer_rename_check = QCheckBox("Sugerir renomear imagens")
        self.offer_rename_check.setEnabled(False)
        img_layout.addWidget(self.offer_rename_check)
        
        self.skip_categorize_check = QCheckBox("Não categorizar imagens (apenas renomear)")
        self.skip_categorize_check.setEnabled(False)
        img_layout.addWidget(self.skip_categorize_check)
        
        layout.addWidget(img_group)
        
        # === Progress ===
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # === Action Buttons ===
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.analyze_btn = QPushButton("Analisar")
        self.analyze_btn.setMinimumWidth(120)
        self.analyze_btn.clicked.connect(self._start_analysis)
        self.analyze_btn.setEnabled(False)
        btn_layout.addWidget(self.analyze_btn)
        
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_analysis)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
        
        # Spacer
        layout.addStretch()
        
        # === Menu Bar ===
        self._create_menu()
        
        # === Status Bar ===
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Pronto")
    
    def _create_menu(self):
        """Create the application menu."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&Arquivo")
        
        open_action = QAction("&Abrir Pasta...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._browse_folder)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        undo_action = QAction("&Desfazer Última Execução", self)
        undo_action.setShortcut("Ctrl+Z")
        undo_action.triggered.connect(self._undo_last_run)
        file_menu.addAction(undo_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("&Sair", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Settings menu
        settings_menu = menubar.addMenu("&Configurações")
        
        llm_action = QAction("Selecionar &Modelo LLM...", self)
        llm_action.triggered.connect(self._configure_llm)
        settings_menu.addAction(llm_action)
        
        whitelist_action = QAction("Gerenciar &Whitelists...", self)
        whitelist_action.triggered.connect(self._manage_whitelists)
        settings_menu.addAction(whitelist_action)
        
        settings_menu.addSeparator()
        
        prefs_action = QAction("&Preferências...", self)
        prefs_action.triggered.connect(self._show_preferences)
        settings_menu.addAction(prefs_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("&Ferramentas")
        
        # Full workflow (recommended)
        workflow_action = QAction("🚀 &Workflow Completo...", self)
        workflow_action.setToolTip("Download + Análise + Organização automática")
        workflow_action.triggered.connect(self._launch_full_workflow)
        tools_menu.addAction(workflow_action)
        
        tools_menu.addSeparator()
        
        sharepoint_action = QAction("&Baixar do SharePoint...", self)
        sharepoint_action.setToolTip("Abre o downloader do SharePoint (PS1)")
        sharepoint_action.triggered.connect(self._launch_sharepoint_downloader)
        tools_menu.addAction(sharepoint_action)
        
        analysis_action = QAction("&Analisar Pasta (Tamanhos)...", self)
        analysis_action.setToolTip("Analisa tamanhos e caminhos longos")
        analysis_action.triggered.connect(self._launch_folder_analysis)
        tools_menu.addAction(analysis_action)
        
        # Help menu
        help_menu = menubar.addMenu("A&juda")
        
        about_action = QAction("&Sobre", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _load_settings(self):
        """Load saved settings."""
        settings = QSettings("AIFileSorter", "MainWindow")
        geometry = settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
        
        # Load LLM selection
        provider = self.config.llm_provider
        index = self.llm_combo.findData(provider)
        if index >= 0:
            self.llm_combo.setCurrentIndex(index)
        
        # Load mode
        if self.config.categorization_mode == "consistent":
            self.consistent_radio.setChecked(True)
        
        # Load image options
        self.analyze_images_check.setChecked(self.config.analyze_images)
        self.images_only_check.setChecked(self.config.images_only)
        self.offer_rename_check.setChecked(self.config.offer_rename)
        self.skip_categorize_check.setChecked(self.config.skip_categorize_images)
    
    def _save_settings(self):
        """Save current settings."""
        settings = QSettings("AIFileSorter", "MainWindow")
        settings.setValue("geometry", self.saveGeometry())
        
        # Save to config
        config_manager.update(
            llm_provider=self.llm_combo.currentData(),
            categorization_mode="consistent" if self.consistent_radio.isChecked() else "refined",
            analyze_images=self.analyze_images_check.isChecked(),
            images_only=self.images_only_check.isChecked(),
            offer_rename=self.offer_rename_check.isChecked(),
            skip_categorize_images=self.skip_categorize_check.isChecked()
        )
    
    def closeEvent(self, event):
        """Handle window close."""
        self._save_settings()
        super().closeEvent(event)
    
    def _load_whitelists(self):
        """Load whitelists into combo box."""
        self.whitelist_combo.clear()
        whitelists = self.db.get_whitelists()
        
        if not whitelists:
            self.db.create_default_whitelist()
            whitelists = self.db.get_whitelists()
        
        for wl in whitelists:
            self.whitelist_combo.addItem(wl['name'], wl['name'])
    
    # === Event Handlers ===
    
    def _browse_folder(self):
        """Open folder browser dialog."""
        folder = QFileDialog.getExistingDirectory(
            self, "Selecionar Pasta", "",
            QFileDialog.Option.ShowDirsOnly
        )
        if folder:
            self._set_folder(folder)
    
    def _set_folder(self, folder: str):
        """Set the selected folder."""
        self.folder_input.setText(folder)
        self.analyze_btn.setEnabled(True)
        config_manager.add_recent_folder(folder)
        self.status_bar.showMessage(f"Pasta selecionada: {folder}")
    
    def _on_llm_changed(self, index):
        """Handle LLM selection change."""
        provider = self.llm_combo.currentData()
        # Will be expanded to load actual LLM
        self.status_bar.showMessage(f"Modelo: {self.llm_combo.currentText()}")
    
    def _on_whitelist_toggled(self, checked):
        """Handle whitelist checkbox toggle."""
        self.whitelist_combo.setEnabled(checked)
    
    def _on_analyze_images_toggled(self, checked):
        """Handle analyze images checkbox toggle."""
        self.offer_rename_check.setEnabled(checked)
        self.skip_categorize_check.setEnabled(checked)
    
    def _on_images_only_toggled(self, checked):
        """Handle images only checkbox toggle."""
        # Disable categorization options when only processing images
        self.refined_radio.setEnabled(not checked)
        self.consistent_radio.setEnabled(not checked)
        self.use_whitelist_check.setEnabled(not checked)
        self.whitelist_combo.setEnabled(not checked and self.use_whitelist_check.isChecked())
    
    def _start_analysis(self):
        """Start file analysis."""
        folder = self.folder_input.text()
        if not folder or not Path(folder).exists():
            QMessageBox.warning(self, "Erro", "Por favor, selecione uma pasta válida.")
            return
        
        # Configure scanner
        self.scanner = FileScanner(
            images_only=self.images_only_check.isChecked()
        )
        
        # Configure engine
        mode = "consistent" if self.consistent_radio.isChecked() else "refined"
        whitelist = None
        if self.use_whitelist_check.isChecked():
            wl_name = self.whitelist_combo.currentData()
            wl = self.db.get_whitelist(wl_name)
            if wl:
                whitelist = wl['categories']
        
        self.engine = CategorizationEngine(
            llm=self.llm,
            mode=mode,
            whitelist=whitelist
        )
        
        # Start worker
        self.worker = AnalysisWorker(
            folder=folder,
            scanner=self.scanner,
            engine=self.engine,
            analyze_images=self.analyze_images_check.isChecked(),
            suggest_rename=self.offer_rename_check.isChecked()
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_analysis_finished)
        self.worker.error.connect(self._on_analysis_error)
        
        # UI state
        self.analyze_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_bar.showMessage("Analisando arquivos...")
        
        self.worker.start()
    
    def _cancel_analysis(self):
        """Cancel ongoing analysis."""
        if self.worker:
            self.worker.cancel()
            self.worker.wait()
        self._reset_ui()
        self.status_bar.showMessage("Análise cancelada")
    
    def _on_progress(self, current, total):
        """Update progress bar."""
        percent = int((current / total) * 100)
        self.progress_bar.setValue(percent)
        self.status_bar.showMessage(f"Analisando: {current}/{total} arquivos")
    
    def _on_analysis_finished(self, results):
        """Handle analysis completion."""
        self.current_results = results
        self._reset_ui()
        
        if not results:
            self.status_bar.showMessage("Nenhum arquivo encontrado")
            QMessageBox.information(self, "Análise", "Nenhum arquivo encontrado na pasta.")
            return
        
        self.status_bar.showMessage(f"Análise concluída: {len(results)} arquivos")
        
        # Open review dialog
        self._show_review_dialog(results)
    
    def _on_analysis_error(self, error):
        """Handle analysis error."""
        self._reset_ui()
        self.status_bar.showMessage("Erro na análise")
        QMessageBox.critical(self, "Erro", f"Erro durante a análise:\n{error}")
    
    def _reset_ui(self):
        """Reset UI to idle state."""
        self.analyze_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
    
    def _show_review_dialog(self, results):
        """Show the review dialog."""
        from .review_dialog import ReviewDialog
        
        dialog = ReviewDialog(results, self.file_ops, self)
        if dialog.exec():
            # Refresh if changes were made
            self.status_bar.showMessage("Arquivos organizados com sucesso!")
    
    def _configure_llm(self):
        """Open LLM configuration dialog."""
        from .llm_dialog import LLMDialog
        
        dialog = LLMDialog(self)
        if dialog.exec():
            # Update LLM based on selection
            llm_type = dialog.get_selected_type()
            self.status_bar.showMessage(f"Modelo configurado: {llm_type}")
    
    def _manage_whitelists(self):
        """Open whitelist management dialog."""
        from .whitelist_dialog import WhitelistDialog
        
        dialog = WhitelistDialog(self.db, self)
        dialog.exec()
        self._load_whitelists()
    
    def _show_preferences(self):
        """Show preferences dialog."""
        from .settings_dialog import SettingsDialog
        
        dialog = SettingsDialog(self)
        if dialog.exec():
            self.status_bar.showMessage("Configurações salvas")
    
    def _undo_last_run(self):
        """Undo the last sorting run."""
        if not self.undo_manager.can_undo():
            QMessageBox.information(
                self, "Desfazer", 
                "Não há operações para desfazer."
            )
            return
        
        info = self.undo_manager.get_last_run_info()
        reply = QMessageBox.question(
            self, "Desfazer",
            f"Desfazer {info['operation_count']} operações da última execução?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            success, failed = self.undo_manager.undo_last_run()
            QMessageBox.information(
                self, "Desfazer",
                f"Operações desfeitas: {success}\nFalhas: {failed}"
            )
    
    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self, "Sobre AI File Sorter",
            "<h3>AI File Sorter</h3>"
            "<p>Versão 1.0.0 (MVP)</p>"
            "<p>Organizador de arquivos inteligente com IA local.</p>"
            "<p>Utiliza LLMs locais (LLaMa, Mistral) para categorizar "
            "arquivos e sugerir nomes melhores para imagens.</p>"
            "<hr>"
            "<p><b>Privacidade em primeiro lugar:</b> Todos os dados "
            "são processados localmente. Nenhum arquivo é enviado "
            "para a internet.</p>"
        )
    
    def _launch_sharepoint_downloader(self):
        """Launch the SharePoint downloader PowerShell script."""
        import subprocess
        from pathlib import Path
        
        # Find the script path
        script_dir = Path(__file__).parent.parent / "scripts"
        script_path = script_dir / "sharepoint_downloader.ps1"
        
        if not script_path.exists():
            QMessageBox.critical(
                self, "Erro",
                f"Script não encontrado:\n{script_path}"
            )
            return
        
        try:
            # Launch PowerShell with the script in a new window
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoExit",
                    "-ExecutionPolicy", "Bypass",
                    "-File", str(script_path)
                ],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            
            self.status_bar.showMessage("SharePoint Downloader iniciado em nova janela")
            
        except Exception as e:
            QMessageBox.critical(
                self, "Erro",
                f"Erro ao iniciar o script:\n{e}"
            )
    
    def _launch_folder_analysis(self):
        """Launch the folder analysis PowerShell script."""
        import subprocess
        from pathlib import Path
        
        script_dir = Path(__file__).parent.parent / "scripts"
        script_path = script_dir / "folder_analysis.ps1"
        
        if not script_path.exists():
            QMessageBox.critical(
                self, "Erro",
                f"Script não encontrado:\n{script_path}"
            )
            return
        
        try:
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoExit",
                    "-ExecutionPolicy", "Bypass",
                    "-File", str(script_path),
                    "-Mode", "Local",
                    "-CheckLongPaths"
                ],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            
            self.status_bar.showMessage("Análise de pastas iniciada em nova janela")
            
        except Exception as e:
            QMessageBox.critical(
                self, "Erro",
                f"Erro ao iniciar o script:\n{e}"
            )
    
    def _launch_full_workflow(self):
        """Launch the full workflow (Download + Analysis + Organization)."""
        import subprocess
        from pathlib import Path
        
        script_dir = Path(__file__).parent.parent / "scripts"
        script_path = script_dir / "full_workflow.ps1"
        
        if not script_path.exists():
            QMessageBox.critical(
                self, "Erro",
                f"Script não encontrado:\n{script_path}"
            )
            return
        
        # Confirm
        reply = QMessageBox.question(
            self, "Workflow Completo",
            "Iniciar workflow automatizado?\n\n"
            "1. Download do SharePoint\n"
            "2. Análise de Tamanhos\n"
            "3. Organização Automática\n\n"
            "O processo será executado em uma nova janela.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoExit",
                    "-ExecutionPolicy", "Bypass",
                    "-File", str(script_path),
                    "-ConfigPath", str(config_manager.config_path)
                ],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
            
            self.status_bar.showMessage("Workflow completo iniciado em nova janela")
            
        except Exception as e:
            QMessageBox.critical(
                self, "Erro",
                f"Erro ao iniciar o script:\n{e}"
            )
    
    # === Drag and Drop ===
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop event."""
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if Path(path).is_dir():
                self._set_folder(path)
