"""
AI File Sorter - File Scanner
Scans directories and extracts file metadata.
"""

import os
from pathlib import Path
from typing import List, Optional, Dict, Any, Generator
from dataclasses import dataclass, field
from datetime import datetime
import logging

from .taxonomy import get_category_hint, is_image_file

logger = logging.getLogger(__name__)


@dataclass
class FileInfo:
    """Information about a scanned file."""
    path: str
    name: str
    extension: str
    size: int
    created: datetime
    modified: datetime
    is_image: bool = False
    
    # Categorization results (filled later)
    category: str = ""
    subcategory: str = ""
    suggested_name: str = ""
    image_description: str = ""
    
    # Hints from extension
    hint_category: str = ""
    hint_subcategory: str = ""
    
    def __post_init__(self):
        # Get category hints from extension
        hint = get_category_hint(self.extension)
        self.hint_category = hint[0]
        self.hint_subcategory = hint[1]
        self.is_image = is_image_file(self.extension)


class FileScanner:
    """Scans directories and collects file information."""
    
    # Default patterns to ignore
    IGNORE_PATTERNS = {
        '.git', '.svn', '.hg',
        '__pycache__', 'node_modules',
        '.DS_Store', 'Thumbs.db',
        '$RECYCLE.BIN', 'System Volume Information'
    }
    
    # Default extensions to ignore
    IGNORE_EXTENSIONS = {
        '.tmp', '.temp', '.swp', '.swo',
        '.lock', '.log'
    }
    
    def __init__(self, 
                 ignore_patterns: Optional[set] = None,
                 ignore_extensions: Optional[set] = None,
                 include_hidden: bool = False,
                 images_only: bool = False):
        """
        Initialize the file scanner.
        
        Args:
            ignore_patterns: Set of folder/file names to ignore
            ignore_extensions: Set of file extensions to ignore
            include_hidden: Whether to include hidden files
            images_only: Only scan image files
        """
        self.ignore_patterns = ignore_patterns or self.IGNORE_PATTERNS
        self.ignore_extensions = ignore_extensions or self.IGNORE_EXTENSIONS
        self.include_hidden = include_hidden
        self.images_only = images_only
    
    def scan(self, folder_path: str, recursive: bool = True) -> List[FileInfo]:
        """
        Scan a folder and return list of FileInfo objects.
        
        Args:
            folder_path: Path to the folder to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of FileInfo objects
        """
        files = []
        folder = Path(folder_path)
        
        if not folder.exists():
            logger.error(f"Folder does not exist: {folder_path}")
            return files
        
        if not folder.is_dir():
            logger.error(f"Path is not a directory: {folder_path}")
            return files
        
        for file_info in self._scan_generator(folder, recursive):
            files.append(file_info)
        
        logger.info(f"Scanned {len(files)} files in {folder_path}")
        return files
    
    def _scan_generator(self, folder: Path, recursive: bool) -> Generator[FileInfo, None, None]:
        """Generator that yields FileInfo objects."""
        try:
            for entry in os.scandir(folder):
                try:
                    # Skip ignored patterns
                    if entry.name in self.ignore_patterns:
                        continue
                    
                    # Skip hidden files unless explicitly included
                    if not self.include_hidden and entry.name.startswith('.'):
                        continue
                    
                    if entry.is_dir(follow_symlinks=False):
                        if recursive:
                            yield from self._scan_generator(Path(entry.path), recursive)
                    elif entry.is_file(follow_symlinks=False):
                        file_info = self._create_file_info(entry)
                        if file_info:
                            # Filter by image if images_only is set
                            if self.images_only and not file_info.is_image:
                                continue
                            yield file_info
                            
                except PermissionError:
                    logger.warning(f"Permission denied: {entry.path}")
                except Exception as e:
                    logger.error(f"Error processing {entry.path}: {e}")
                    
        except PermissionError:
            logger.warning(f"Permission denied: {folder}")
        except Exception as e:
            logger.error(f"Error scanning {folder}: {e}")
    
    def _create_file_info(self, entry: os.DirEntry) -> Optional[FileInfo]:
        """Create FileInfo from a directory entry."""
        try:
            stat = entry.stat()
            path = Path(entry.path)
            extension = path.suffix.lower()
            
            # Skip ignored extensions
            if extension in self.ignore_extensions:
                return None
            
            return FileInfo(
                path=str(path),
                name=path.stem,
                extension=extension,
                size=stat.st_size,
                created=datetime.fromtimestamp(stat.st_ctime),
                modified=datetime.fromtimestamp(stat.st_mtime)
            )
        except Exception as e:
            logger.error(f"Error getting file info for {entry.path}: {e}")
            return None
    
    def get_file_count(self, folder_path: str, recursive: bool = True) -> int:
        """
        Get the count of files in a folder without full scan.
        
        Args:
            folder_path: Path to the folder
            recursive: Whether to count in subdirectories
            
        Returns:
            Number of files
        """
        count = 0
        folder = Path(folder_path)
        
        if not folder.exists() or not folder.is_dir():
            return 0
        
        for _ in self._scan_generator(folder, recursive):
            count += 1
        
        return count


def format_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"
