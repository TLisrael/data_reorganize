# ========================================================================
# AI File Sorter - Full Workflow Orchestrator v5
# ORGANIZA TODOS OS ARQUIVOS (RECURSIVO)
# COM SUPORTE A LONG PATH (> 260 caracteres)
# ========================================================================
# ========================================================================

param(
    [string]$ConfigPath
)

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

# -------------------------------------------------------------------------
# Load Windows Forms for dialogs
# -------------------------------------------------------------------------
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

# -------------------------------------------------------------------------
# FUNCOES HELPER PARA LONG PATH
# -------------------------------------------------------------------------

# Verifica se robocopy existe
$script:RobocopyAvailable = $null
function Test-RobocopyAvailable {
    if ($null -eq $script:RobocopyAvailable) {
        $script:RobocopyAvailable = (Get-Command "robocopy.exe" -ErrorAction SilentlyContinue) -ne $null
    }
    return $script:RobocopyAvailable
}

# Move arquivo com suporte a Long Path
function Move-ItemSafe {
    param(
        [string]$Source,
        [string]$Destination,
        [switch]$Force
    )
    
    $sourceLen = $Source.Length
    $destLen = $Destination.Length
    
    # Se ambos os caminhos sao curtos, usar Move-Item normal
    if ($sourceLen -le 250 -and $destLen -le 250) {
        Move-Item -LiteralPath $Source -Destination $Destination -Force:$Force -ErrorAction Stop
        return @{ Success = $true; Method = "Normal" }
    }
    
    # Tentar com Move-Item usando -LiteralPath (PowerShell 5.1+ pode lidar)
    try {
        Move-Item -LiteralPath $Source -Destination $Destination -Force:$Force -ErrorAction Stop
        return @{ Success = $true; Method = "LiteralPath" }
    }
    catch {
        # Fallback: usar robocopy para mover (se disponivel)
        if (Test-RobocopyAvailable) {
            try {
                $sourceDir = Split-Path $Source -Parent
                $sourceFile = Split-Path $Source -Leaf
                $destDir = Split-Path $Destination -Parent
                $destFile = Split-Path $Destination -Leaf
                
                # Garantir que pasta destino existe
                if (-not (Test-Path -LiteralPath $destDir)) {
                    New-Item -ItemType Directory -Path $destDir -Force | Out-Null
                }
                
                # Usar robocopy para mover (suporta long paths)
                $robocopyResult = & robocopy.exe $sourceDir $destDir $sourceFile /MOV /R:1 /W:1 /NFL /NDL /NJH /NJS 2>&1
                $exitCode = $LASTEXITCODE
                
                # Robocopy exit codes: 0-7 = success
                if ($exitCode -le 7) {
                    # Se nome diferente, renomear
                    if ($sourceFile -ne $destFile) {
                        $tempPath = Join-Path $destDir $sourceFile
                        if (Test-Path -LiteralPath $tempPath) {
                            Rename-Item -LiteralPath $tempPath -NewName $destFile -Force
                        }
                    }
                    return @{ Success = $true; Method = "Robocopy" }
                }
                return @{ Success = $false; Method = "Robocopy"; Error = "Exit code: $exitCode" }
            }
            catch {
                return @{ Success = $false; Method = "Robocopy"; Error = $_.Exception.Message }
            }
        }
        else {
            return @{ Success = $false; Method = "None"; Error = "Move-Item falhou e robocopy nao disponivel" }
        }
    }
}

# Verifica se caminho eh longo
function Test-LongPath {
    param([string]$Path)
    return $Path.Length -gt 260
}

# -------------------------------------------------------------------------
# Banner
# -------------------------------------------------------------------------
Clear-Host
Write-Host ""
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host "         AI FILE SORTER - WORKFLOW AUTOMATIZADO v4           " -ForegroundColor White
Write-Host "           (ORGANIZA TODOS OS ARQUIVOS)                      " -ForegroundColor Yellow
Write-Host "================================================================" -ForegroundColor Magenta
Write-Host ""

