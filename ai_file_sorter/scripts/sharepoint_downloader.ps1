# ========================================================================
# Sharepoint Downloader (Legacy Fixed)
# Original Author : Thainá Israel
# Coordinator: Alan Couto
# Edited by: Renan Sant'Anna
# ========================================================================

param(
    [string]$SharePointUrl = "https://woodplc.sharepoint.com/teams/Brazil",
    [string]$FolderPath = "Shared Documents/APO - Deliver",
    [string]$DestinationPath = "\\Rio01p-nasuni01\Cargas_RM\NewFolder\Teste-NASUNI",
    [string[]]$ExcludeExtensions = @()
)

$ErrorActionPreference = "Continue"

function Write-ColorText {
    param([string]$Text, [string]$Color = "White")
    Write-Host $Text -ForegroundColor $Color
}

function Show-Banner {
    Write-Host ""
    Write-Host "================================================================" -ForegroundColor Cyan
    Write-Host "         SHAREPOINT DOWNLOAD - WOOD PLC (LEGACY)              " -ForegroundColor Cyan
    Write-Host "                    APO - Deliver                            " -ForegroundColor Cyan
    Write-Host "================================================================" -ForegroundColor Cyan
    Write-Host ""
}
    



function Download-LargeFile {
    param(
        [string]$ServerRelativeUrl,
        [string]$LocalPath,
        [long]$TotalSize
    )
    
    try {
        $ctx = Get-PnPContext
        
        # Tentativa 1: Caminho original
        $fileInfo = $null
        try {
            $fileInfo = [Microsoft.SharePoint.Client.File]::OpenBinaryDirect($ctx, $ServerRelativeUrl)
        }
        catch {
            Write-Host "   [Tentando Encode URL...] " -NoNewline -ForegroundColor DarkGray
            # Tentativa 2: Encode URI Robusto (spaces, #, %, etc)
            try {
                # [System.Uri]::EscapeUriString nao codifica '#', que quebra o link.
                # Precisamos codificar cada parte do caminho individualmente.
                $parts = $ServerRelativeUrl -split "/"
                $encodedParts = $parts | ForEach-Object { [System.Uri]::EscapeDataString($_) }
                $encodedUrl = $encodedParts -join "/"
                
                $fileInfo = [Microsoft.SharePoint.Client.File]::OpenBinaryDirect($ctx, $encodedUrl)
                Write-Host "OK!" -ForegroundColor Green
            }
            catch {
                Write-Host "Falha." -ForegroundColor Red
                Write-ColorText "   [DEBUG INFO] URL que falhou: $ServerRelativeUrl" "DarkGray"
                throw $_
            }
        }
        
        $sourceStream = $fileInfo.Stream
        
        $bufferSize = 81920 # 80KB buffer
        $buffer = New-Object byte[] $bufferSize
        $fileStream = [System.IO.File]::Create($LocalPath)
        
        $totalBytesRead = 0
        $percentComplete = 0
        
        Write-Host "   [Baixando Stream...]" -NoNewline -ForegroundColor Yellow
        
        do {
            $bytesRead = $sourceStream.Read($buffer, 0, $buffer.Length)
            if ($bytesRead -gt 0) {
                $fileStream.Write($buffer, 0, $bytesRead)
                $totalBytesRead += $bytesRead
                
                # Progress every 5%
                if ($TotalSize -gt 0) {
                    $newPercent = [math]::Floor(($totalBytesRead / $TotalSize) * 100)
                    if ($newPercent -gt $percentComplete -and $newPercent % 5 -eq 0) {
                        $percentComplete = $newPercent
                        Write-Host " $percentComplete%" -NoNewline -ForegroundColor Yellow
                    }
                }
            }
        } while ($bytesRead -gt 0)
        
        $fileStream.Close()
        $sourceStream.Close()
        Write-Host ""
        return $true
    }
    catch {
        Write-Host ""
        if ($fileStream) { $fileStream.Close() }
        if ($sourceStream) { $sourceStream.Close() }
        throw $_
    }
}

