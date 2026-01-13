# ========================================================================
# AI File Sorter - Full Workflow Orchestrator v3
# ORGANIZA TODOS OS ARQUIVOS (RECURSIVO)
# ========================================================================

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

# -------------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------------
$DefaultDestination = "\\Rio01p-nasuni01\Cargas_RM\NewFolder\Teste-NASUNI"

# -------------------------------------------------------------------------
# Banner
# -------------------------------------------------------------------------
Clear-Host
Write-Host ""
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host "         AI FILE SORTER - WORKFLOW AUTOMATIZADO v3           " -ForegroundColor White
Write-Host "           (ORGANIZA TODOS OS ARQUIVOS)                      " -ForegroundColor Yellow
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host ""

# -------------------------------------------------------------------------
# ETAPA 1: DOWNLOAD DO SHAREPOINT
# -------------------------------------------------------------------------
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ETAPA 1: DOWNLOAD DO SHAREPOINT" -ForegroundColor White  
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$DownloaderScript = Join-Path $ScriptDir "sharepoint_downloader.ps1"

if (Test-Path $DownloaderScript) {
    & $DownloaderScript
    Write-Host ""
    Write-Host "[OK] Download finalizado!" -ForegroundColor Green
}
else {
    Write-Host "[ERRO] Script de download nao encontrado: $DownloaderScript" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit
}

# -------------------------------------------------------------------------
# Detectar pasta baixada
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "Detectando pasta baixada..." -ForegroundColor Yellow

$TargetFolder = [string]::Empty

$apoPath = Join-Path $DefaultDestination "APO-Deliver"
if (Test-Path -LiteralPath $apoPath) {
    $TargetFolder = $apoPath
    Write-Host "[OK] Encontrado: $TargetFolder" -ForegroundColor Green
}
elseif (Test-Path -LiteralPath $DefaultDestination) {
    $TargetFolder = $DefaultDestination
    Write-Host "[OK] Usando destino: $TargetFolder" -ForegroundColor Green
}
else {
    Write-Host "Digite o caminho da pasta baixada:" -ForegroundColor White
    $userInput = Read-Host "Caminho"
    $TargetFolder = $userInput.Trim()
}

if ([string]::IsNullOrWhiteSpace($TargetFolder) -or -not (Test-Path -LiteralPath $TargetFolder)) {
    Write-Host "[ERRO] Pasta invalida!" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit
}

Write-Host ""
Write-Host "Pasta alvo: $TargetFolder" -ForegroundColor Cyan

# -------------------------------------------------------------------------
# ETAPA 2: ANALISE
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ETAPA 2: ANALISE DE PASTAS" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$allFiles = @(Get-ChildItem -LiteralPath $TargetFolder -Recurse -File -Force -ErrorAction SilentlyContinue)
$allFolders = @(Get-ChildItem -LiteralPath $TargetFolder -Recurse -Directory -Force -ErrorAction SilentlyContinue)

$totalSize = ($allFiles | Measure-Object -Property Length -Sum).Sum
$sizeGB = [math]::Round($totalSize / 1GB, 2)
$sizeMB = [math]::Round($totalSize / 1MB, 2)
$sizeStr = if ($sizeGB -ge 1) { "$sizeGB GB" } else { "$sizeMB MB" }

$longPaths = @($allFiles | Where-Object { $_.FullName.Length -gt 260 })

