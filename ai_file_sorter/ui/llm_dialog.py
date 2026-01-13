"""
AI File Sorter - LLM Selection Dialog
Dialog for selecting and configuring LLM models.
"""

from pathlib import Path
from typing import Optional
import logging

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QGroupBox, QLineEdit,
    QTabWidget, QWidget, QProgressBar, QMessageBox,
    QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from data.config import config_manager, Config
from llm.local_llm import LocalLLM, LLAMA_AVAILABLE

logger = logging.getLogger(__name__)


class DownloadWorker(QThread):
    """Worker thread for downloading models."""
    progress = pyqtSignal(int)  # percentage
    finished = pyqtSignal(str)  # saved path
    error = pyqtSignal(str)
    
    def __init__(self, url: str, dest_path: str):
        super().__init__()
        self.url = url
        self.dest_path = dest_path
    
    def run(self):
        try:
            import urllib.request
            
            def report_progress(block_num, block_size, total_size):
                if total_size > 0:
                    percent = int((block_num * block_size / total_size) * 100)
                    self.progress.emit(min(percent, 100))
            
            urllib.request.urlretrieve(
                self.url, self.dest_path, 
                reporthook=report_progress
            )
            
            self.finished.emit(self.dest_path)
            
        except Exception as e:
            self.error.emit(str(e))
            if Path(self.dest_path).exists():
                Path(self.dest_path).unlink()


