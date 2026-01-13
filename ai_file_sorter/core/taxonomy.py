"""
AI File Sorter - Category Taxonomy
Defines default categories and subcategories for file organization.
"""

from typing import Dict, List, Tuple

# Default category taxonomy (PT-BR)
DEFAULT_TAXONOMY: Dict[str, List[str]] = {
    "Documentos": [
        "Textos",
        "Relatórios",
        "Contratos",
        "Notas",
        "Manuais",
        "Currículos",
        "Cartas",
        "Outros"
    ],
    "Imagens": [
        "Fotos",
        "Screenshots",
        "Wallpapers",
        "Ícones",
        "Logos",
        "Ilustrações",
        "Memes",
        "Diagrams",
        "Outros"
    ],
    "Vídeos": [
        "Filmes",
        "Séries",
        "Tutoriais",
        "Gravações",
        "Clipes",
        "Animações",
        "Outros"
    ],
    "Áudio": [
        "Músicas",
        "Podcasts",
        "Audiobooks",
        "Gravações",
        "Efeitos Sonoros",
        "Outros"
    ],
    "Código": [
        "Python",
        "JavaScript",
        "HTML/CSS",
        "Java",
        "C/C++",
        "Scripts",
        "Configurações",
        "Outros"
    ],
    "Planilhas": [
        "Financeiro",
        "Dados",
        "Relatórios",
        "Inventário",
        "Outros"
    ],
    "Apresentações": [
        "Slides",
        "Propostas",
        "Treinamentos",
        "Outros"
    ],
    "PDFs": [
        "E-books",
        "Artigos",
        "Relatórios",
        "Formulários",
        "Manuais",
        "Outros"
    ],
    "Arquivos Compactados": [
        "Backups",
        "Downloads",
        "Projetos",
        "Outros"
    ],
    "Executáveis": [
        "Instaladores",
        "Aplicativos",
        "Scripts",
        "Outros"
    ],
    "Configurações": [
        "Sistema",
        "Aplicativos",
        "Backups",
        "Outros"
    ],
    "Backups": [
        "Sistema",
        "Documentos",
        "Projetos",
        "Outros"
    ],
    "Downloads": [
        "Temporário",
        "Pendente",
        "Outros"
    ],
    "Trabalho": [
        "Projetos",
        "Reuniões",
        "Relatórios",
        "Clientes",
        "Outros"
    ],
    "Pessoal": [
        "Finanças",
        "Saúde",
        "Viagens",
        "Hobbies",
        "Outros"
    ],
    "Outros": [
        "Não Classificado"
    ]
}