function Start-SharePointDownload {
    Show-Banner
    
    Write-ColorText "Iniciando processo (Modo Legado)..." "White"
    Write-Host ""
    
    # 0. Configuration Prompts
    # -------------------------------------------------------------------------
    Write-ColorText "CONFIGURACAO INICIAL" "Cyan"
    Write-ColorText "====================" "Cyan"
    
    $inputUrl = Read-Host "URL do Site SharePoint [$SharePointUrl]"
    if (![string]::IsNullOrWhiteSpace($inputUrl)) {
        $rawUrl = $inputUrl.Trim()
        
        # Simple heuristic to extract site root from a long URL (e.g. /teams/Brazil/...)
        if ($rawUrl -match "(https://[^/]+/(teams|sites)/[^/]+)") {
            $SharePointUrl = $matches[1]
            if ($rawUrl.Length -gt $SharePointUrl.Length) {
                Write-ColorText " > URL ajustada para a raiz do site: $SharePointUrl" "Yellow"
            }
        }
        else {
            $SharePointUrl = $rawUrl.Split('?')[0]
        }
    }
    
    $inputFolder = Read-Host "Pasta do SharePoint para baixar [$FolderPath]"
    if (![string]::IsNullOrWhiteSpace($inputFolder)) {
        $rawFolder = $inputFolder.Trim()
        
        # If user pasted a full URL, attempt to strip the site part to get relative path
        if ($rawFolder -match "^http") {
            # Remove the site URL if present
            $tempFolder = $rawFolder -replace [regex]::Escape($SharePointUrl), ""
            # Remove common library views
            $tempFolder = $tempFolder -replace "/Forms/AllItems\.aspx.*", ""
            $tempFolder = $tempFolder.Split('?')[0]
            $FolderPath = $tempFolder.Trim("/")
             
            Write-ColorText " > Caminho relativo detectado: $FolderPath" "Yellow"
        }
        else {
            $FolderPath = $rawFolder
        }
    }
    
    Write-Host ""
    Write-ColorText "Configuracao Definida:" "Gray"
    Write-ColorText "Site: $SharePointUrl" "Gray"
    Write-ColorText "Pasta: $FolderPath" "Gray"
    
    # -------------------------------------------------------------------------
    # 1. Dependency Check (Legacy Module)
    # -------------------------------------------------------------------------
    Write-Host ""
    Write-ColorText "Verificando SharePointPnPPowerShellOnline..." "Yellow"
    
    if (!(Get-Module -ListAvailable -Name SharePointPnPPowerShellOnline)) {
        Write-ColorText "Modulo legado nao encontrado. Tentando instalar..." "Cyan"
        try {
            # Legacy module install
            Install-Module -Name SharePointPnPPowerShellOnline -Scope CurrentUser -Force -AllowClobber
            Write-ColorText "Modulo instalado!" "Green"
        }
        catch {
            Write-ColorText "ERRO: Nao foi possivel instalar SharePointPnPPowerShellOnline." "Red"
            Write-ColorText "Erro: $($_.Exception.Message)" "Red"
            return
        }
    }
    else {
        Write-ColorText "Modulo legado encontrado." "Green"
    }
    
    # Update/Import
    try {
        Import-Module SharePointPnPPowerShellOnline -Force -ErrorAction Stop
        Write-ColorText "Modulo carregado com sucesso." "Green"
    }
    catch {
        Write-ColorText "Erro ao carregar modulo: $($_.Exception.Message)" "Red"
        return
    }

    # -------------------------------------------------------------------------
    # 2. Destination
    # -------------------------------------------------------------------------
    if ([string]::IsNullOrEmpty($DestinationPath)) {
        try {
            Add-Type -AssemblyName System.Windows.Forms
            $folderDialog = New-Object System.Windows.Forms.FolderBrowserDialog
            $folderDialog.Description = "Selecione a pasta Destino"
            $folderDialog.RootFolder = [System.Environment+SpecialFolder]::Desktop
            $null = $folderDialog.ShowNewFolderButton
            
            if ($folderDialog.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
                $selectedPath = $folderDialog.SelectedPath
            }
            else {
                return
            }
        }
        catch {
            Write-ColorText "Erro no dialogo. Use -DestinationPath" "Red"
            return
        }
    }
    else {
        $selectedPath = $DestinationPath
    }
    
    Write-ColorText "Destino: $selectedPath" "Green"

    # -------------------------------------------------------------------------
    # 3. Connection
    # -------------------------------------------------------------------------
    Write-Host ""
    Write-ColorText "Conectando (WebLogin)..." "Cyan"
    
    try {
        # Legacy UseWebLogin usually works without ClientId on old module
        Connect-PnPOnline -Url $SharePointUrl -UseWebLogin
        Write-ColorText "Conectado!" "Green"
    }
    catch {
        Write-ColorText "Erro na conexao: $($_.Exception.Message)" "Red"
        return
    }

    # -------------------------------------------------------------------------
    # 4. Selection & Download
    # -------------------------------------------------------------------------
    
    # Create APO-Deliver subfolder
    $apoDeliverPath = Join-Path $selectedPath "APO-Deliver"
    if (!(Test-Path $apoDeliverPath)) {
        New-Item -ItemType Directory -Path $apoDeliverPath -Force | Out-Null
    }

    $targets = @()
    
    try {
        Write-ColorText "Analisando pasta: $FolderPath" "Yellow"
        
        # Try to list folders first
        $subFolders = Get-PnPFolderItem -FolderSiteRelativeUrl $FolderPath -ItemType Folder -ErrorAction SilentlyContinue
        
        if ($subFolders.Count -gt 0) {
            Write-Host ""
            Write-ColorText "PASTAS DISPONIVEIS:" "Cyan"
            for ($i = 0; $i -lt $subFolders.Count; $i++) {
                Write-ColorText " [$($i+1)] $($subFolders[$i].Name)" "White"
            }
            Write-ColorText " [T] BAIXAR TUDO (Recursivo)" "Green"
            Write-Host ""
            
            $selection = Read-Host "Digite os numeros (ex: 1,3) ou 'T' para tudo"
            
            if ($selection -match "^t" -or $selection -match "^T") {
                $targets += $FolderPath
                Write-ColorText " > Modo selecionado: TUDO" "Green"
            }
            else {
                $indices = $selection -split "," | ForEach-Object { $_.Trim() }
                foreach ($idx in $indices) {
                    if ($idx -match "^\d+$") {
                        $i = [int]$idx - 1
                        if ($i -ge 0 -and $i -lt $subFolders.Count) {
                            $folderName = $subFolders[$i].Name
                            # Construct path manually to ensure it works with PnP
                            $fullSubPath = "$FolderPath/$folderName"
                            $targets += $fullSubPath
                            Write-ColorText " > Adicionado: $folderName" "Green"
                        }
                    }
                }
            }
        }
        else {
            Write-ColorText "Nenhuma subpasta encontrada. Baixando arquivos da raiz..." "Yellow"
            $targets += $FolderPath
        }
        
        if ($targets.Count -eq 0) {
            Write-ColorText "Nenhuma pasta selecionada. Encerrando." "Red"
            return
        }

        # --- STATS INITIALIZATION ---
        $globalStartTime = Get-Date
        $totalFilesDownloaded = 0
        $totalSkipped = 0
        $totalExcluded = 0
        $totalErrors = 0
        $totalNwdFiles = 0
        $nwdFilePaths = @()
        $totalBytesTransferred = 0
        
        # PROCESS LOOP
        foreach ($targetCtx in $targets) {
            Write-Host ""
            Write-ColorText ">>> PROCESSANDO: $targetCtx" "Magenta"
            
            try {
                Write-ColorText "Listando arquivos..." "Yellow"
                $allItems = Get-PnPFolderItem -FolderSiteRelativeUrl $targetCtx -Recursive
                $files = $allItems | Where-Object { $_.TypedObject.ToString() -eq "Microsoft.SharePoint.Client.File" }
                $totalFiles = $files.Count
                
                Write-ColorText "Encontrados: $totalFiles" "White"
                
                if ($totalFiles -gt 0) {
                    $current = 0
                    foreach ($file in $files) {
                        $current++
                        Write-ColorText "[$current/$totalFiles] $($file.Name)" "Cyan"

                        # CHECK EXCLUSION BY EXTENSION
                        # Case insensitive check
                        $fileExt = [System.IO.Path]::GetExtension($file.Name)
                        $shouldExclude = $false
                        foreach ($ex in $ExcludeExtensions) {
                            if ($fileExt.Equals($ex, [System.StringComparison]::OrdinalIgnoreCase)) {
                                $shouldExclude = $true
                                break
                            }
                        }

                        if ($shouldExclude) {
                            Write-ColorText "   [IGNORADO - TIPO] Extensao '$fileExt' bloqueada." "DarkGray"
                            $totalExcluded++
                            continue
                        }
                        
                        try {
                            $serverPath = $file.ServerRelativeUrl
                            
                            # Logica de Caminho Relativo CORRIGIDA
                            # O objetivo eh preservar a hirearquia de pastas dentro do alvo selecionado
                            
                            # 1. Identificar o caminho relativo a partir da pasta alvo
                            # Ex: Alvo = .../APO
                            # Arq = .../APO/Sub1/File.txt
                            # Resto = Sub1/File.txt
                            
                            $pathDiff = $serverPath.Substring($targetCtx.Length)
                            # Sanitize invalid characters (: * ? " < > |) with underscore
                            $relativePathSafe = $pathDiff.TrimStart("/").Replace("/", "\")
                            $relativePathWindows = $relativePathSafe -replace '[:*?"<>|]', '_'
                            
                            # 2. Definir a raiz de salvamento LOCAL
                            
                            if ($targetCtx -ne $FolderPath) {
                                # Se selecionou uma subpasta especifica, cria ela dentro de APO-Deliver
                                # Ex: APO-Deliver/Sub1/
                                $targetsRootName = $targetCtx.Split('/')[-1]
                                # SANITIZE ROOT FOLDER NAME
                                $targetsRootName = $targetsRootName -replace '[:*?"<>|]', '_'
                                $baseSaveDir = Join-Path $apoDeliverPath $targetsRootName
                            }
                            else {
                                # Se esta baixando a raiz toda, salva direto em APO-Deliver
                                $baseSaveDir = $apoDeliverPath
                            }
                            
                            
                            # 3. Construir caminho final
                            $localFilePath = Join-Path $baseSaveDir $relativePathWindows
                            $localFileDir = Split-Path $localFilePath -Parent
                            
                            # --- LONG PATH HANDLING START ---
                            # Se caminho > 248 caracteres (limite seguro), tenta usar prefixo \\?\
                            # \\?\UNC\server\share para rede
                            # \\?\C:\path para local
                            
                            $finalPathForCmd = $localFilePath
                            $finalDirForCmd = $localFileDir
                            
                            if ($localFilePath.Length -ge 248) {
                                Write-ColorText "   [Aviso] Caminho longo detectado ($($localFilePath.Length) chars). Tentando via Prefixo Long Path..." "Yellow"
                                
                                if ($localFilePath.StartsWith("\\")) {
                                    # Rede: \\server\share -> \\?\UNC\server\share
                                    $finalPathForCmd = $localFilePath -replace "^\\\\", "\\?\UNC\"
                                    $finalDirForCmd = $localFileDir -replace "^\\\\", "\\?\UNC\"
                                }
                                elseif ($localFilePath -match "^[a-zA-Z]:") {
                                    # Local: C:\Path -> \\?\C:\Path
                                    $finalPathForCmd = "\\?\$localFilePath"
                                    $finalDirForCmd = "\\?\$localFileDir"
                                }
                            }
                            
                            if (!(Test-Path -LiteralPath $finalDirForCmd)) { 
                                New-Item -ItemType Directory -Path $finalDirForCmd -Force | Out-Null 
                            }
                            
                            
                            
                            # SKIP IF EXISTS AND SAME SIZE
                            # -----------------------------------------------
                            if (Test-Path -LiteralPath $finalPathForCmd) {
                                try {
                                    $localExisting = Get-Item -LiteralPath $finalPathForCmd -ErrorAction Stop
                                    if ($localExisting.Length -eq $file.Length) {
                                        Write-ColorText "   [PULADO] Arquivo ja existe ($([math]::Round($file.Length/1MB, 2)) MB)" "DarkGray"
                                        $totalSkipped++
                                        continue
                                    }
                                }
                                catch {
                                    # If Get-Item fails (e.g. trailing dots issues), just proceed to download
                                    Write-ColorText "   [DEBUG] Erro ao verificar arquivo existente. Baixando novamente..." "DarkGray"
                                }
                            }
                            
                            # Check File Size to decide method
                            $fileSize = 0
                            if ($file.Length) { $fileSize = $file.Length }
                            
                            # Threshold: 200MB (Standard PnP can be slow/fail on big files)
                            $sizeThreshold = 200 * 1024 * 1024 
                            
                            if ($fileSize -gt $sizeThreshold) {
                                Write-ColorText "   [Detetado Arquivo Grande: $([math]::Round($fileSize / 1GB, 2)) GB]" "Cyan"
                                Download-LargeFile -ServerRelativeUrl $serverPath -LocalPath $finalPathForCmd -TotalSize $fileSize
                            }
                            else {
                                # Get-PnPFile uses legacy .NET, might struggle with \\?\. 
                                # If it fails with long path support normally, we fallback to our Stream downloader which uses IO.File (better support)
                                
                                # First try normal (or if path was seemingly short)
                                # But if we constructed a \\?\ path, we should use Download-LargeFile logic for it too?
                                # Get-PnPFile doesn't support \\?\ prefix usually.
                                
                                if ($finalPathForCmd.StartsWith("\\?\")) {
                                    # Force use of Stream Downloader for long paths as Get-PnPFile fails
                                    Download-LargeFile -ServerRelativeUrl $serverPath -LocalPath $finalPathForCmd -TotalSize $fileSize
                                }
                                else {
                                    Get-PnPFile -Url $serverPath -Path $localFileDir -AsFile -Force -ErrorAction Stop
                                }
                            }
                            
                            # UPDATE STATS
                            # -----------------------------------------------
                            $totalFilesDownloaded++
                            if ($fileSize) { $totalBytesTransferred += $fileSize }
                            if ($file.Name.EndsWith(".nwd", [System.StringComparison]::OrdinalIgnoreCase)) { 
                                $totalNwdFiles++ 
                                $nwdFilePaths += $serverPath
                            }
                        
                            # Calculate Speed
                            $timeSoFar = ((Get-Date) - $globalStartTime).TotalSeconds
                            $speedStr = "0 B"
                        
                            if ($timeSoFar -gt 0) {
                                $speedBps = $totalBytesTransferred / $timeSoFar
                                if ($speedBps -lt 1KB) { $speedStr = "$([math]::Round($speedBps, 2)) B" }
                                elseif ($speedBps -lt 1MB) { $speedStr = "$([math]::Round($speedBps / 1KB, 2)) KB" }
                                elseif ($speedBps -lt 1GB) { $speedStr = "$([math]::Round($speedBps / 1MB, 2)) MB" }
                                else { $speedStr = "$([math]::Round($speedBps / 1GB, 2)) GB" }
                            }
                        
                            Write-ColorText "   [OK] ($speedStr/s)" "Green"
                        }
                        catch {
                            Write-ColorText "   [ERRO] $($_.Exception.Message)" "Red"
                            Write-ColorText "   [DEBUG PATH] $localFilePath" "DarkRed"
                        }
                    } # Foreach file
                } # If files found
            }
            catch {
                Write-ColorText "Erro ao processar pasta '$targetCtx': $($_.Exception.Message)" "Red"
            }
        } # Foreach target
    }
    catch {
        Write-ColorText "Erro Fatal: $($_.Exception.Message)" "Red"
    }
    
    # -------------------------------------------------------------------------
    # 5. Final Report
    # -------------------------------------------------------------------------
    $globalEndTime = Get-Date
    $totalTime = $globalEndTime - $globalStartTime
    
    Write-Host ""
    
    # --- BUILD REPORT STRING ---
    $reportLines = @()
    $reportLines += "================================================================"
    $reportLines += "RESUMO FINAL - SHAREPOINT DOWNLOADER"
    $reportLines += "================================================================"
    $reportLines += "Data/Hora: $(Get-Date -Format 'dd/MM/yyyy HH:mm:ss')"
    $reportLines += ""
    
    Write-ColorText "RESUMO FINAL" "Cyan"
    Write-ColorText "============" "Cyan"
    $reportLines += "RESUMO FINAL"
    $reportLines += "============"
    
    $line = "Tempo Total: $([math]::Round($totalTime.TotalMinutes, 2)) min"
    Write-ColorText $line "White"
    $reportLines += $line
    
    $line = "Arquivos Baixados: $totalFilesDownloaded"
    Write-ColorText $line "Green"
    $reportLines += $line
    
    if ($totalNwdFiles -gt 0) {
        $line = "Arquivos NWD: $totalNwdFiles"
        Write-ColorText $line "Cyan"
        $reportLines += $line
        
        Write-Host ""
        $reportLines += ""
        
        Write-ColorText "LISTA DE ARQUIVOS NWD:" "Cyan"
        $reportLines += "LISTA DE ARQUIVOS NWD:"
        
        foreach ($nwdPath in $nwdFilePaths) {
            Write-Host " - $nwdPath" -ForegroundColor DarkCyan
            $reportLines += " - $nwdPath"
        }
        Write-Host ""
        $reportLines += ""
    }
    
    $line = "Arquivos Pulados (Existentes): $totalSkipped"
    Write-ColorText $line "Gray"
    $reportLines += $line

    $line = "Arquivos Ignorados (Extensao): $totalExcluded"
    Write-ColorText $line "Gray"
    $reportLines += $line
    
    $sizeStr = "0 B"
    if ($totalBytesTransferred -ge 1GB) { $sizeStr = "$([math]::Round($totalBytesTransferred/1GB, 2)) GB" }
    elseif ($totalBytesTransferred -ge 1MB) { $sizeStr = "$([math]::Round($totalBytesTransferred/1MB, 2)) MB" }
    elseif ($totalBytesTransferred -ge 1KB) { $sizeStr = "$([math]::Round($totalBytesTransferred/1KB, 2)) KB" }
    else { $sizeStr = "$totalBytesTransferred B" }
    
    $line = "Volume Total: $sizeStr"
    Write-ColorText $line "White"
    $reportLines += $line
    
    Write-Host ""
    Write-ColorText "Processo concluido." "Green"
    
    # --- SAVE REPORT TO FILE ---
    try {
        $reportFileName = "Relatorio_Download_$(Get-Date -Format 'yyyyMMdd_HHmmss').txt"
        $reportFilePath = Join-Path $selectedPath $reportFileName
        $reportLines | Out-File -FilePath $reportFilePath -Encoding UTF8 -Force
        Write-ColorText "Relatorio salvo em: $reportFileName" "Yellow"
    }
    catch {
        Write-ColorText "Erro ao salvar relatorio TXT: $($_.Exception.Message)" "Red"
    }

} # End Function Start-SharePointDownload




try {
    Start-SharePointDownload
}
finally {
    Read-Host "Pressione Enter..."
}


