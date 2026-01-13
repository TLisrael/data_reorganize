"""
AI File Sorter - File Operations
Handles file moving, renaming, and folder creation with undo support.
"""

import os
import shutil
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class FileOperation:
    """Represents a file operation that can be undone."""
    operation: str  # 'move', 'rename'
    original_path: str
    new_path: str
    success: bool = False
    error: str = ""


class FileOperations:
    """Handles file operations with undo support."""
    
    def __init__(self, database=None):
        """
        Initialize file operations handler.
        
        Args:
            database: Database instance for recording undo history
        """
        self.database = database
        self.run_id: Optional[str] = None
        self.operations: List[FileOperation] = []
    
    def start_run(self) -> str:
        """Start a new operation run and return its ID."""
        self.run_id = str(uuid.uuid4())
        self.operations = []
        logger.info(f"Started file operation run: {self.run_id}")
        return self.run_id
    
    def move_file(self, source: str, destination: str, 
                  dry_run: bool = False) -> FileOperation:
        """
        Move a file to a new location.
        
        Args:
            source: Source file path
            destination: Destination file path
            dry_run: If True, simulate the move without actually moving
            
        Returns:
            FileOperation with result
        """
        op = FileOperation(
            operation='move',
            original_path=source,
            new_path=destination
        )
        
        try:
            source_path = Path(source)
            dest_path = Path(destination)
            
            if not source_path.exists():
                op.error = f"Arquivo não encontrado: {source}"
                logger.error(op.error)
                return op
            
            # Create destination directory if it doesn't exist
            dest_dir = dest_path.parent
            if not dry_run:
                dest_dir.mkdir(parents=True, exist_ok=True)
            
            # Handle file name conflicts
            final_dest = self._resolve_conflict(dest_path, dry_run)
            op.new_path = str(final_dest)
            
            if not dry_run:
                shutil.move(str(source_path), str(final_dest))
                
                # Record in database for undo
                if self.database and self.run_id:
                    self.database.add_undo_record(
                        self.run_id, source, str(final_dest), 'move'
                    )
            
            op.success = True
            self.operations.append(op)
            logger.info(f"{'[DRY RUN] ' if dry_run else ''}Moved: {source} -> {final_dest}")
            
        except Exception as e:
            op.error = str(e)
            logger.error(f"Error moving {source}: {e}")
        
        return op
    
    def rename_file(self, file_path: str, new_name: str,
                    dry_run: bool = False) -> FileOperation:
        """
        Rename a file.
        
        Args:
            file_path: Current file path
            new_name: New filename (without path)
            dry_run: If True, simulate the rename
            
        Returns:
            FileOperation with result
        """
        path = Path(file_path)
        new_path = path.parent / new_name
        
        op = FileOperation(
            operation='rename',
            original_path=file_path,
            new_path=str(new_path)
        )
        
        try:
            if not path.exists():
                op.error = f"Arquivo não encontrado: {file_path}"
                logger.error(op.error)
                return op
            
            # Handle conflicts
            final_dest = self._resolve_conflict(new_path, dry_run)
            op.new_path = str(final_dest)
            
            if not dry_run:
                path.rename(final_dest)
                
                # Record in database for undo
                if self.database and self.run_id:
                    self.database.add_undo_record(
                        self.run_id, file_path, str(final_dest), 'rename'
                    )
            
            op.success = True
            self.operations.append(op)
            logger.info(f"{'[DRY RUN] ' if dry_run else ''}Renamed: {path.name} -> {final_dest.name}")
            
        except Exception as e:
            op.error = str(e)
            logger.error(f"Error renaming {file_path}: {e}")
        
        return op
    
    def move_and_rename(self, source: str, dest_folder: str, 
                        new_name: str, dry_run: bool = False) -> FileOperation:
        """
        Move and rename a file in one operation.
        
        Args:
            source: Source file path
            dest_folder: Destination folder
            new_name: New filename
            dry_run: If True, simulate the operation
            
        Returns:
            FileOperation with result
        """
        dest_path = Path(dest_folder) / new_name
        return self.move_file(source, str(dest_path), dry_run)
    
    def _resolve_conflict(self, path: Path, dry_run: bool = False) -> Path:
        """
        Resolve file name conflicts by adding a number suffix.
        
        Args:
            path: Target file path
            dry_run: If True, check current operations too
            
        Returns:
            Path with resolved name
        """
        if not path.exists():
            # Also check dry run operations
            if dry_run:
                new_paths = {op.new_path for op in self.operations}
                if str(path) not in new_paths:
                    return path
            else:
                return path
        
        base = path.stem
        ext = path.suffix
        parent = path.parent
        counter = 1
        
        while True:
            new_name = f"{base}_{counter}{ext}"
            new_path = parent / new_name
            
            if not new_path.exists():
                if dry_run:
                    new_paths = {op.new_path for op in self.operations}
                    if str(new_path) not in new_paths:
                        return new_path
                else:
                    return new_path
            
            counter += 1
            if counter > 1000:  # Safety limit
                raise Exception(f"Não foi possível resolver conflito para: {path}")
        
        return new_path
    
    def create_folder(self, folder_path: str, dry_run: bool = False) -> bool:
        """
        Create a folder if it doesn't exist.
        
        Args:
            folder_path: Path to create
            dry_run: If True, simulate the creation
            
        Returns:
            True if folder exists or was created
        """
        try:
            path = Path(folder_path)
            if path.exists():
                return True
            
            if not dry_run:
                path.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"{'[DRY RUN] ' if dry_run else ''}Created folder: {folder_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating folder {folder_path}: {e}")
            return False
    
    def get_run_summary(self) -> Dict[str, Any]:
        """Get summary of the current run."""
        successful = [op for op in self.operations if op.success]
        failed = [op for op in self.operations if not op.success]
        
        return {
            'run_id': self.run_id,
            'total': len(self.operations),
            'successful': len(successful),
            'failed': len(failed),
            'operations': self.operations
        }


class UndoManager:
    """Manages undo operations across application restarts."""
    
    def __init__(self, database):
        """
        Initialize undo manager.
        
        Args:
            database: Database instance
        """
        self.database = database
    
    def can_undo(self) -> bool:
        """Check if there's a run that can be undone."""
        return self.database.get_last_run() is not None
    
    def get_last_run_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the last run."""
        run_id = self.database.get_last_run()
        if not run_id:
            return None
        
        records = self.database.get_undo_records(run_id)
        return {
            'run_id': run_id,
            'operation_count': len(records),
            'operations': records
        }
    
    def undo_last_run(self) -> Tuple[int, int]:
        """
        Undo the last run.
        
        Returns:
            Tuple of (successful_undos, failed_undos)
        """
        run_id = self.database.get_last_run()
        if not run_id:
            logger.warning("No run to undo")
            return (0, 0)
        
        records = self.database.get_undo_records(run_id)
        successful = 0
        failed = 0
        
        # Process in reverse order
        for record in records:
            try:
                new_path = Path(record['new_path'])
                original_path = Path(record['original_path'])
                
                if new_path.exists():
                    # Recreate original directory if needed
                    original_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # Move back
                    shutil.move(str(new_path), str(original_path))
                    successful += 1
                    logger.info(f"Undone: {new_path} -> {original_path}")
                else:
                    logger.warning(f"File not found for undo: {new_path}")
                    failed += 1
                    
            except Exception as e:
                logger.error(f"Error undoing operation: {e}")
                failed += 1
        
        # Remove undo records after completing
        self.database.delete_undo_records(run_id)
        logger.info(f"Undo completed: {successful} successful, {failed} failed")
        
        return (successful, failed)