# -------------------------------------------------------------------------
# ETAPA 0: SELECIONAR PASTA DE DESTINO
# -------------------------------------------------------------------------
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CONFIGURACAO INICIAL" -ForegroundColor White  
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Selecione a pasta de DESTINO para os arquivos..." -ForegroundColor Yellow
Write-Host ""

# Create and show folder browser dialog
$folderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog
$folderBrowser.Description = "Selecione a pasta de DESTINO onde os arquivos serao salvos e organizados"
$folderBrowser.RootFolder = [System.Environment+SpecialFolder]::Desktop
$folderBrowser.ShowNewFolderButton = $true

$dialogResult = $folderBrowser.ShowDialog()

if ($dialogResult -ne [System.Windows.Forms.DialogResult]::OK) {
    Write-Host "[CANCELADO] Nenhuma pasta selecionada." -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit
}

$DestinationPath = $folderBrowser.SelectedPath
Write-Host "[OK] Pasta de destino: $DestinationPath" -ForegroundColor Green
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
    # Pass the destination path to the downloader
    & $DownloaderScript -DestinationPath $DestinationPath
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

# Check for APO-Deliver in the user-selected destination
$apoPath = Join-Path $DestinationPath "APO-Deliver"
if (Test-Path -LiteralPath $apoPath) {
    $TargetFolder = $apoPath
    Write-Host "[OK] Encontrado: $TargetFolder" -ForegroundColor Green
}
elseif (Test-Path -LiteralPath $DestinationPath) {
    $TargetFolder = $DestinationPath
    Write-Host "[OK] Usando destino: $TargetFolder" -ForegroundColor Green
}
else {
    Write-Host "[ERRO] Pasta de destino nao encontrada!" -ForegroundColor Red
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

# Mapeamento de extensoes -> pasta (baseado na extensao em maiusculas)
$catMap = @{}
$configLoaded = $false

# Tentar carregar do ConfigPath se fornecido
if (-not [string]::IsNullOrEmpty($ConfigPath) -and (Test-Path $ConfigPath)) {
    try {
        Write-Host "Carregando configuracoes de: $ConfigPath" -ForegroundColor Cyan
        # Força UTF8 para evitar problemas de enconding em caracteres acentuados
        $jsonContent = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8
        $configData = $jsonContent | ConvertFrom-Json
        
        if ($configData.category_mapping) {
            $mapping = $configData.category_mapping
            # Iterar sobre propriedades do PSObject
            foreach ($key in $mapping.PSObject.Properties.Name) {
                $catMap[$key] = $mapping.$key
            }
            $configLoaded = $true
            Write-Host "  [OK] Mapeamento de categorias carregado do arquivo JSON." -ForegroundColor Green
            Write-Host "       Total de extensoes mapeadas: $($catMap.Count)" -ForegroundColor Gray
        }
    }
    catch {
        Write-Host "  [AVISO] Falha ao ler config JSON: $_" -ForegroundColor Yellow
        Write-Host "          Usando mapeamento padrao." -ForegroundColor DarkGray
    }
}

# Fallback se nao carregou
if (-not $configLoaded) {
    Write-Host "Usando mapeamento padrao (Hardcoded)..." -ForegroundColor DarkGray
    $catMap = @{
        # Imagens
        '.jpg' = 'JPG'; '.jpeg' = 'JPG'; '.png' = 'JPG'; '.gif' = 'JPG'; '.bmp' = 'JPG'; '.tiff' = 'JPG'; '.webp' = 'JPG'; '.svg' = 'JPG'
        # Documentos Word
        '.doc' = 'DOC'; '.docx' = 'DOC'; '.odt' = 'DOC'; '.rtf' = 'DOC'
        # CAD
        '.dwg' = 'DWG'; '.dxf' = 'DWG'; '.dgn' = 'DWG'
        # PDFs
        '.pdf' = 'PDF'
        # Navisworks
        '.nwd' = 'NWD'; '.nwc' = 'NWD'; '.nwf' = 'NWD'
        # Planilhas Excel
        '.xlsx' = 'XLSX'; '.xls' = 'XLSX'; '.xlsm' = 'XLSX'; '.csv' = 'XLSX'; '.ods' = 'XLSX'
        # Apresentacoes
        '.ppt' = 'PPT'; '.pptx' = 'PPT'; '.odp' = 'PPT'
        # BIM/Revit
        '.rvt' = 'RVT'; '.rfa' = 'RVT'; '.ifc' = 'RVT'
        # Videos
        '.mp4' = 'MP4'; '.avi' = 'MP4'; '.mkv' = 'MP4'; '.mov' = 'MP4'; '.wmv' = 'MP4'
        # Compactados
        '.zip' = 'ZIP'; '.rar' = 'ZIP'; '.7z' = 'ZIP'; '.tar' = 'ZIP'; '.gz' = 'ZIP'
        # Texto
        '.txt' = 'TXT'
    }
}

Write-Host "Arquivos para organizar: $($allFiles.Count)" -ForegroundColor White
Write-Host ""

# -------------------------------------------------------------------------
# SISTEMA DE LOG (com timestamp para nao sobrescrever)
# -------------------------------------------------------------------------
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logFileName = "Log_Organizacao_$timestamp.txt"
$logPath = Join-Path $TargetFolder $logFileName
$logLines = @()
$logLines += "================================================================"
$logLines += " LOG DE ORGANIZACAO - $(Get-Date -Format 'dd/MM/yyyy HH:mm:ss')"
$logLines += " Pasta: $TargetFolder"
$logLines += "================================================================"
$logLines += ""

# -------------------------------------------------------------------------
# PASTA PARA ARQUIVOS DUPLICADOS
# -------------------------------------------------------------------------
$duplicadosFolder = Join-Path $TargetFolder "_Duplicados"

# -------------------------------------------------------------------------
# ORGANIZACAO (todos os arquivos)
# -------------------------------------------------------------------------
Write-Host "Organizando $($allFiles.Count) arquivos..." -ForegroundColor White
Write-Host ""

$moved = 0
$skipped = 0
$movedToDuplicados = 0
$movedToLongPath = 0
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
    
    # Verificar destino
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $extension = $file.Extension
    $destFile = Join-Path $catFolder $file.Name
    $status = ""
    
    # Verificar se arquivo ja esta na pasta certa
    if ($file.DirectoryName -eq $catFolder) {
        $skipped++
        $logLines += "[JA ORGANIZADO] $($file.Name)"
        $logLines += "  Categoria: $cat"
        $logLines += ""
        continue
    }
    
    # Verificar se arquivo ja existe no destino
    if (Test-Path -LiteralPath $destFile) {
        $isDuplicate = $false
        $sHash = ""
        
        # 1. Comparar TAMANHO (muito mais rapido que ler o arquivo todo)
        try {
            $srcSize = $file.Length
            $destSize = (Get-Item -LiteralPath $destFile).Length
            
            if ($srcSize -eq $destSize) {
                # 2. Tamanhos iguais -> Comparar HASH MD5
                $sHash = (Get-FileHash -LiteralPath $file.FullName -Algorithm MD5).Hash
                $dHash = (Get-FileHash -LiteralPath $destFile -Algorithm MD5).Hash
                
                if ($sHash -eq $dHash) {
                    $isDuplicate = $true
                }
            }
            # Se tamanhos diferentes, com certeza sao arquivos diferentes
        }
        catch {
            # Em caso de erro de leitura (permissao, etc), tratar como diferente para nao perder nada
            Write-Host "  [AVISO] Erro ao comparar arquivos, tratando como diferente: $_" -ForegroundColor DarkGray
        }

        if ($isDuplicate) {
            # CONTEUDO IDENTICO = Duplicata real!
            if (-not (Test-Path -LiteralPath $duplicadosFolder)) {
                New-Item -ItemType Directory -Path $duplicadosFolder -Force | Out-Null
            }
            $destDup = Join-Path $duplicadosFolder $file.Name
            $dupSuffix = 1
            # Limite de segurança para evitar loop infinito
            while ((Test-Path -LiteralPath $destDup) -and ($dupSuffix -lt 1000)) {
                $destDup = Join-Path $duplicadosFolder "${baseName}_dup${dupSuffix}${extension}"
                $dupSuffix++
            }
            
            # Usar Move-ItemSafe para garantir que funcione com Long Paths
            $moveDupResult = Move-ItemSafe -Source $file.FullName -Destination $destDup -Force
            
            if ($moveDupResult.Success) {
                $movedToDuplicados++
                $logLines += "[DUPLICADO REAL] $($file.Name)"
                $logLines += "  Hash MD5: $sHash"
                $logLines += "  Metodo: $($moveDupResult.Method)"
                $logLines += "  Igual a: $destFile"
                $logLines += "  Movido para: $destDup"
                $logLines += ""
                continue
            } else {
                $errors++
                $logLines += "[ERRO DUPLICADA] $($file.Name)"
                $logLines += "  Erro movendo duplicata: $($moveDupResult.Error)"
                $logLines += ""
                continue
            }
        }
        else {
            # CONTEUDO DIFERENTE = Renomear com sufixo
            $suffix = 1
            $newDestFile = $destFile
            # Limite de segurança
            while ((Test-Path -LiteralPath $newDestFile) -and ($suffix -lt 1000)) {
                $newName = "${baseName}_${suffix}${extension}"
                $newDestFile = Join-Path $catFolder $newName
                $suffix++
            }
            $destFile = $newDestFile
            # $status ja sera atualizado na movimentacao principal
            $status = " (renomeado para $([System.IO.Path]::GetFileName($newDestFile)))"
        }
    }
    
    # -------------------------------------------------------------------------
    # MOVER ARQUIVO (com suporte a Long Path)
    # -------------------------------------------------------------------------
    $isLongPath = (Test-LongPath $file.FullName) -or (Test-LongPath $destFile)
    $pathLen = $file.FullName.Length
    
    try {
        if ($isLongPath) {
            # Usar funcao segura para Long Path
            $moveResult = Move-ItemSafe -Source $file.FullName -Destination $destFile -Force
            if (-not $moveResult.Success) {
                throw "Falha ao mover - Metodo: $($moveResult.Method), Erro: $($moveResult.Error)"
            }
            $moved++
            $logLines += "[MOVIDO - LONG PATH] $($file.Name)$status"
            $logLines += "  Categoria: $cat"
            $logLines += "  Metodo: $($moveResult.Method)"
            $logLines += "  Origem ($pathLen chars): $($file.FullName)"
            $logLines += "  Destino: $destFile"
            $logLines += ""
        }
        else {
            Move-Item -LiteralPath $file.FullName -Destination $destFile -Force -ErrorAction Stop
            $moved++
            $logLines += "[MOVIDO] $($file.Name)$status"
            $logLines += "  Categoria: $cat"
            $logLines += "  Destino: $destFile"
            $logLines += ""
        }
        
        # Mostrar progresso a cada 50 arquivos
        if ($moved % 50 -eq 0) {
            Write-Host "  Progresso: $moved movidos..." -ForegroundColor Gray
        }
    }
    catch {
        # Se falhou e eh Long Path, tentar mover para pasta especial
        if ($isLongPath) {
            try {
                $longPathFolder = Join-Path $TargetFolder "_CaminhosLongos"
                if (-not (Test-Path -LiteralPath $longPathFolder)) {
                    New-Item -ItemType Directory -Path $longPathFolder -Force | Out-Null
                }
                
                # Gerar nome curto mantendo referencia
                $shortName = $file.Name
                $wasShortened = $false
                if ($shortName.Length -gt 100) {
                    # Gerar hash curto para identificacao unica
                    $hashBytes = [System.Text.Encoding]::UTF8.GetBytes($file.FullName)
                    $md5 = [System.Security.Cryptography.MD5]::Create()
                    $hashResult = $md5.ComputeHash($hashBytes)
                    $shortHash = [BitConverter]::ToString($hashResult).Replace("-", "").Substring(0, 8)
                    $shortName = $shortName.Substring(0, 40) + "_" + $shortHash + $extension
                    $wasShortened = $true
                }
                
                $longDest = Join-Path $longPathFolder $shortName
                $lpSuffix = 1
                while ((Test-Path -LiteralPath $longDest) -and ($lpSuffix -lt 1000)) {
                    $shortBase = [System.IO.Path]::GetFileNameWithoutExtension($shortName)
                    $longDest = Join-Path $longPathFolder "${shortBase}_${lpSuffix}${extension}"
                    $lpSuffix++
                }
                
                $moveResult = Move-ItemSafe -Source $file.FullName -Destination $longDest -Force
                if ($moveResult.Success) {
                    $movedToLongPath++
                    $logLines += "[LONG PATH] $($file.Name)"
                    $logLines += "  Caminho original ($pathLen chars): $($file.FullName)"
                    $logLines += "  Movido para: $longDest"
                    if ($wasShortened) {
                        $logLines += "  ATENCAO: Nome foi encurtado!"
                    }
                    $logLines += ""
                    
                    # Salvar mapeamento se nome foi encurtado
                    if ($wasShortened) {
                        $mappingFile = Join-Path $longPathFolder "_mapeamento_nomes.txt"
                        $mappingLine = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') | $shortName | $($file.FullName)"
                        Add-Content -Path $mappingFile -Value $mappingLine -Encoding UTF8
                    }
                    continue
                }
                else {
                    throw "Fallback para _CaminhosLongos falhou: $($moveResult.Error)"
                }
            }
            catch {
                # Log do erro do fallback
                $logLines += "[ERRO FALLBACK] $($file.Name)"
                $logLines += "  Erro: $_"
                $logLines += ""
            }
        }
        
        $errors++
        $logLines += "[ERRO] $($file.Name)"
        $logLines += "  Caminho ($pathLen chars): $($file.FullName)"
        $logLines += "  Motivo: $_"
        $logLines += ""
        Write-Host "  [ERRO] $($file.Name): $_" -ForegroundColor Red
    }
}

