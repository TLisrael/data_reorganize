"""
AI File Sorter - LLM Prompts
Prompt templates for categorization and image analysis.
"""

from typing import Dict, List, Any, Optional


# ==================== Categorization Prompts ====================

CATEGORIZATION_SYSTEM_PROMPT_PTBR = """Você é um assistente especializado em organização de arquivos.
Sua tarefa é analisar nomes de arquivos e categorizá-los apropriadamente.

Responda APENAS no formato JSON especificado, sem explicações adicionais."""


CATEGORIZATION_USER_PROMPT_PTBR = """Analise o seguinte arquivo e categorize-o:

Nome do arquivo: {filename}
Extensão: {extension}
Tamanho: {size} bytes

{whitelist_section}
{hints_section}

Responda no seguinte formato JSON:
{{
    "category": "categoria escolhida",
    "subcategory": "subcategoria escolhida",
    "confidence": 0.0 a 1.0
}}"""


WHITELIST_SECTION_PTBR = """Categorias permitidas (escolha APENAS destas):
{categories}"""


CONSISTENCY_HINTS_SECTION_PTBR = """Categorias usadas anteriormente nesta sessão:
{hints}

Tente manter consistência quando apropriado."""


# ==================== Image Analysis Prompts ====================

IMAGE_ANALYSIS_SYSTEM_PROMPT_PTBR = """Você é um assistente especializado em análise de imagens.
Sua tarefa é descrever o conteúdo de imagens e sugerir nomes descritivos.

Responda APENAS no formato JSON especificado."""


IMAGE_ANALYSIS_USER_PROMPT_PTBR = """Analise esta imagem e forneça:
1. Uma descrição breve do conteúdo (máximo 2 frases)
2. Uma categoria apropriada
3. Uma subcategoria
{rename_section}

Responda no seguinte formato JSON:
{{
    "description": "descrição da imagem",
    "category": "categoria",
    "subcategory": "subcategoria",
    {rename_json_field}
    "confidence": 0.0 a 1.0
}}"""


RENAME_SECTION_PTBR = """4. Um nome de arquivo sugerido (sem extensão, use underscores, sem caracteres especiais, em inglês ou português, descritivo do conteúdo)"""


RENAME_JSON_FIELD = '"suggested_name": "nome_sugerido",'
RENAME_JSON_FIELD_EMPTY = ""


# ==================== Helper Functions ====================

def build_categorization_prompt(
    filename: str,
    extension: str,
    size: int,
    whitelist: Optional[List[str]] = None,
    consistency_hints: Optional[Dict[str, int]] = None,
    language: str = "pt-BR"
) -> tuple[str, str]:
    """
    Build system and user prompts for categorization.
    
    Args:
        filename: Name of the file
        extension: File extension
        size: File size in bytes
        whitelist: Optional list of allowed categories
        consistency_hints: Dict of category -> count from session
        language: Language code
        
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    # For now, only PT-BR is implemented
    system_prompt = CATEGORIZATION_SYSTEM_PROMPT_PTBR
    
    # Build whitelist section
    whitelist_section = ""
    if whitelist:
        categories = "\n".join(f"- {cat}" for cat in whitelist)
        whitelist_section = WHITELIST_SECTION_PTBR.format(categories=categories)
    
    # Build hints section
    hints_section = ""
    if consistency_hints:
        sorted_hints = sorted(consistency_hints.items(), key=lambda x: -x[1])
        hints_list = "\n".join(f"- {cat}: {count}x" for cat, count in sorted_hints[:5])
        hints_section = CONSISTENCY_HINTS_SECTION_PTBR.format(hints=hints_list)
    
    user_prompt = CATEGORIZATION_USER_PROMPT_PTBR.format(
        filename=filename,
        extension=extension,
        size=size,
        whitelist_section=whitelist_section,
        hints_section=hints_section
    )
    
    return system_prompt, user_prompt


def build_image_analysis_prompt(
    suggest_rename: bool = False,
    whitelist: Optional[List[str]] = None,
    language: str = "pt-BR"
) -> tuple[str, str]:
    """
    Build system and user prompts for image analysis.
    
    Args:
        suggest_rename: Whether to request a filename suggestion
        whitelist: Optional list of allowed categories
        language: Language code
        
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    system_prompt = IMAGE_ANALYSIS_SYSTEM_PROMPT_PTBR
    
    rename_section = RENAME_SECTION_PTBR if suggest_rename else ""
    rename_json = RENAME_JSON_FIELD if suggest_rename else RENAME_JSON_FIELD_EMPTY
    
    user_prompt = IMAGE_ANALYSIS_USER_PROMPT_PTBR.format(
        rename_section=rename_section,
        rename_json_field=rename_json
    )
    
    return system_prompt, user_prompt


def parse_llm_json_response(response: str) -> Dict[str, Any]:
    """
    Parse JSON response from LLM, handling common issues.
    
    Args:
        response: Raw LLM response
        
    Returns:
        Parsed dictionary
    """
    import json
    import re
    
    # Try to extract JSON from response
    response = response.strip()
    
    # Remove markdown code blocks if present
    if response.startswith("```"):
        lines = response.split("\n")
        # Find the JSON content between ``` markers
        json_lines = []
        in_block = False
        for line in lines:
            if line.startswith("```"):
                in_block = not in_block
                continue
            if in_block:
                json_lines.append(line)
        response = "\n".join(json_lines)
    
    # Try to find JSON object in response
    match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
    if match:
        response = match.group()
    
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        # Return empty dict on parse failure
        return {}
