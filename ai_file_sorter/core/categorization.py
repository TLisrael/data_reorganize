"""
AI File Sorter - Categorization Engine
Categorizes files using LLM and taxonomy hints.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging
import re

from .file_scanner import FileInfo
from .taxonomy import (
    get_all_categories, get_subcategories, 
    format_category_list, DEFAULT_TAXONOMY
)

logger = logging.getLogger(__name__)


@dataclass
class CategorizationResult:
    """Result of categorizing a file."""
    file_info: FileInfo
    category: str
    subcategory: str
    confidence: float = 0.0
    suggested_name: str = ""
    image_description: str = ""
    used_llm: bool = False
    error: str = ""


class CategorizationEngine:
    """Engine for categorizing files using LLM and heuristics."""
    
    def __init__(self, llm=None, mode: str = "refined", whitelist: List[str] = None):
        """
        Initialize categorization engine.
        
        Args:
            llm: LLM instance for AI-powered categorization
            mode: 'refined' or 'consistent'
            whitelist: List of allowed categories (None for all)
        """
        self.llm = llm
        self.mode = mode
        self.whitelist = whitelist
        
        # For 'consistent' mode, track previous assignments
        self.session_categories: Dict[str, Tuple[str, str]] = {}
    
    def categorize_file(self, file_info: FileInfo, 
                        use_cache: bool = True,
                        analyze_image: bool = False,
                        suggest_rename: bool = False) -> CategorizationResult:
        """
        Categorize a single file.
        
        Args:
            file_info: File information
            use_cache: Whether to use cached results
            analyze_image: Whether to analyze image content
            suggest_rename: Whether to suggest a new filename
            
        Returns:
            CategorizationResult
        """
        result = CategorizationResult(
            file_info=file_info,
            category="",
            subcategory=""
        )
        
        try:
            # First, try extension-based hint
            hint_cat = file_info.hint_category
            hint_subcat = file_info.hint_subcategory
            
            # If we have an LLM, use it for better categorization
            if self.llm and self.llm.is_available():
                try:
                    llm_result = self._categorize_with_llm(
                        file_info, 
                        analyze_image=analyze_image,
                        suggest_rename=suggest_rename
                    )
                    result.category = llm_result.get('category', hint_cat)
                    result.subcategory = llm_result.get('subcategory', hint_subcat)
                    result.suggested_name = llm_result.get('suggested_name', '')
                    result.image_description = llm_result.get('description', '')
                    result.confidence = llm_result.get('confidence', 0.8)
                    result.used_llm = True
                except Exception as e:
                    logger.warning(f"LLM categorization failed, using hints: {e}")
                    result.category = hint_cat
                    result.subcategory = hint_subcat
                    result.confidence = 0.5
            else:
                # Use extension-based hints only
                result.category = hint_cat
                result.subcategory = hint_subcat
                result.confidence = 0.5
            
            # Apply whitelist filter
            if self.whitelist:
                result = self._apply_whitelist(result)
            
            # For consistent mode, check previous assignments
            if self.mode == "consistent":
                result = self._apply_consistency(result)
            
            # Update session tracking
            key = f"{file_info.extension}_{self._normalize_name(file_info.name)}"
            self.session_categories[key] = (result.category, result.subcategory)
            
            # Update file_info with results
            file_info.category = result.category
            file_info.subcategory = result.subcategory
            file_info.suggested_name = result.suggested_name
            file_info.image_description = result.image_description
            
        except Exception as e:
            result.error = str(e)
            logger.error(f"Error categorizing {file_info.name}: {e}")
        
        return result
    
    def categorize_files(self, files: List[FileInfo],
                         progress_callback=None,
                         analyze_images: bool = False,
                         suggest_rename: bool = False) -> List[CategorizationResult]:
        """
        Categorize multiple files.
        
        Args:
            files: List of FileInfo objects
            progress_callback: Callback for progress updates (current, total)
            analyze_images: Whether to analyze image content
            suggest_rename: Whether to suggest rename for images
            
        Returns:
            List of CategorizationResult objects
        """
        results = []
        total = len(files)
        
        for i, file_info in enumerate(files):
            # Determine if we should analyze this image
            analyze = analyze_images and file_info.is_image
            rename = suggest_rename and file_info.is_image
            
            result = self.categorize_file(
                file_info,
                analyze_image=analyze,
                suggest_rename=rename
            )
            results.append(result)
            
            if progress_callback:
                progress_callback(i + 1, total)
        
        return results
    
    def _categorize_with_llm(self, file_info: FileInfo,
                             analyze_image: bool = False,
                             suggest_rename: bool = False) -> Dict[str, Any]:
        """
        Use LLM to categorize a file.
        
        Args:
            file_info: File to categorize
            analyze_image: Whether to analyze image content
            suggest_rename: Whether to suggest a new name
            
        Returns:
            Dictionary with category, subcategory, etc.
        """
        # Build context for the LLM
        context = {
            'filename': file_info.name,
            'extension': file_info.extension,
            'size': file_info.size,
            'hint_category': file_info.hint_category,
            'hint_subcategory': file_info.hint_subcategory,
        }
        
        # Get consistency hints for consistent mode
        if self.mode == "consistent":
            context['consistency_hints'] = self._get_consistency_hints(file_info)
        
        # Get whitelist if active
        if self.whitelist:
            context['allowed_categories'] = self.whitelist
        
        # Call LLM
        if analyze_image and file_info.is_image:
            result = self.llm.analyze_image(
                file_info.path,
                suggest_rename=suggest_rename,
                context=context
            )
        else:
            result = self.llm.categorize(
                context
            )
        
        return result
    
    def _apply_whitelist(self, result: CategorizationResult) -> CategorizationResult:
        """Apply whitelist constraints to the result."""
        if not self.whitelist:
            return result
        
        # Check if category is in whitelist
        if result.category not in self.whitelist:
            # Find the closest match or default
            result.category = self._find_closest_category(result.category)
            result.subcategory = get_subcategories(result.category)[0]
            result.confidence *= 0.7  # Reduce confidence for forced match
        
        return result
    
    def _apply_consistency(self, result: CategorizationResult) -> CategorizationResult:
        """Apply consistency rules based on previous assignments."""
        file_info = result.file_info
        
        # Check for similar files in session
        for key, (cat, subcat) in self.session_categories.items():
            if self._is_similar(file_info, key):
                # Use previous assignment
                result.category = cat
                result.subcategory = subcat
                result.confidence = max(result.confidence, 0.8)
                break
        
        return result
    
    def _get_consistency_hints(self, file_info: FileInfo) -> Dict[str, int]:
        """Get consistency hints based on session history."""
        hints = {}
        for key, (cat, subcat) in self.session_categories.items():
            full_cat = f"{cat}/{subcat}"
            hints[full_cat] = hints.get(full_cat, 0) + 1
        return hints
    
    def _is_similar(self, file_info: FileInfo, key: str) -> bool:
        """Check if a file is similar to a session key."""
        ext, name = key.split('_', 1)
        
        # Same extension
        if file_info.extension != ext:
            return False
        
        # Similar name pattern
        normalized = self._normalize_name(file_info.name)
        return self._name_similarity(normalized, name) > 0.7
    
    def _normalize_name(self, name: str) -> str:
        """Normalize a filename for comparison."""
        # Remove numbers and common patterns
        name = re.sub(r'\d+', '', name)
        name = re.sub(r'[_\-\.\s]+', '_', name)
        return name.lower().strip('_')
    
    def _name_similarity(self, name1: str, name2: str) -> float:
        """Calculate similarity between two names (0-1)."""
        if not name1 or not name2:
            return 0.0
        
        # Simple prefix matching
        min_len = min(len(name1), len(name2))
        if min_len == 0:
            return 0.0
        
        matching = 0
        for i in range(min_len):
            if name1[i] == name2[i]:
                matching += 1
            else:
                break
        
        return matching / min_len
    
    def _find_closest_category(self, target: str) -> str:
        """Find the closest category from the whitelist."""
        if not self.whitelist:
            return target
        
        target_lower = target.lower()
        
        # Direct match
        for cat in self.whitelist:
            if cat.lower() == target_lower:
                return cat
        
        # Partial match
        for cat in self.whitelist:
            if target_lower in cat.lower() or cat.lower() in target_lower:
                return cat
        
        # Default to first in whitelist
        return self.whitelist[0] if self.whitelist else "Outros"
    
    def reset_session(self) -> None:
        """Reset session tracking for a new categorization run."""
        self.session_categories.clear()
    
    def set_mode(self, mode: str) -> None:
        """Set categorization mode."""
        if mode in ("refined", "consistent"):
            self.mode = mode
            if mode == "refined":
                self.session_categories.clear()
    
    def set_whitelist(self, whitelist: Optional[List[str]]) -> None:
        """Set or clear the category whitelist."""
        self.whitelist = whitelist


def generate_destination_path(base_folder: str, 
                              file_info: FileInfo,
                              use_subcategory: bool = True) -> str:
    """
    Generate the destination path for a categorized file.
    
    Args:
        base_folder: Base folder for sorting
        file_info: Categorized file info
        use_subcategory: Whether to use subcategory subfolder
        
    Returns:
        Full destination path
    """
    from pathlib import Path
    
    category = file_info.category or "Outros"
    subcategory = file_info.subcategory if use_subcategory else ""
    
    # Build path
    dest = Path(base_folder) / category
    if subcategory:
        dest = dest / subcategory
    
    # Determine filename
    if file_info.suggested_name:
        filename = file_info.suggested_name
        # Ensure extension is preserved
        if not filename.lower().endswith(file_info.extension.lower()):
            filename = filename + file_info.extension
    else:
        filename = file_info.name + file_info.extension
    
    return str(dest / filename)