# Resumo no log
$logLines += "================================================================"
$logLines += " RESUMO"
$logLines += "================================================================"
$logLines += "Total de arquivos: $($allFiles.Count)"
$logLines += "Movidos: $moved"
$logLines += "Ja organizados: $skipped"
$logLines += "Movidos para _Duplicados: $movedToDuplicados"
$logLines += "Movidos para _CaminhosLongos: $movedToLongPath"
$logLines += "Erros: $errors"
$logLines += "================================================================"

# Salvar log
$logLines | Out-File -FilePath $logPath -Encoding UTF8 -Force
Write-Host "  Log salvo: $logFileName" -ForegroundColor Gray

Write-Host ""
Write-Host "RESULTADO:" -ForegroundColor Cyan
Write-Host "  Movidos: $moved" -ForegroundColor Green
Write-Host "  Ja organizados: $skipped" -ForegroundColor Gray
Write-Host "  Movidos para _Duplicados: $movedToDuplicados" -ForegroundColor Yellow
if ($movedToLongPath -gt 0) {
    Write-Host "  Movidos para _CaminhosLongos: $movedToLongPath" -ForegroundColor Magenta
}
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
            $_.FullName -notmatch "\\(JPG|DOC|DWG|PDF|NWD|XLSX|PPT|RVT|MP4|ZIP|TXT|_Duplicados|_CaminhosLongos|Outros)$" -and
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
# ETAPA 4: GERAR DASHBOARD COM GRAFICOS
# -------------------------------------------------------------------------
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ETAPA 4: GERANDO DASHBOARD" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Coletar estatisticas finais
$finalFiles = @(Get-ChildItem -LiteralPath $TargetFolder -Recurse -File -Force -ErrorAction SilentlyContinue)
$categoryStats = @{}
$extensionStats = @{}
$top10Largest = @()
$top10Smallest = @()

