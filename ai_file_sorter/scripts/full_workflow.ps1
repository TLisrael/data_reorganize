# ========================================================================
# AI File Sorter - Full Workflow Orchestrator v4
# ORGANIZA TODOS OS ARQUIVOS (RECURSIVO)
# ========================================================================

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

# -------------------------------------------------------------------------
# Load Windows Forms for dialogs
# -------------------------------------------------------------------------
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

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

