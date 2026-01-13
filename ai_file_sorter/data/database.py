"""
AI File Sorter - Database Layer
SQLite database for caching categorizations and storing application data.
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from contextlib import contextmanager
import logging
import hashlib

logger = logging.getLogger(__name__)


class Database:
    """SQLite database manager for AI File Sorter."""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # File cache table - stores previously categorized files
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS file_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT NOT NULL,
                    file_hash TEXT,
                    file_name TEXT NOT NULL,
                    extension TEXT,
                    size INTEGER,
                    category TEXT,
                    subcategory TEXT,
                    suggested_name TEXT,
                    image_description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(file_path)
                )
            ''')
            
            # Undo history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS undo_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    original_path TEXT NOT NULL,
                    new_path TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Whitelists table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS whitelists (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    categories TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_cache_path ON file_cache(file_path)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_cache_hash ON file_cache(file_hash)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_undo_run ON undo_history(run_id)')
            
            logger.info(f"Database initialized at {self.db_path}")
    
    # ==================== File Cache Operations ====================
    
    def get_cached_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get cached categorization for a file."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM file_cache WHERE file_path = ?',
                (file_path,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_cached_file_by_hash(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """Get cached categorization by file hash."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM file_cache WHERE file_hash = ?',
                (file_hash,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def cache_file(self, file_path: str, file_name: str, extension: str,
                   size: int, category: str, subcategory: str = "",
                   file_hash: str = "", suggested_name: str = "",
                   image_description: str = "") -> None:
        """Cache file categorization."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO file_cache 
                (file_path, file_hash, file_name, extension, size, category, 
                 subcategory, suggested_name, image_description, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (file_path, file_hash, file_name, extension, size, 
                  category, subcategory, suggested_name, image_description))
    
    def clear_cache(self) -> None:
        """Clear all cached files."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM file_cache')
            logger.info("File cache cleared")
    
    # ==================== Undo Operations ====================
    
    def add_undo_record(self, run_id: str, original_path: str, 
                        new_path: str, operation: str) -> None:
        """Record an operation for undo."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO undo_history (run_id, original_path, new_path, operation)
                VALUES (?, ?, ?, ?)
            ''', (run_id, original_path, new_path, operation))
    
    def get_last_run(self) -> Optional[str]:
        """Get the most recent run ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT run_id FROM undo_history 
                ORDER BY created_at DESC LIMIT 1
            ''')
            row = cursor.fetchone()
            return row['run_id'] if row else None
    
    def get_undo_records(self, run_id: str) -> List[Dict[str, Any]]:
        """Get all undo records for a run."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM undo_history 
                WHERE run_id = ? 
                ORDER BY id DESC
            ''', (run_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def delete_undo_records(self, run_id: str) -> None:
        """Delete undo records for a run."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM undo_history WHERE run_id = ?', (run_id,))
    
    # ==================== Whitelist Operations ====================
    
    def get_whitelists(self) -> List[Dict[str, Any]]:
        """Get all whitelists."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM whitelists ORDER BY name')
            rows = cursor.fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d['categories'] = json.loads(d['categories'])
                result.append(d)
            return result
    
    def get_whitelist(self, name: str) -> Optional[Dict[str, Any]]:
        """Get a whitelist by name."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM whitelists WHERE name = ?', (name,))
            row = cursor.fetchone()
            if row:
                d = dict(row)
                d['categories'] = json.loads(d['categories'])
                return d
            return None
    
    def save_whitelist(self, name: str, categories: List[str]) -> None:
        """Save or update a whitelist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO whitelists (name, categories, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (name, json.dumps(categories)))
    
    def delete_whitelist(self, name: str) -> None:
        """Delete a whitelist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM whitelists WHERE name = ?', (name,))
    
    def create_default_whitelist(self) -> None:
        """Create default whitelist if none exists."""
        whitelists = self.get_whitelists()
        if not whitelists:
            default_categories = [
                "Documentos",
                "Imagens",
                "Vídeos",
                "Áudio",
                "Código",
                "Planilhas",
                "Apresentações",
                "PDFs",
                "Arquivos Compactados",
                "Executáveis",
                "Configurações",
                "Backups",
                "Downloads",
                "Trabalho",
                "Pessoal"
            ]
            self.save_whitelist("Padrão", default_categories)
            logger.info("Default whitelist created")


def compute_file_hash(file_path: str, chunk_size: int = 8192) -> str:
    """Compute MD5 hash of a file."""
    hasher = hashlib.md5()
    try:
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(chunk_size), b''):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        logger.error(f"Error computing hash for {file_path}: {e}")
        return ""
