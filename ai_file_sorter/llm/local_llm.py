"""
AI File Sorter - Local LLM Integration
Uses llama-cpp-python for local inference with GGUF models.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging

from .base import BaseLLM, LLMResponse
from .prompts import (
    build_categorization_prompt,
    build_image_analysis_prompt,
    parse_llm_json_response
)

logger = logging.getLogger(__name__)

# Try to import llama-cpp-python
LLAMA_AVAILABLE = False
Llama = None

try:
    from llama_cpp import Llama
    LLAMA_AVAILABLE = True
except ImportError:
    logger.warning("llama-cpp-python not installed. Local LLM will not be available.")
except FileNotFoundError as e:
    logger.warning(f"llama-cpp-python CUDA path error: {e}. Local LLM will not be available.")
except OSError as e:
    logger.warning(f"llama-cpp-python system error: {e}. Local LLM will not be available.")
except Exception as e:
    logger.warning(f"llama-cpp-python initialization error: {e}. Local LLM will not be available.")


class LocalLLM(BaseLLM):
    """Local LLM using llama-cpp-python."""
    
    # Default model URLs
    DEFAULT_MODELS = {
        'llama-3b': {
            'name': 'LLaMa 3.2 3B',
            'filename': 'Llama-3.2-3B-Instruct-Q4_K_M.gguf',
            'url': 'https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf',
            'size_gb': 2.0
        },
        'mistral-7b': {
            'name': 'Mistral 7B',
            'filename': 'mistral-7b-instruct-v0.2.Q4_K_M.gguf',
            'url': 'https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.2-GGUF/resolve/main/mistral-7b-instruct-v0.2.Q4_K_M.gguf',
            'size_gb': 4.4
        }
    }
    
    def __init__(self, model_path: str = None, n_ctx: int = 2048, n_gpu_layers: int = 0):
        """
        Initialize local LLM.
        
        Args:
            model_path: Path to the GGUF model file
            n_ctx: Context window size
            n_gpu_layers: Number of layers to offload to GPU
        """
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_gpu_layers = n_gpu_layers
        self.model: Optional['Llama'] = None
        self.language = "pt-BR"
        self._loaded = False
    
    def is_available(self) -> bool:
        """Check if local LLM is available."""
        if not LLAMA_AVAILABLE:
            return False
        
        if not self.model_path:
            return False
        
        return Path(self.model_path).exists()
    
    def load_model(self) -> bool:
        """Load the model into memory."""
        if self._loaded and self.model:
            return True
        
        if not self.is_available():
            logger.error("Model not available")
            return False
        
        try:
            logger.info(f"Loading model from {self.model_path}...")
            self.model = Llama(
                model_path=self.model_path,
                n_ctx=self.n_ctx,
                n_gpu_layers=self.n_gpu_layers,
                verbose=False
            )
            self._loaded = True
            logger.info("Model loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return False
    
    def unload_model(self) -> None:
        """Unload the model from memory."""
        if self.model:
            del self.model
            self.model = None
            self._loaded = False
            logger.info("Model unloaded")
    
    def categorize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Categorize a file using the local LLM."""
        if not self.load_model():
            return {
                'category': context.get('hint_category', 'Outros'),
                'subcategory': context.get('hint_subcategory', 'Não Classificado'),
                'confidence': 0.3,
                'error': 'Model not loaded'
            }
        
        try:
            system_prompt, user_prompt = build_categorization_prompt(
                filename=context.get('filename', ''),
                extension=context.get('extension', ''),
                size=context.get('size', 0),
                whitelist=context.get('allowed_categories'),
                consistency_hints=context.get('consistency_hints'),
                language=self.language
            )
            
            # Format for chat
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # Generate response
            response = self.model.create_chat_completion(
                messages=messages,
                max_tokens=256,
                temperature=0.3,
                stop=["```", "\n\n"]
            )
            
            raw_response = response['choices'][0]['message']['content']
            parsed = parse_llm_json_response(raw_response)
            
            return {
                'category': parsed.get('category', context.get('hint_category', 'Outros')),
                'subcategory': parsed.get('subcategory', context.get('hint_subcategory', 'Outros')),
                'confidence': float(parsed.get('confidence', 0.7)),
                'raw_response': raw_response
            }
            
        except Exception as e:
            logger.error(f"Error in categorization: {e}")
            return {
                'category': context.get('hint_category', 'Outros'),
                'subcategory': context.get('hint_subcategory', 'Não Classificado'),
                'confidence': 0.3,
                'error': str(e)
            }
    
    def analyze_image(self, image_path: str,
                      suggest_rename: bool = False,
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyze image using local LLM.
        
        Note: For true image analysis, LLaVA model is needed.
        This fallback just categorizes based on filename.
        """
        context = context or {}
        
        # Without LLaVA, we can only use filename hints
        return {
            'category': 'Imagens',
            'subcategory': context.get('hint_subcategory', 'Fotos'),
            'confidence': 0.5,
            'description': 'Análise visual requer modelo LLaVA',
            'suggested_name': '' if not suggest_rename else self._suggest_name(image_path)
        }
    
    def _suggest_name(self, image_path: str) -> str:
        """Generate a simple suggested name based on metadata."""
        from pathlib import Path
        import datetime
        
        path = Path(image_path)
        stat = path.stat()
        date = datetime.datetime.fromtimestamp(stat.st_mtime)
        
        return f"imagem_{date.strftime('%Y%m%d_%H%M%S')}"
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        if not self.model_path:
            return {
                'name': 'Nenhum modelo selecionado',
                'type': 'local',
                'loaded': False
            }
        
        path = Path(self.model_path)
        return {
            'name': path.stem,
            'type': 'local',
            'path': str(path),
            'size_mb': path.stat().st_size / (1024 * 1024) if path.exists() else 0,
            'loaded': self._loaded
        }
    
    @classmethod
    def get_available_models(cls, models_dir: str) -> List[Dict[str, Any]]:
        """Get list of available models in the models directory."""
        models = []
        models_path = Path(models_dir)
        
        if not models_path.exists():
            return models
        
        for file in models_path.glob("*.gguf"):
            models.append({
                'name': file.stem,
                'path': str(file),
                'size_mb': file.stat().st_size / (1024 * 1024)
            })
        
        return models
    
    @classmethod
    def get_download_info(cls) -> Dict[str, Dict[str, Any]]:
        """Get information about downloadable models."""
        return cls.DEFAULT_MODELS.copy()


class LLaVAVision(BaseLLM):
    """LLaVA-based visual LLM for image analysis."""
    
    def __init__(self, model_path: str = None, mmproj_path: str = None):
        """
        Initialize LLaVA model.
        
        Args:
            model_path: Path to the LLaVA text model (GGUF)
            mmproj_path: Path to the multimodal projector (GGUF)
        """
        self.model_path = model_path
        self.mmproj_path = mmproj_path
        self.model = None
        self.language = "pt-BR"
        self._loaded = False
    
    def is_available(self) -> bool:
        """Check if LLaVA is available."""
        if not LLAMA_AVAILABLE:
            return False
        
        if not self.model_path or not self.mmproj_path:
            return False
        
        return (Path(self.model_path).exists() and 
                Path(self.mmproj_path).exists())
    
    def load_model(self) -> bool:
        """Load the LLaVA model."""
        if self._loaded and self.model:
            return True
        
        if not self.is_available():
            logger.error("LLaVA model files not available")
            return False
        
        try:
            # LLaVA requires special initialization with clip model
            from llama_cpp import Llama
            from llama_cpp.llama_chat_format import Llava16ChatHandler
            
            chat_handler = Llava16ChatHandler(clip_model_path=self.mmproj_path)
            
            self.model = Llama(
                model_path=self.model_path,
                chat_handler=chat_handler,
                n_ctx=2048,
                n_gpu_layers=0,
                verbose=False
            )
            self._loaded = True
            logger.info("LLaVA model loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error loading LLaVA model: {e}")
            return False
    
    def categorize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Categorize - redirects to image analysis for images."""
        return {
            'category': context.get('hint_category', 'Imagens'),
            'subcategory': context.get('hint_subcategory', 'Outros'),
            'confidence': 0.5
        }
    
    def analyze_image(self, image_path: str,
                      suggest_rename: bool = False,
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze image content with LLaVA."""
        if not self.load_model():
            return {
                'category': 'Imagens',
                'subcategory': 'Outros',
                'confidence': 0.3,
                'description': 'Modelo LLaVA não disponível',
                'error': 'Model not loaded'
            }
        
        try:
            import base64
            
            # Read and encode image
            with open(image_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
            
            # Get MIME type
            ext = Path(image_path).suffix.lower()
            mime_types = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.webp': 'image/webp'
            }
            mime_type = mime_types.get(ext, 'image/jpeg')
            
            # Build prompt
            system_prompt, user_prompt = build_image_analysis_prompt(
                suggest_rename=suggest_rename,
                language=self.language
            )
            
            # Create message with image
            messages = [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        }
                    ]
                }
            ]
            
            # Generate response
            response = self.model.create_chat_completion(
                messages=messages,
                max_tokens=512,
                temperature=0.3
            )
            
            raw_response = response['choices'][0]['message']['content']
            parsed = parse_llm_json_response(raw_response)
            
            return {
                'category': parsed.get('category', 'Imagens'),
                'subcategory': parsed.get('subcategory', 'Fotos'),
                'confidence': float(parsed.get('confidence', 0.7)),
                'description': parsed.get('description', ''),
                'suggested_name': parsed.get('suggested_name', ''),
                'raw_response': raw_response
            }
            
        except Exception as e:
            logger.error(f"Error in image analysis: {e}")
            return {
                'category': 'Imagens',
                'subcategory': 'Outros',
                'confidence': 0.3,
                'description': f'Erro na análise: {str(e)}',
                'error': str(e)
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the LLaVA model."""
        return {
            'name': 'LLaVA Vision',
            'type': 'local_vision',
            'model_path': self.model_path or 'Não configurado',
            'mmproj_path': self.mmproj_path or 'Não configurado',
            'loaded': self._loaded
        }
