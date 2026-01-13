# AI File Sorter

**Organizador de Arquivos Inteligente com IA Local**

AI File Sorter é uma aplicação desktop multiplataforma que usa IA para organizar arquivos e sugerir nomes melhores para imagens baseado no seu conteúdo visual.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Qt6](https://img.shields.io/badge/Qt-6.5+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## ✨ Funcionalidades

- **Categorização Inteligente**: Classifica arquivos usando LLM local (LLaMa, Mistral) ou APIs remotas (OpenAI, Gemini)
- **Análise de Imagens**: Usa LLaVA para descrever conteúdo de imagens e sugerir nomes
- **Offline por Padrão**: Funciona completamente offline com modelos locais
- **Privacidade**: Nenhum arquivo é enviado para a internet
- **Modos de Categorização**: "Mais Refinado" ou "Mais Consistente"
- **Whitelists de Categorias**: Limite as categorias sugeridas
- **Visualização Prévia**: Veja como os arquivos serão organizados antes de confirmar
- **Desfazer Persistente**: Desfaça operações mesmo após fechar o app
- **Interface Moderna**: UI Qt6 com tema escuro elegante

## 🚀 Instalação

### Requisitos

- Python 3.10+
- Windows 10/11, macOS, ou Linux

### Instalação Rápida

```bash
# Clone ou baixe o projeto
cd ai_file_sorter

# Crie um ambiente virtual (recomendado)
python -m venv venv
venv\Scripts\activate  # Windows
# ou
source venv/bin/activate  # Linux/macOS

# Instale as dependências
pip install -r requirements.txt
```

### Instalação do llama-cpp-python

Para usar LLMs locais, instale o llama-cpp-python:

```bash
# Instalação básica (CPU only)
pip install llama-cpp-python

# Com suporte a GPU NVIDIA (CUDA)
CMAKE_ARGS="-DLLAMA_CUDA=on" pip install llama-cpp-python

# Windows com CUDA
$env:CMAKE_ARGS="-DLLAMA_CUDA=on"
pip install llama-cpp-python
```

## 📖 Como Usar

### Executar o Aplicativo

```bash
cd ai_file_sorter
python main.py
```

### Fluxo de Trabalho

1. **Selecione uma pasta** - Clique em "Procurar" ou arraste uma pasta
2. **Configure o modelo** - Escolha entre Mock (teste), Local, OpenAI ou Gemini
3. **Ajuste as opções** - Modo, whitelists, análise de imagens
4. **Clique em Analisar** - Os arquivos serão escaneados e categorizados
5. **Revise os resultados** - Ajuste categorias e nomes se necessário
6. **Confirme** - Os arquivos serão organizados automaticamente

### Baixar Modelos Locais

1. Vá em **Configurações → Selecionar Modelo LLM**
2. Na aba "LLM Local", selecione um modelo para baixar
3. Clique em "Baixar Selecionado"
4. Aguarde o download (pode demorar dependendo do tamanho)

#### Modelos Recomendados

| Modelo | Tamanho | Descrição |
|--------|---------|-----------|
| LLaMa 3.2 3B | ~2 GB | Rápido, bom para máquinas modestas |
| Mistral 7B | ~4.4 GB | Melhor qualidade, requer mais RAM |

### Análise de Imagens (LLaVA)

Para analisar o conteúdo de imagens, você precisa de dois arquivos:

1. **Modelo de texto LLaVA** (GGUF)
2. **Projetor de visão (mmproj)** (GGUF)

Configure os caminhos em **Configurações → Selecionar Modelo LLM → LLaVA (Imagens)**

## 📁 Estrutura do Projeto

```
ai_file_sorter/
├── main.py              # Ponto de entrada
├── requirements.txt     # Dependências
├── core/                # Lógica de negócios
│   ├── file_scanner.py  # Varredura de arquivos
│   ├── categorization.py # Motor de categorização
│   ├── file_operations.py # Operações de arquivo
│   └── taxonomy.py      # Taxonomia de categorias
├── llm/                 # Integração com LLMs
│   ├── base.py          # Interface abstrata
│   ├── local_llm.py     # LLM local (llama-cpp)
│   └── prompts.py       # Templates de prompts
├── data/                # Gerenciamento de dados
│   ├── config.py        # Configurações
│   └── database.py      # Cache SQLite
└── ui/                  # Interface Qt6
    ├── main_window.py   # Janela principal
    ├── review_dialog.py # Revisão de categorização
    └── styles.py        # Estilos/tema
```

## ⚙️ Configuração

### Variáveis de Ambiente

| Variável | Descrição |
|----------|-----------|
| `LLAVA_MODEL_URL` | URL customizada para download do modelo LLaVA |
| `LLAVA_MMPROJ_URL` | URL customizada para download do mmproj |

### Arquivos de Configuração

As configurações são salvas em:
- **Windows**: `%APPDATA%\AIFileSorter\`
- **macOS**: `~/Library/Application Support/AIFileSorter/`
- **Linux**: `~/.local/share/AIFileSorter/`

## 🔒 Privacidade

- **100% Local**: Todos os dados são processados localmente
- **Sem Telemetria**: Nenhum dado é coletado ou enviado
- **APIs Opcionais**: OpenAI/Gemini só são usados se você configurar
- **Chaves Seguras**: API keys são armazenadas localmente

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor, abra uma issue ou pull request.

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo LICENSE para detalhes.

---

Desenvolvido com ❤️ usando Python e Qt6