class LLMDialog(QDialog):
    """Dialog for LLM selection and configuration."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.config = config_manager.config
        self.models_dir = config_manager.get_models_dir()
        self.selected_type = "mock"
        
        self._init_ui()
        self._load_models()
    
    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Configurar Modelo de IA")
        self.setMinimumSize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Tabs for different model types
        self.tabs = QTabWidget()
        
        # Ollama tab (first - easiest option)
        ollama_tab = self._create_ollama_tab()
        self.tabs.addTab(ollama_tab, "Ollama (Recomendado)")
        
        # Local LLM tab
        local_tab = self._create_local_tab()
        self.tabs.addTab(local_tab, "LLM Local (GGUF)")
        
        # LLaVA tab
        llava_tab = self._create_llava_tab()
        self.tabs.addTab(llava_tab, "LLaVA (Imagens)")
        
        # OpenAI tab
        openai_tab = self._create_openai_tab()
        self.tabs.addTab(openai_tab, "OpenAI")
        
        # Gemini tab
        gemini_tab = self._create_gemini_tab()
        self.tabs.addTab(gemini_tab, "Gemini")
        
        layout.addWidget(self.tabs)
        
        # Status
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.ok_btn = QPushButton("OK")
        self.ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(self.ok_btn)
        
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
    
    def _create_ollama_tab(self) -> QWidget:
        """Create the Ollama tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Check Ollama status
        try:
            from llm.ollama_llm import check_ollama_available, get_ollama_models, OllamaLLM
            ollama_running = check_ollama_available()
        except ImportError:
            ollama_running = False
        
        # Status
        if ollama_running:
            status = QLabel("✅ Ollama está rodando")
            status.setStyleSheet("color: green; font-weight: bold;")
        else:
            status = QLabel(
                "⚠️ Ollama não está rodando.\n"
                "Baixe em: ollama.com e execute 'ollama serve'"
            )
            status.setStyleSheet("color: orange; font-weight: bold;")
        layout.addWidget(status)
        
        # Installed models
        models_group = QGroupBox("Modelos Instalados")
        models_layout = QVBoxLayout(models_group)
        
        self.ollama_models_list = QListWidget()
        
        if ollama_running:
            try:
                models = get_ollama_models()
                for model in models:
                    item = QListWidgetItem(model)
                    item.setData(Qt.ItemDataRole.UserRole, model)
                    if model == self.config.ollama_model:
                        item.setText(f"✓ {model}")
                    self.ollama_models_list.addItem(item)
            except Exception:
                pass
        
        if self.ollama_models_list.count() == 0:
            item = QListWidgetItem("(nenhum modelo instalado)")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.ollama_models_list.addItem(item)
        
        self.ollama_models_list.itemClicked.connect(self._on_ollama_model_selected)
        models_layout.addWidget(self.ollama_models_list)
        
        self.refresh_ollama_btn = QPushButton("Atualizar Lista")
        self.refresh_ollama_btn.clicked.connect(self._refresh_ollama_models)
        models_layout.addWidget(self.refresh_ollama_btn)
        
        layout.addWidget(models_group)
        
        # Pull models
        pull_group = QGroupBox("Baixar Novos Modelos")
        pull_layout = QVBoxLayout(pull_group)
        
        pull_info = QLabel("Digite o nome do modelo (ex: llama3.2:3b, mistral:7b)")
        pull_layout.addWidget(pull_info)
        
        pull_input_layout = QHBoxLayout()
        self.ollama_pull_input = QLineEdit()
        self.ollama_pull_input.setPlaceholderText("llama3.2:3b")
        pull_input_layout.addWidget(self.ollama_pull_input, 1)
        
        self.ollama_pull_btn = QPushButton("Baixar")
        self.ollama_pull_btn.clicked.connect(self._pull_ollama_model)
        pull_input_layout.addWidget(self.ollama_pull_btn)
        pull_layout.addLayout(pull_input_layout)
        
        # Quick install buttons
        quick_layout = QHBoxLayout()
        quick_layout.addWidget(QLabel("Atalhos:"))
        
        for model in ['llama3.2:3b', 'mistral:7b', 'llava:7b']:
            btn = QPushButton(model.split(':')[0])
            btn.setToolTip(f"Baixar {model}")
            btn.clicked.connect(lambda _, m=model: self._quick_pull_ollama(m))
            quick_layout.addWidget(btn)
        
        quick_layout.addStretch()
        pull_layout.addLayout(quick_layout)
        
        layout.addWidget(pull_group)
        layout.addStretch()
        
        return tab
    
    def _on_ollama_model_selected(self, item):
        """Handle Ollama model selection."""
        model = item.data(Qt.ItemDataRole.UserRole)
        if model:
            self.status_label.setText(f"Ollama selecionado: {model}")
            self.selected_type = "ollama"
            self._selected_ollama_model = model
    
    def _refresh_ollama_models(self):
        """Refresh the Ollama models list."""
        try:
            from llm.ollama_llm import get_ollama_models
            models = get_ollama_models()
            
            self.ollama_models_list.clear()
            for model in models:
                item = QListWidgetItem(model)
                item.setData(Qt.ItemDataRole.UserRole, model)
                self.ollama_models_list.addItem(item)
            
            if not models:
                item = QListWidgetItem("(nenhum modelo instalado)")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.ollama_models_list.addItem(item)
            
            self.status_label.setText(f"{len(models)} modelos encontrados")
        except Exception as e:
            self.status_label.setText(f"Erro: {e}")
    
    def _pull_ollama_model(self):
        """Pull an Ollama model."""
        model = self.ollama_pull_input.text().strip()
        if not model:
            QMessageBox.information(self, "Baixar", "Digite o nome do modelo.")
            return
        self._do_ollama_pull(model)
    
    def _quick_pull_ollama(self, model: str):
        """Quick pull a predefined model."""
        self._do_ollama_pull(model)
    
    def _do_ollama_pull(self, model: str):
        """Execute Ollama model pull."""
        reply = QMessageBox.question(
            self, "Baixar Modelo",
            f"Baixar o modelo '{model}'?\n\n"
            "O download será feito pelo Ollama.\n"
            "Isso pode demorar alguns minutos.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        self.status_label.setText(f"Baixando {model}... (verifique o terminal do Ollama)")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        
        # Run in thread
        import threading
        def pull_thread():
            try:
                from llm.ollama_llm import OllamaLLM
                success = OllamaLLM.pull_model(model)
                
                # Update UI from main thread
                from PyQt6.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(
                    self, "_on_ollama_pull_complete",
                    Qt.ConnectionType.QueuedConnection,
                    Q_ARG(str, model if success else "")
                )
            except Exception as e:
                pass
        
        threading.Thread(target=pull_thread, daemon=True).start()
    
    def _on_ollama_pull_complete(self, model: str):
        """Handle Ollama pull completion."""
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100)
        
        if model:
            self.status_label.setText(f"Modelo {model} baixado com sucesso!")
            self._refresh_ollama_models()
        else:
            self.status_label.setText("Erro ao baixar modelo")
    
    def _create_local_tab(self) -> QWidget:
        """Create the local LLM tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Availability check
        if not LLAMA_AVAILABLE:
            warning = QLabel(
                "⚠️ llama-cpp-python não está instalado.\n"
                "Execute: pip install llama-cpp-python"
            )
            warning.setStyleSheet("color: orange; font-weight: bold;")
            layout.addWidget(warning)
        
        # Installed models
        models_group = QGroupBox("Modelos Instalados")
        models_layout = QVBoxLayout(models_group)
        
        self.local_models_list = QListWidget()
        self.local_models_list.itemClicked.connect(self._on_local_model_selected)
        models_layout.addWidget(self.local_models_list)
        
        btn_layout = QHBoxLayout()
        
        self.add_model_btn = QPushButton("Adicionar Modelo...")
        self.add_model_btn.clicked.connect(self._add_custom_model)
        btn_layout.addWidget(self.add_model_btn)
        
        self.remove_model_btn = QPushButton("Remover")
        self.remove_model_btn.setEnabled(False)
        btn_layout.addWidget(self.remove_model_btn)
        
        models_layout.addLayout(btn_layout)
        layout.addWidget(models_group)
        
        # Download models
        download_group = QGroupBox("Baixar Modelos")
        download_layout = QVBoxLayout(download_group)
        
        self.download_list = QListWidget()
        for key, info in LocalLLM.DEFAULT_MODELS.items():
            item = QListWidgetItem(f"{info['name']} ({info['size_gb']:.1f} GB)")
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.download_list.addItem(item)
        
        download_layout.addWidget(self.download_list)
        
        self.download_btn = QPushButton("Baixar Selecionado")
        self.download_btn.clicked.connect(self._download_model)
        download_layout.addWidget(self.download_btn)
        
        layout.addWidget(download_group)
        
        return tab
    
    def _create_llava_tab(self) -> QWidget:
        """Create the LLaVA tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel(
            "LLaVA permite analisar o conteúdo de imagens.\n"
            "São necessários dois arquivos GGUF:"
        )
        layout.addWidget(info)
        
        # LLaVA text model
        text_group = QGroupBox("Modelo de Texto LLaVA")
        text_layout = QHBoxLayout(text_group)
        
        self.llava_text_input = QLineEdit()
        self.llava_text_input.setPlaceholderText("Caminho para o modelo GGUF...")
        self.llava_text_input.setText(self.config.llava_model_path or "")
        text_layout.addWidget(self.llava_text_input)
        
        self.llava_text_browse = QPushButton("...")
        self.llava_text_browse.setMaximumWidth(30)
        self.llava_text_browse.clicked.connect(
            lambda: self._browse_file(self.llava_text_input)
        )
        text_layout.addWidget(self.llava_text_browse)
        
        layout.addWidget(text_group)
        
        # LLaVA mmproj
        mmproj_group = QGroupBox("Projetor de Visão (mmproj)")
        mmproj_layout = QHBoxLayout(mmproj_group)
        
        self.llava_mmproj_input = QLineEdit()
        self.llava_mmproj_input.setPlaceholderText("Caminho para o mmproj GGUF...")
        self.llava_mmproj_input.setText(self.config.llava_mmproj_path or "")
        mmproj_layout.addWidget(self.llava_mmproj_input)
        
        self.llava_mmproj_browse = QPushButton("...")
        self.llava_mmproj_browse.setMaximumWidth(30)
        self.llava_mmproj_browse.clicked.connect(
            lambda: self._browse_file(self.llava_mmproj_input)
        )
        mmproj_layout.addWidget(self.llava_mmproj_browse)
        
        layout.addWidget(mmproj_group)
        
        # Download info
        download_info = QLabel(
            "💡 Modelos LLaVA podem ser encontrados em:\n"
            "huggingface.co/mys/ggml_llava-v1.5-7b"
        )
        download_info.setStyleSheet("color: gray;")
        layout.addWidget(download_info)
        
        layout.addStretch()
        
        return tab
    
    def _create_openai_tab(self) -> QWidget:
        """Create the OpenAI tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel(
            "Use a API do OpenAI para categorização.\n"
            "Requer uma chave de API válida."
        )
        layout.addWidget(info)
        
        # API Key
        key_group = QGroupBox("Chave de API")
        key_layout = QVBoxLayout(key_group)
        
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_key_input.setPlaceholderText("sk-...")
        self.openai_key_input.setText(self.config.openai_api_key or "")
        key_layout.addWidget(self.openai_key_input)
        
        show_key = QPushButton("Mostrar/Ocultar")
        show_key.clicked.connect(
            lambda: self.openai_key_input.setEchoMode(
                QLineEdit.EchoMode.Normal 
                if self.openai_key_input.echoMode() == QLineEdit.EchoMode.Password
                else QLineEdit.EchoMode.Password
            )
        )
        key_layout.addWidget(show_key)
        
        layout.addWidget(key_group)
        
        note = QLabel(
            "⚠️ Usar a API do OpenAI gera custos.\n"
            "A chave é armazenada localmente."
        )
        note.setStyleSheet("color: orange;")
        layout.addWidget(note)
        
        layout.addStretch()
        
        return tab
    
    def _create_gemini_tab(self) -> QWidget:
        """Create the Gemini tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel(
            "Use a API do Google Gemini para categorização.\n"
            "Requer uma chave de API válida."
        )
        layout.addWidget(info)
        
        # API Key
        key_group = QGroupBox("Chave de API")
        key_layout = QVBoxLayout(key_group)
        
        self.gemini_key_input = QLineEdit()
        self.gemini_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.gemini_key_input.setPlaceholderText("AIza...")
        self.gemini_key_input.setText(self.config.gemini_api_key or "")
        key_layout.addWidget(self.gemini_key_input)
        
        show_key = QPushButton("Mostrar/Ocultar")
        show_key.clicked.connect(
            lambda: self.gemini_key_input.setEchoMode(
                QLineEdit.EchoMode.Normal 
                if self.gemini_key_input.echoMode() == QLineEdit.EchoMode.Password
                else QLineEdit.EchoMode.Password
            )
        )
        key_layout.addWidget(show_key)
        
        layout.addWidget(key_group)
        
        note = QLabel(
            "💡 Gemini oferece uma tier gratuita.\n"
            "A chave é armazenada localmente."
        )
        note.setStyleSheet("color: gray;")
        layout.addWidget(note)
        
        layout.addStretch()
        
        return tab
    
    def _load_models(self):
        """Load available models into list."""
        self.local_models_list.clear()
        
        models = LocalLLM.get_available_models(str(self.models_dir))
        
        for model in models:
            item = QListWidgetItem(
                f"{model['name']} ({model['size_mb']:.0f} MB)"
            )
            item.setData(Qt.ItemDataRole.UserRole, model['path'])
            
            # Mark current selection
            if model['path'] == self.config.local_model_path:
                item.setText(f"✓ {item.text()}")
            
            self.local_models_list.addItem(item)
        
        if not models:
            item = QListWidgetItem("(nenhum modelo encontrado)")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.local_models_list.addItem(item)
    
    def _on_local_model_selected(self, item: QListWidgetItem):
        """Handle local model selection."""
        path = item.data(Qt.ItemDataRole.UserRole)
        if path:
            self.status_label.setText(f"Selecionado: {Path(path).name}")
            self.selected_type = "local"
    
    def _add_custom_model(self):
        """Add a custom GGUF model file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Modelo GGUF",
            "", "GGUF Models (*.gguf)"
        )
        
        if file_path:
            # Copy to models directory
            from shutil import copy2
            dest = self.models_dir / Path(file_path).name
            
            try:
                copy2(file_path, dest)
                self._load_models()
                self.status_label.setText(f"Modelo adicionado: {dest.name}")
            except Exception as e:
                QMessageBox.critical(
                    self, "Erro",
                    f"Erro ao adicionar modelo:\n{e}"
                )
    
    def _browse_file(self, input_widget: QLineEdit):
        """Browse for a GGUF file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Arquivo GGUF",
            "", "GGUF Files (*.gguf)"
        )
        
        if file_path:
            input_widget.setText(file_path)
    
    def _download_model(self):
        """Download the selected model."""
        item = self.download_list.currentItem()
        if not item:
            QMessageBox.information(
                self, "Download",
                "Selecione um modelo para baixar."
            )
            return
        
        model_key = item.data(Qt.ItemDataRole.UserRole)
        model_info = LocalLLM.DEFAULT_MODELS.get(model_key)
        
        if not model_info:
            return
        
        # Confirm download
        reply = QMessageBox.question(
            self, "Baixar Modelo",
            f"Baixar {model_info['name']}?\n"
            f"Tamanho: ~{model_info['size_gb']:.1f} GB\n\n"
            "O download pode demorar.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Start download
        dest_path = str(self.models_dir / model_info['filename'])
        
        self.worker = DownloadWorker(model_info['url'], dest_path)
        self.worker.progress.connect(self._on_download_progress)
        self.worker.finished.connect(self._on_download_finished)
        self.worker.error.connect(self._on_download_error)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.download_btn.setEnabled(False)
        self.status_label.setText(f"Baixando {model_info['name']}...")
        
        self.worker.start()
    
    def _on_download_progress(self, percent: int):
        """Update download progress."""
        self.progress_bar.setValue(percent)
    
    def _on_download_finished(self, path: str):
        """Handle download completion."""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(True)
        self.status_label.setText(f"Download concluído: {Path(path).name}")
        self._load_models()
    
    def _on_download_error(self, error: str):
        """Handle download error."""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(True)
        self.status_label.setText("Erro no download")
        QMessageBox.critical(
            self, "Erro no Download",
            f"Falha ao baixar o modelo:\n{error}"
        )
    
    def _on_ok(self):
        """Save settings and close."""
        # Get selected local model
        selected_item = self.local_models_list.currentItem()
        local_model_path = ""
        if selected_item:
            local_model_path = selected_item.data(Qt.ItemDataRole.UserRole) or ""
        
        # Save settings
        config_manager.update(
            local_model_path=local_model_path,
            llava_model_path=self.llava_text_input.text(),
            llava_mmproj_path=self.llava_mmproj_input.text(),
            openai_api_key=self.openai_key_input.text(),
            gemini_api_key=self.gemini_key_input.text()
        )
        
        self.accept()
    
    def get_selected_type(self) -> str:
        """Get the selected LLM type."""
        return self.selected_type