foreach ($f in $finalFiles) {
    $parentName = (Split-Path $f.DirectoryName -Leaf)
    if (-not $categoryStats.ContainsKey($parentName)) {
        $categoryStats[$parentName] = @{ Count = 0; Size = [long]0 }
    }
    $categoryStats[$parentName].Count++
    $categoryStats[$parentName].Size += $f.Length
    
    $ext = $f.Extension.ToLower()
    if (-not [string]::IsNullOrWhiteSpace($ext)) {
        if (-not $extensionStats.ContainsKey($ext)) {
            $extensionStats[$ext] = 0
        }
        $extensionStats[$ext]++
    }
}

# Top 10 maiores e menores
$top10Largest = $finalFiles | Sort-Object Length -Descending | Select-Object -First 10
$top10Smallest = $finalFiles | Where-Object { $_.Length -gt 0 } | Sort-Object Length | Select-Object -First 10

# Preparar dados para JavaScript
$catLabels = ($categoryStats.Keys | ForEach-Object { "'$_'" }) -join ","
$catCounts = ($categoryStats.Values | ForEach-Object { $_.Count }) -join ","
$catSizes = ($categoryStats.Values | ForEach-Object { [math]::Round($_.Size / 1MB, 2) }) -join ","

$extTop10 = $extensionStats.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 10
$extLabels = ($extTop10 | ForEach-Object { "'$($_.Key)'" }) -join ","
$extCounts = ($extTop10 | ForEach-Object { $_.Value }) -join ","