# Extension to category mapping hints
EXTENSION_HINTS: Dict[str, Tuple[str, str]] = {
    # Documents
    ".doc": ("Documentos", "Textos"),
    ".docx": ("Documentos", "Textos"),
    ".odt": ("Documentos", "Textos"),
    ".rtf": ("Documentos", "Textos"),
    ".txt": ("Documentos", "Textos"),
    ".md": ("Documentos", "Textos"),
    
    # Images
    ".jpg": ("Imagens", "Fotos"),
    ".jpeg": ("Imagens", "Fotos"),
    ".png": ("Imagens", "Screenshots"),
    ".gif": ("Imagens", "Outros"),
    ".bmp": ("Imagens", "Outros"),
    ".webp": ("Imagens", "Fotos"),
    ".svg": ("Imagens", "Ícones"),
    ".ico": ("Imagens", "Ícones"),
    ".psd": ("Imagens", "Ilustrações"),
    ".ai": ("Imagens", "Ilustrações"),
    
    # Videos
    ".mp4": ("Vídeos", "Outros"),
    ".avi": ("Vídeos", "Outros"),
    ".mkv": ("Vídeos", "Filmes"),
    ".mov": ("Vídeos", "Gravações"),
    ".wmv": ("Vídeos", "Outros"),
    ".flv": ("Vídeos", "Outros"),
    ".webm": ("Vídeos", "Outros"),
    
    # Audio
    ".mp3": ("Áudio", "Músicas"),
    ".wav": ("Áudio", "Gravações"),
    ".flac": ("Áudio", "Músicas"),
    ".aac": ("Áudio", "Músicas"),
    ".ogg": ("Áudio", "Outros"),
    ".m4a": ("Áudio", "Músicas"),
    ".wma": ("Áudio", "Outros"),
    
    # Code
    ".py": ("Código", "Python"),
    ".js": ("Código", "JavaScript"),
    ".ts": ("Código", "JavaScript"),
    ".html": ("Código", "HTML/CSS"),
    ".css": ("Código", "HTML/CSS"),
    ".java": ("Código", "Java"),
    ".c": ("Código", "C/C++"),
    ".cpp": ("Código", "C/C++"),
    ".h": ("Código", "C/C++"),
    ".cs": ("Código", "Outros"),
    ".go": ("Código", "Outros"),
    ".rs": ("Código", "Outros"),
    ".rb": ("Código", "Outros"),
    ".php": ("Código", "Outros"),
    ".sh": ("Código", "Scripts"),
    ".bat": ("Código", "Scripts"),
    ".ps1": ("Código", "Scripts"),
    
    # Spreadsheets
    ".xls": ("Planilhas", "Dados"),
    ".xlsx": ("Planilhas", "Dados"),
    ".csv": ("Planilhas", "Dados"),
    ".ods": ("Planilhas", "Dados"),
    
    # Presentations
    ".ppt": ("Apresentações", "Slides"),
    ".pptx": ("Apresentações", "Slides"),
    ".odp": ("Apresentações", "Slides"),
    ".key": ("Apresentações", "Slides"),
    
    # PDFs
    ".pdf": ("PDFs", "Outros"),
    
    # Archives
    ".zip": ("Arquivos Compactados", "Downloads"),
    ".rar": ("Arquivos Compactados", "Downloads"),
    ".7z": ("Arquivos Compactados", "Downloads"),
    ".tar": ("Arquivos Compactados", "Backups"),
    ".gz": ("Arquivos Compactados", "Backups"),
    ".bz2": ("Arquivos Compactados", "Backups"),
    
    # Executables
    ".exe": ("Executáveis", "Instaladores"),
    ".msi": ("Executáveis", "Instaladores"),
    ".app": ("Executáveis", "Aplicativos"),
    ".dmg": ("Executáveis", "Instaladores"),
    ".deb": ("Executáveis", "Instaladores"),
    ".rpm": ("Executáveis", "Instaladores"),
    
    # Config files
    ".json": ("Configurações", "Aplicativos"),
    ".xml": ("Configurações", "Aplicativos"),
    ".yaml": ("Configurações", "Aplicativos"),
    ".yml": ("Configurações", "Aplicativos"),
    ".ini": ("Configurações", "Sistema"),
    ".cfg": ("Configurações", "Sistema"),
    ".conf": ("Configurações", "Sistema"),
    
    # Backups
    ".bak": ("Backups", "Outros"),
    ".backup": ("Backups", "Outros"),
}

# Image extensions for visual analysis
IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".tif"
}


def get_category_hint(extension: str) -> Tuple[str, str]:
    """Get a category hint based on file extension."""
    ext = extension.lower()
    return EXTENSION_HINTS.get(ext, ("Outros", "Não Classificado"))


def get_all_categories() -> List[str]:
    """Get a flat list of all categories."""
    return list(DEFAULT_TAXONOMY.keys())


def get_subcategories(category: str) -> List[str]:
    """Get subcategories for a category."""
    return DEFAULT_TAXONOMY.get(category, ["Outros"])


def is_image_file(extension: str) -> bool:
    """Check if a file extension is a supported image format."""
    return extension.lower() in IMAGE_EXTENSIONS


def format_category_list() -> str:
    """Format the taxonomy as a string for LLM prompts."""
    lines = []
    for cat, subcats in DEFAULT_TAXONOMY.items():
        lines.append(f"- {cat}: {', '.join(subcats)}")
    return "\n".join(lines)
