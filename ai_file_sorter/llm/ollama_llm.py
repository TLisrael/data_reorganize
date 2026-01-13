"""
AI File Sorter - Ollama LLM Integration
Uses Ollama for local inference (much easier setup than llama-cpp-python).
"""

import json
import logging
from typing import Dict, Any, Optional, List
import urllib.request
import urllib.error

from .base import BaseLLM
from .prompts import (
    build_categorization_prompt,
    build_image_analysis_prompt,
    parse_llm_json_response
)

logger = logging.getLogger(__name__)

# Default Ollama endpoint
OLLAMA_BASE_URL = "http://localhost:11434"


def check_ollama_available() -> bool:
    """Check if Ollama is running."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False


def get_ollama_models() -> List[str]:
    """Get list of installed Ollama models."""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            return [m['name'] for m in data.get('models', [])]
    except Exception as e:
        logger.error(f"Error getting Ollama models: {e}")
        return []


class OllamaLLM(BaseLLM):
    """Ollama-based LLM for categorization."""
    
    # Recommended models for file categorization
    RECOMMENDED_MODELS = [
        'llama3.2:3b',
        'llama3.2:1b',
        'mistral:7b',
        'phi3:mini',
        'gemma2:2b',
        'qwen2.5:3b'
    ]
    
    def __init__(self, model_name: str = "llama3.2:3b", base_url: str = None):
        """
        Initialize Ollama LLM.
        
        Args:
            model_name: Name of the Ollama model to use
            base_url: Ollama API base URL (default: http://localhost:11434)
        """
        self.model_name = model_name
        self.base_url = base_url or OLLAMA_BASE_URL
        self.language = "pt-BR"
    
    def is_available(self) -> bool:
        """Check if Ollama and the model are available."""
        if not check_ollama_available():
            return False
        
        models = get_ollama_models()
        return self.model_name in models or self.model_name.split(':')[0] in [m.split(':')[0] for m in models]
    
    def _chat(self, messages: List[Dict], temperature: float = 0.3) -> str:
        """Send a chat request to Ollama."""
        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result.get('message', {}).get('content', '')
    
    def categorize(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Categorize a file using Ollama."""
        if not check_ollama_available():
            return {
                'category': context.get('hint_category', 'Outros'),
                'subcategory': context.get('hint_subcategory', 'Não Classificado'),
                'confidence': 0.3,
                'error': 'Ollama not running'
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
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            raw_response = self._chat(messages)
            parsed = parse_llm_json_response(raw_response)
            
            return {
                'category': parsed.get('category', context.get('hint_category', 'Outros')),
                'subcategory': parsed.get('subcategory', context.get('hint_subcategory', 'Outros')),
                'confidence': float(parsed.get('confidence', 0.8)),
                'raw_response': raw_response
            }
            
        except Exception as e:
            logger.error(f"Error in Ollama categorization: {e}")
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
        Analyze image using Ollama with a vision model.
        
        Note: Requires a vision-capable model like llava.
        """
        context = context or {}
        
        # Check if using a vision model
        vision_models = ['llava', 'bakllava', 'llava-llama3']
        is_vision_model = any(v in self.model_name.lower() for v in vision_models)
        
        if not is_vision_model:
            return {
                'category': 'Imagens',
                'subcategory': context.get('hint_subcategory', 'Fotos'),
                'confidence': 0.5,
                'description': f'Use um modelo de visão (llava) para análise de imagens',
                'suggested_name': ''
            }
        
        try:
            import base64
            
            # Read and encode image
            with open(image_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
            
            system_prompt, user_prompt = build_image_analysis_prompt(
                suggest_rename=suggest_rename,
                language=self.language
            )
            
            # Ollama format for images
            payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": user_prompt,
                        "images": [image_data]
                    }
                ],
                "stream": False
            }
            
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                f"{self.base_url}/api/chat",
                data=data,
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=120) as response:
                result = json.loads(response.read().decode('utf-8'))
                raw_response = result.get('message', {}).get('content', '')
            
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
            logger.error(f"Error in Ollama image analysis: {e}")
            return {
                'category': 'Imagens',
                'subcategory': 'Outros',
                'confidence': 0.3,
                'description': f'Erro na análise: {str(e)}',
                'error': str(e)
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model."""
        available = check_ollama_available()
        models = get_ollama_models() if available else []
        
        return {
            'name': self.model_name,
            'type': 'ollama',
            'available': available,
            'model_installed': self.model_name in models,
            'installed_models': models
        }
    
    @staticmethod
    def pull_model(model_name: str, progress_callback=None) -> bool:
        """
        Pull/download a model from Ollama.
        
        Args:
            model_name: Name of the model to pull
            progress_callback: Callback for progress updates
            
        Returns:
            True if successful
        """
        try:
            payload = {"name": model_name, "stream": True}
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                f"{OLLAMA_BASE_URL}/api/pull",
                data=data,
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=3600) as response:
                for line in response:
                    if line:
                        try:
                            status = json.loads(line.decode('utf-8'))
                            if progress_callback:
                                progress_callback(status)
                            if status.get('status') == 'success':
                                return True
                        except json.JSONDecodeError:
                            pass
            
            return True
            
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
            return False