$largestNames = ($top10Largest | ForEach-Object { "'$($_.Name.Substring(0, [Math]::Min(25, $_.Name.Length)))...'" }) -join ","
$largestSizes = ($top10Largest | ForEach-Object { [math]::Round($_.Length / 1MB, 2) }) -join ","

# Calcular tamanho total
$totalSizeBytes = ($finalFiles | Measure-Object -Property Length -Sum).Sum
$totalSizeGB = [math]::Round($totalSizeBytes / 1GB, 2)
$totalSizeMB = [math]::Round($totalSizeBytes / 1MB, 2)
$displaySize = if ($totalSizeGB -ge 1) { "$totalSizeGB GB" } else { "$totalSizeMB MB" }

# Gerar HTML do Dashboard
$timestamp = Get-Date -Format "dd/MM/yyyy HH:mm"
$reportPath = Join-Path $TargetFolder "Dashboard_Organizacao.html"

$htmlContent = @"
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard - AI File Sorter</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        h1 {
            text-align: center;
            font-size: 2.5em;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .subtitle { text-align: center; color: #888; margin-bottom: 30px; }
        .stats-row {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            border: 1px solid rgba(255,255,255,0.1);
            transition: transform 0.3s;
        }
        .stat-card:hover { transform: translateY(-5px); }
        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .stat-label { color: #888; margin-top: 5px; }
        .charts-row {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .chart-card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
        }
        .chart-title {
            font-size: 1.2em;
            margin-bottom: 15px;
            color: #00d4ff;
        }
        .table-container {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
            margin-bottom: 20px;
        }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.1); }
        th { color: #00d4ff; }
        tr:hover { background: rgba(255,255,255,0.05); }
        .footer { text-align: center; color: #666; margin-top: 30px; padding: 20px; }
        .size-bar {
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            height: 8px;
            border-radius: 4px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Dashboard de Organizacao</h1>
        <p class="subtitle">Gerado em: $timestamp | Pasta: $TargetFolder</p>
        
        <!-- Stats Cards -->
        <div class="stats-row">
            <div class="stat-card">
                <div class="stat-value">$($finalFiles.Count)</div>
                <div class="stat-label">Total de Arquivos</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">$($categoryStats.Count)</div>
                <div class="stat-label">Categorias</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">$displaySize</div>
                <div class="stat-label">Tamanho Total</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">$moved</div>
                <div class="stat-label">Arquivos Movidos</div>
            </div>
        </div>
        
        <!-- Charts -->
        <div class="charts-row">
            <div class="chart-card">
                <div class="chart-title">📁 Arquivos por Categoria</div>
                <canvas id="categoryChart"></canvas>
            </div>
            <div class="chart-card">
                <div class="chart-title">📊 Tamanho por Categoria (MB)</div>
                <canvas id="sizeChart"></canvas>
            </div>
        </div>
        
        <div class="charts-row">
            <div class="chart-card">
                <div class="chart-title">📄 Top 10 Extensoes</div>
                <canvas id="extensionChart"></canvas>
            </div>
            <div class="chart-card">
                <div class="chart-title">📦 Maiores Arquivos (MB)</div>
                <canvas id="largestChart"></canvas>
            </div>
        </div>
        
        <!-- Tables -->
        <div class="table-container">
            <div class="chart-title">🏆 Top 10 Maiores Arquivos</div>
            <table>
                <tr><th>#</th><th>Arquivo</th><th>Tamanho</th><th>Categoria</th></tr>
"@

$rank = 1
foreach ($f in $top10Largest) {
    $sizeMB = [math]::Round($f.Length / 1MB, 2)
    $catName = Split-Path $f.DirectoryName -Leaf
    $htmlContent += "<tr><td>$rank</td><td>$($f.Name)</td><td>$sizeMB MB</td><td>$catName</td></tr>`n"
    $rank++
}

$htmlContent += @"
            </table>
        </div>
        
        <div class="table-container">
            <div class="chart-title">🔻 Top 10 Menores Arquivos</div>
            <table>
                <tr><th>#</th><th>Arquivo</th><th>Tamanho</th><th>Categoria</th></tr>
"@

$rank = 1
foreach ($f in $top10Smallest) {
    $sizeKB = [math]::Round($f.Length / 1KB, 2)
    $catName = Split-Path $f.DirectoryName -Leaf
    $htmlContent += "<tr><td>$rank</td><td>$($f.Name)</td><td>$sizeKB KB</td><td>$catName</td></tr>`n"
    $rank++
}

$htmlContent += @"
            </table>
        </div>
        
        <div class="footer">
            <p>AI File Sorter - Workflow Automatizado | Wood PLC</p>
        </div>
    </div>
    
    <script>
        const colors = ['#00d4ff', '#7b2cbf', '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7', '#dfe6e9', '#fd79a8', '#a29bfe'];
        
        // Category Chart (Doughnut)
        new Chart(document.getElementById('categoryChart'), {
            type: 'doughnut',
            data: {
                labels: [$catLabels],
                datasets: [{
                    data: [$catCounts],
                    backgroundColor: colors,
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'right', labels: { color: '#fff' } }
                }
            }
        });
        
        // Size Chart (Bar)
        new Chart(document.getElementById('sizeChart'), {
            type: 'bar',
            data: {
                labels: [$catLabels],
                datasets: [{
                    label: 'Tamanho (MB)',
                    data: [$catSizes],
                    backgroundColor: colors,
                    borderRadius: 5
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { ticks: { color: '#888' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                    x: { ticks: { color: '#888' }, grid: { display: false } }
                }
            }
        });
        
        // Extension Chart (Horizontal Bar)
        new Chart(document.getElementById('extensionChart'), {
            type: 'bar',
            data: {
                labels: [$extLabels],
                datasets: [{
                    label: 'Quantidade',
                    data: [$extCounts],
                    backgroundColor: '#00d4ff',
                    borderRadius: 5
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { color: '#888' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                    y: { ticks: { color: '#888' }, grid: { display: false } }
                }
            }
        });
        
        // Largest Files Chart
        new Chart(document.getElementById('largestChart'), {
            type: 'bar',
            data: {
                labels: [$largestNames],
                datasets: [{
                    label: 'Tamanho (MB)',
                    data: [$largestSizes],
                    backgroundColor: 'rgba(123, 44, 191, 0.8)',
                    borderRadius: 5
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { color: '#888' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                    y: { ticks: { color: '#888', font: { size: 10 } }, grid: { display: false } }
                }
            }
        });
    </script>
</body>
</html>
"@

$htmlContent | Out-File -FilePath $reportPath -Encoding UTF8 -Force
Write-Host "[OK] Dashboard gerado: Dashboard_Organizacao.html" -ForegroundColor Green

# Abrir no navegador
Write-Host "Abrindo dashboard no navegador..." -ForegroundColor Yellow
Start-Process $reportPath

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

