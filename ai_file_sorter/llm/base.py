"""
AI File Sorter - LLM Base Interface
Abstract base class for LLM providers.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Response from an LLM."""
    category: str = ""
    subcategory: str = ""
    confidence: float = 0.0
    suggested_name: str = ""
    description: str = ""
    raw_response: str = ""
    error: str = ""


class BaseLLM(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM is ready to use."""
        pass
    
    @abstractmethod
    def categorize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Categorize a file based on its metadata.
        
        Args:
            context: Dictionary with filename, extension, size, hints, etc.
            
        Returns:
            Dictionary with category, subcategory, confidence
        """
        pass
    
    @abstractmethod
    def analyze_image(self, image_path: str, 
                      suggest_rename: bool = False,
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyze an image and categorize it.
        
        Args:
            image_path: Path to the image file
            suggest_rename: Whether to suggest a new filename
            context: Additional context
            
        Returns:
            Dictionary with category, subcategory, description, suggested_name
        """
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        pass
    
    def set_language(self, language: str) -> None:
        """Set the language for categorization."""
        self.language = language


class MockLLM(BaseLLM):
    """
    Mock LLM for testing without actual model.
    Uses extension hints and basic heuristics.
    """
    
    def __init__(self):
        self.language = "pt-BR"
    
    def is_available(self) -> bool:
        return True
    
    def categorize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Use hints for categorization."""
        return {
            'category': context.get('hint_category', 'Outros'),
            'subcategory': context.get('hint_subcategory', 'Não Classificado'),
            'confidence': 0.6
        }
    
    def analyze_image(self, image_path: str,
                      suggest_rename: bool = False,
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Return basic image categorization."""
        context = context or {}
        result = {
            'category': 'Imagens',
            'subcategory': 'Fotos',
            'confidence': 0.6,
            'description': 'Imagem'
        }
        
        if suggest_rename:
            import os
            name = os.path.basename(image_path)
            result['suggested_name'] = f"imagem_{name}"
        
        return result
    
    def get_model_info(self) -> Dict[str, Any]:
        return {
            'name': 'Mock LLM',
            'type': 'mock',
            'description': 'Testing model using extension hints'
        }
