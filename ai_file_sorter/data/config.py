"""
AI File Sorter - Configuration Management
Handles application settings, API keys, and user preferences.
"""

import json
import os
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, field, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Application configuration."""
    
    # General settings
    language: str = "pt-BR"
    theme: str = "dark"
    
    # LLM settings
    llm_provider: str = "mock"  # mock, ollama, local, openai, gemini
    ollama_model: str = "llama3.2:3b"  # Default Ollama model
    local_model_path: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""
    
    # Categorization settings
    categorization_mode: str = "refined"  # refined, consistent
    use_whitelist: bool = False
    active_whitelist: str = ""
    
    # Image analysis settings
    analyze_images: bool = False
    images_only: bool = False
    offer_rename: bool = True
    skip_categorize_images: bool = False
    llava_model_path: str = ""
    llava_mmproj_path: str = ""
    
    # UI settings
    recent_folders: list = field(default_factory=list)
    window_geometry: dict = field(default_factory=dict)
    
    # Category Mapping
    category_mapping: dict = field(default_factory=lambda: {
        # Imagens
        ".jpg": "JPG", ".jpeg": "JPG", ".png": "JPG", ".gif": "JPG", ".bmp": "JPG", ".tiff": "JPG", ".tif": "JPG", ".ico": "JPG", ".svg": "JPG", ".webp": "JPG", ".heic": "JPG", ".raw": "JPG",
        # Documentos
        ".doc": "DOC", ".docx": "DOC", ".odt": "DOC", ".rtf": "DOC", ".txt": "TXT", ".pdf": "PDF", ".epub": "DOC", ".mobi": "DOC",
        # Planilhas
        ".xls": "XLSX", ".xlsx": "XLSX", ".csv": "XLSX", ".ods": "XLSX",
        # Apresentacoes
        ".ppt": "PPT", ".pptx": "PPT", ".odp": "PPT",
        # Compactados
        ".zip": "ZIP", ".rar": "ZIP", ".7z": "ZIP", ".tar": "ZIP", ".gz": "ZIP",
        # CAD / 3D
        ".dwg": "DWG", ".dxf": "DWG", ".rvt": "RVT", ".rfa": "RVT", ".ifc": "RVT", ".skp": "DWG", ".nwd": "NWD", ".nwf": "NWD", ".nwc": "NWD",
        # Video
        ".mp4": "MP4", ".mov": "MP4", ".avi": "MP4", ".mkv": "MP4", ".wmv": "MP4", ".flv": "MP4",
        # Audio
        ".mp3": "MP3", ".wav": "MP3", ".flac": "MP3", ".aac": "MP3", ".ogg": "MP3", ".wma": "MP3"
    })
    
    # Database
    db_path: str = ""
    
    def __post_init__(self):
        if not self.db_path:
            self.db_path = str(self._get_data_dir() / "ai_file_sorter.db")
    
    @staticmethod
    def _get_data_dir() -> Path:
        """Get the application data directory."""
        if os.name == 'nt':  # Windows
            base = Path(os.environ.get('APPDATA', Path.home()))
        elif os.name == 'posix':
            if 'darwin' in os.sys.platform:  # macOS
                base = Path.home() / 'Library' / 'Application Support'
            else:  # Linux
                base = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
        else:
            base = Path.home()
        
        data_dir = base / 'AIFileSorter'
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir
    
    @staticmethod
    def _get_models_dir() -> Path:
        """Get the models directory."""
        models_dir = Config._get_data_dir() / 'models'
        models_dir.mkdir(parents=True, exist_ok=True)
        return models_dir


class ConfigManager:
    """Manages loading and saving application configuration."""
    
    def __init__(self):
        self.config_path = Config._get_data_dir() / "config.json"
        self._config: Optional[Config] = None
    
    @property
    def config(self) -> Config:
        """Get the current configuration, loading if necessary."""
        if self._config is None:
            self._config = self.load()
        return self._config
    
    def load(self) -> Config:
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Filter out keys that don't exist in Config
                    valid_keys = {f.name for f in Config.__dataclass_fields__.values()}
                    filtered_data = {k: v for k, v in data.items() if k in valid_keys}
                    self._config = Config(**filtered_data)
                    logger.info(f"Configuration loaded from {self.config_path}")
            except Exception as e:
                logger.error(f"Error loading config: {e}")
                self._config = Config()
        else:
            self._config = Config()
            self.save()
        return self._config
    
    def save(self) -> None:
        """Save configuration to file."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.config), f, indent=2, ensure_ascii=False)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")
    
    def update(self, **kwargs) -> None:
        """Update configuration values."""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        self.save()
    
    def add_recent_folder(self, folder: str) -> None:
        """Add a folder to the recent folders list."""
        folders = self.config.recent_folders
        if folder in folders:
            folders.remove(folder)
        folders.insert(0, folder)
        self.config.recent_folders = folders[:10]  # Keep only 10 recent
        self.save()
    
    def get_models_dir(self) -> Path:
        """Get the models directory path."""
        return Config._get_models_dir()


# Global configuration manager
config_manager = ConfigManager()
