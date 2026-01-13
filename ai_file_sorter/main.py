"""
AI File Sorter - Application Entry Point

A cross-platform desktop application that uses AI to organize files
and intelligently suggest better file names for images.

Run with: python main.py
"""

import sys
import os
import logging
from pathlib import Path

# Add the package directory to path for imports
PACKAGE_DIR = Path(__file__).parent.absolute()
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))


def setup_logging():
    """Configure application logging."""
    from data.config import Config
    
    log_dir = Config._get_data_dir() / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / 'ai_file_sorter.log'
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)


def main():
    """Main application entry point."""
    logger = setup_logging()
    logger.info("Starting AI File Sorter")
    
    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import Qt
        
        # High DPI support
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        
        app = QApplication(sys.argv)
        app.setApplicationName("AI File Sorter")
        app.setApplicationVersion("1.0.0")
        app.setOrganizationName("AIFileSorter")
        
        # Apply stylesheet
        try:
            from ui.styles import get_stylesheet
            app.setStyleSheet(get_stylesheet())
        except ImportError:
            pass
        
        # Show main window
        from ui.main_window import MainWindow
        
        window = MainWindow()
        window.show()
        
        logger.info("Application started successfully")
        
        return app.exec()
        
    except ImportError as e:
        logger.error(f"Import error: {e}")
        print(f"\nErro: Dependência não encontrada: {e}")
        print("Execute: pip install -r requirements.txt")
        return 1
        
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        print(f"\nErro inesperado: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