Write-Host "Pastas: $($allFolders.Count)" -ForegroundColor White
Write-Host "Arquivos: $($allFiles.Count)" -ForegroundColor White
Write-Host "Tamanho: $sizeStr" -ForegroundColor White
if ($longPaths.Count -gt 0) {
    Write-Host "Caminhos longos: $($longPaths.Count)" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "[OK] Analise concluida!" -ForegroundColor Green

# -------------------------------------------------------------------------
# ETAPA 3: ORGANIZACAO (TODOS OS ARQUIVOS PARA PASTA RAIZ CATEGORIZADA)
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ETAPA 3: ORGANIZACAO AUTOMATICA" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Mapeamento de extensoes
$catMap = @{
    '.doc' = 'Documentos'; '.docx' = 'Documentos'; '.odt' = 'Documentos'; '.txt' = 'Documentos'; '.rtf' = 'Documentos'
    '.pdf' = 'PDFs'
    '.xls' = 'Planilhas'; '.xlsx' = 'Planilhas'; '.csv' = 'Planilhas'; '.ods' = 'Planilhas'
    '.ppt' = 'Apresentacoes'; '.pptx' = 'Apresentacoes'; '.odp' = 'Apresentacoes'
    '.jpg' = 'Imagens'; '.jpeg' = 'Imagens'; '.png' = 'Imagens'; '.gif' = 'Imagens'; '.bmp' = 'Imagens'; '.tiff' = 'Imagens'; '.webp' = 'Imagens'; '.svg' = 'Imagens'
    '.dwg' = 'CAD'; '.dxf' = 'CAD'; '.dgn' = 'CAD'
    '.rvt' = 'BIM'; '.rfa' = 'BIM'; '.ifc' = 'BIM'
    '.nwd' = 'Navisworks'; '.nwc' = 'Navisworks'; '.nwf' = 'Navisworks'
    '.mp4' = 'Videos'; '.avi' = 'Videos'; '.mkv' = 'Videos'; '.mov' = 'Videos'; '.wmv' = 'Videos'
    '.zip' = 'Compactados'; '.rar' = 'Compactados'; '.7z' = 'Compactados'; '.tar' = 'Compactados'; '.gz' = 'Compactados'
    '.py' = 'Codigo'; '.js' = 'Codigo'; '.html' = 'Codigo'; '.css' = 'Codigo'; '.ps1' = 'Codigo'; '.bat' = 'Codigo'
    '.json' = 'Dados'; '.xml' = 'Dados'; '.yaml' = 'Dados'; '.yml' = 'Dados'; '.ini' = 'Dados'
}

Write-Host "Arquivos para organizar: $($allFiles.Count)" -ForegroundColor White
Write-Host ""

$moved = 0
$skipped = 0
$errors = 0
$counter = 0

foreach ($file in $allFiles) {
    $counter++
    $ext = $file.Extension.ToLower()
    
    # Determinar categoria
    $cat = "Outros"
    if ($catMap.ContainsKey($ext)) { $cat = $catMap[$ext] }
    
    # Criar pasta categoria NA RAIZ
    $catFolder = Join-Path $TargetFolder $cat
    if (-not (Test-Path -LiteralPath $catFolder)) {
        New-Item -ItemType Directory -Path $catFolder -Force | Out-Null
    }
    
    # Destino - adicionar numero se arquivo ja existe
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $extension = $file.Extension
    $destFile = Join-Path $catFolder $file.Name
    
    # Se arquivo ja existe, adicionar sufixo
    $suffix = 1
    while (Test-Path -LiteralPath $destFile) {
        $newName = "${baseName}_${suffix}${extension}"
        $destFile = Join-Path $catFolder $newName
        $suffix++
    }
    
    try {
        # Verificar se arquivo ja esta na pasta certa
        if ($file.DirectoryName -eq $catFolder) {
            $skipped++
        }
        else {
            Move-Item -LiteralPath $file.FullName -Destination $destFile -Force -ErrorAction Stop
            $moved++
            
            # Mostrar progresso a cada 50 arquivos
            if ($moved % 50 -eq 0) {
                Write-Host "  Progresso: $moved movidos..." -ForegroundColor Gray
            }
        }
    }
    catch {
        $errors++
        Write-Host "  [ERRO] $($file.Name): $_" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "RESULTADO:" -ForegroundColor Cyan
Write-Host "  Movidos: $moved" -ForegroundColor Green
Write-Host "  Ja organizados: $skipped" -ForegroundColor Gray
Write-Host "  Erros: $errors" -ForegroundColor $(if ($errors -gt 0) { "Red" }else { "Gray" })

# -------------------------------------------------------------------------
# Limpar pastas vazias
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "Limpando pastas vazias..." -ForegroundColor Yellow

$emptyRemoved = 0
do {
    $emptyFolders = @(Get-ChildItem -LiteralPath $TargetFolder -Recurse -Directory -Force -ErrorAction SilentlyContinue | 
        Where-Object { 
            $_.FullName -notmatch "\\(Documentos|PDFs|Planilhas|Apresentacoes|Imagens|CAD|BIM|Navisworks|Videos|Compactados|Codigo|Dados|Outros)$" -and
            @(Get-ChildItem -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue).Count -eq 0 
        })
    
    foreach ($ef in $emptyFolders) {
        try {
            Remove-Item -LiteralPath $ef.FullName -Force -ErrorAction Stop
            $emptyRemoved++
        }
        catch {}
    }
} while ($emptyFolders.Count -gt 0)

Write-Host "  Pastas vazias removidas: $emptyRemoved" -ForegroundColor Gray
Write-Host ""
Write-Host "[OK] Organizacao concluida!" -ForegroundColor Green

# -------------------------------------------------------------------------
# FINALIZADO
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host " WORKFLOW CONCLUIDO COM SUCESSO!" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host ""
Write-Host "Pasta organizada: $TargetFolder" -ForegroundColor Cyan
Write-Host ""

# Listar categorias criadas
$categories = Get-ChildItem -LiteralPath $TargetFolder -Directory -Force -ErrorAction SilentlyContinue | 
Where-Object { $catMap.Values -contains $_.Name -or $_.Name -eq "Outros" }

Write-Host "Categorias criadas:" -ForegroundColor Cyan
foreach ($c in $categories) {
    $count = @(Get-ChildItem -LiteralPath $c.FullName -File -Force -ErrorAction SilentlyContinue).Count
    Write-Host "  $($c.Name): $count arquivos" -ForegroundColor White
}

Write-Host ""

# Notificacao sonora
try {
    [System.Console]::Beep(800, 200)
    [System.Console]::Beep(1000, 200)
    [System.Console]::Beep(1200, 400)
}
catch {}

Read-Host "Pressione Enter para fechar"
