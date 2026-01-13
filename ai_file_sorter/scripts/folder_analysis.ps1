<#
.SYNOPSIS
    Analyzes SharePoint OR Local folder sizes, checks for long paths, and finds duplicates.
.DESCRIPTION
    Dual-mode analysis tool.
    - SharePoint Mode: Connects to SP Online, checks specific library/folders.
    - Local Mode: Analyzes local file system folders.
.PARAMETER Mode
    "SharePoint" or "Local".
.PARAMETER SiteUrl
    (SharePoint Only) URL of the site.
.PARAMETER LibraryName
    (SharePoint Only) Document library name.
.PARAMETER LocalPath
    (Local Only) Root path to analyze (e.g. "C:\Data").
.PARAMETER Depth
    Recursion depth. -1 for unlimited.
#>
param(
    [ValidateSet("SharePoint", "Local")]
    [string]$Mode,
    
    # SharePoint Params
    [string]$SiteUrl = "https://woodplc.sharepoint.com/teams/Brazil",
    [string]$LibraryName = "PROJECTS",
    
    # Local Params
    [string]$LocalPath = "",

    # Common Params
    [string[]]$TargetFolders = @(), 
    [int]$Depth = -1,
    [switch]$CheckLongPaths,
    [int]$LongPathThreshold = 260,
    [switch]$CheckDuplicates
)

# -------------------------------------------------------------------------
# 0. Selection (If no params)
# -------------------------------------------------------------------------
if ([string]::IsNullOrWhiteSpace($Mode)) {
    Clear-Host
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "      FOLDER SIZE ANALYSIS TOOL" -ForegroundColor White
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host " 1. SharePoint Online"
    Write-Host " 2. Local Computer"
    Write-Host "==========================================" -ForegroundColor Cyan
    $sel = Read-Host "Select Mode (1 or 2)"
    if ($sel -eq "2") { $Mode = "Local" } else { $Mode = "SharePoint" }
}

Write-Host "`nRunning in [$Mode] mode..." -ForegroundColor Cyan

# -------------------------------------------------------------------------
# 1. Helper Functions
# -------------------------------------------------------------------------

function Format-Size {
    param([long]$Bytes)
    if ($Bytes -gt 1TB) { return "{0:N2} TB" -f ($Bytes / 1TB) }
    if ($Bytes -gt 1GB) { return "{0:N2} GB" -f ($Bytes / 1GB) }
    if ($Bytes -gt 1MB) { return "{0:N2} MB" -f ($Bytes / 1MB) }
    if ($Bytes -gt 1KB) { return "{0:N2} KB" -f ($Bytes / 1KB) }
    return "$Bytes B"
}

# Unified Recursive Function
function Get-FolderSizeRecursive {
    param(
        [string]$Target,        # Full Path or ServerRelativeUrl
        [string]$TargetName,    # Folder Name
        [int]$CurrentDepth,
        [int]$MaxDepth,
        [System.Collections.ArrayList]$AllFilesRef,
        [System.Collections.ArrayList]$FolderListRef,
        [string]$RunMode,
        [DateTime]$CreationDate, # NEW: Creation Date
        # SP Specific
        $Connection,
        [string]$WebRelativeUrl = ""
    )

    Write-Host "Analyzing: $TargetName (Depth: $CurrentDepth)" -ForegroundColor Gray

    $folderStats = [PSCustomObject]@{
        Path      = $Target
        Name      = $TargetName
        Level     = $CurrentDepth
        FileCount = 0
        SizeBytes = [long]0
        Created   = $CreationDate # Store it
    }

    $subFolders = @()
    $files = @()

    # --- RETRIEVE ITEMS ---
    try {
        if ($RunMode -eq "SharePoint") {
            # Fix: Dynamic Path Cleaning
            $queryUrl = $Target
            if ($WebRelativeUrl -ne "/" -and $queryUrl.StartsWith($WebRelativeUrl)) {
                $queryUrl = $queryUrl.Substring($WebRelativeUrl.Length).TrimStart('/')
            }
            
            # Fetch Items
            $items = Get-PnPFolderItem -FolderSiteRelativeUrl $queryUrl -ItemType All -Connection $Connection -ErrorAction Stop
            
            foreach ($item in $items) {
                if ($item.TypedObject.ToString() -eq "Microsoft.SharePoint.Client.Folder") {
                    $subFolders += $item
                }
                elseif ($item.TypedObject.ToString() -eq "Microsoft.SharePoint.Client.File") {
                    $files += $item
                }
            }
        }
        else {
            # Local Mode
            try {
                $raw = Get-ChildItem -LiteralPath $Target -Force -ErrorAction Stop
            }
            catch {
                # Retry Logic for Long Paths
                $retryPath = $null
                
                if ($Target -match "^([a-zA-Z]):") {
                    $driveLetter = $matches[1]
                    $driveRoot = (Get-PSDrive -Name $driveLetter -ErrorAction SilentlyContinue).DisplayRoot
                    
                    if (-not [string]::IsNullOrEmpty($driveRoot)) {
                        # Mapped Network Drive -> Convert to \\?\UNC\Server\Share...
                        $uncEx = $driveRoot.TrimStart('\')
                        $rest = $Target.Substring(2)
                        $retryPath = "\\?\UNC\$uncEx$rest"
                    }
                    else {
                        # Local Drive -> Convert to \\?\C:\...
                        $retryPath = "\\?\$Target"
                    }
                }
                elseif ($Target.StartsWith("\\")) {
                    # UNC Path -> Convert to \\?\UNC\Server...
                    $retryPath = "\\?\UNC\" + $Target.TrimStart('\')
                }

                if ($retryPath) {
                    # Write-Host "   [LongPath Retry] $Target" -ForegroundColor DarkGray
                    $raw = Get-ChildItem -LiteralPath $retryPath -Force -ErrorAction Stop
                }
                else { throw $_ }
            }

            foreach ($item in $raw) {
                if ($item.PSIsContainer) { $subFolders += $item }
                else { $files += $item }
            }
        }
    }
    catch {
        Write-Warning "Failed to access: $Target. Msg: $_"
        return $null
    }

    # --- PROCESS FILES ---
    foreach ($f in $files) {
        $fName = ""
        $fSize = [long]0
        $fPath = ""

        if ($RunMode -eq "SharePoint") {
            $fName = $f.Name
            if ($null -ne $f.Length) { $fSize = $f.Length }
            $fPath = $f.ServerRelativeUrl
        }
        else {
            $fName = $f.Name
            $fSize = $f.Length
            $fPath = $f.FullName
        }

        $folderStats.SizeBytes += $fSize
        $folderStats.FileCount += 1
        
        # Add to Global List (for Dupli/Long checks)
        if ($null -ne $AllFilesRef) {
            $AllFilesRef.Add([PSCustomObject]@{
                    Name   = $fName
                    Path   = $fPath # Generic 'Path'
                    Length = $fSize
                }) | Out-Null
        }
    }

    # --- PROCESS SUBFOLDERS ---
    if ($MaxDepth -eq -1 -or $CurrentDepth -lt $MaxDepth) {
        foreach ($sub in $subFolders) {
            $subPath = ""
            $subName = ""
            $subDate = [DateTime]::MinValue
            
            if ($RunMode -eq "Local") {
                # Skip Reparse Points (Junctions/Symlinks) to avoid recursion loops
                if ($sub.Attributes.HasFlag([System.IO.FileAttributes]::ReparsePoint)) {
                    Write-Host "  [SKIP] Link/Junction detected: $($sub.Name)" -ForegroundColor DarkGray
                    continue
                }
            
                $subPath = $sub.FullName
                $subName = $sub.Name
                $subDate = $sub.CreationTime
            }
            else {
                $subPath = $sub.ServerRelativeUrl
                $subName = $sub.Name
                if ($sub.TimeCreated) { $subDate = $sub.TimeCreated }
            }
            
            # Recurse
            $subStats = Get-FolderSizeRecursive -Target $subPath `
                -TargetName $subName `
                -CurrentDepth ($CurrentDepth + 1) `
                -MaxDepth $MaxDepth `
                -AllFilesRef $AllFilesRef `
                -FolderListRef $FolderListRef `
                -RunMode $RunMode `
                -Connection $Connection `
                -WebRelativeUrl $WebRelativeUrl `
                -CreationDate $subDate # Pass date
            
            if ($subStats) {
                $folderStats.SizeBytes += $subStats.SizeBytes
                $folderStats.FileCount += $subStats.FileCount
            }
        }
    }

    # Add self to list
    if ($null -ne $FolderListRef) {
        $FolderListRef.Add($folderStats) | Out-Null
    }

    return $folderStats
}

function Invoke-GenericBrowser {
    param($BaseUrl, $Conn, $RunMode)

    if ($RunMode -eq "Local") {
        return Invoke-LocalBrowser -StartPath $BaseUrl
    }
    
    # --- SHAREPOINT BROWSER (Preserved logic) ---
    $selectedPaths = @()
    $browsePath = $BaseUrl
    
    # Get Web ServerRelativeUrl
    try {
        $web = Get-PnPWeb -Connection $Conn -ErrorAction Stop
        $webServerRel = $web.ServerRelativeUrl
    }
    catch { $webServerRel = "" }

    while ($true) {
        Clear-Host
        Write-Host "--- SharePoint Browser ---" -ForegroundColor Cyan
        Write-Host "Current: $browsePath" -ForegroundColor Gray
        Write-Host "Selected: $($selectedPaths.Count)" -ForegroundColor Green
        
        $queryPath = $browsePath
        if ($webServerRel -ne "/" -and $queryPath.StartsWith($webServerRel)) {
            $queryPath = $queryPath.Substring($webServerRel.Length).TrimStart('/')
        }
        
        $items = @()
        try {
            $rawItems = Get-PnPFolderItem -FolderSiteRelativeUrl $queryPath -ItemType Folder -Connection $Conn -ErrorAction Stop
            $items = $rawItems | Sort-Object Name
        }
        catch { Write-Warning "Error listing: $_"; Start-Sleep 2; continue }

        # Display Logic
        $i = 0; $menu = @{}
        Write-Host "`n ID  | Sta | Name"
        foreach ($item in $items) {
            $i++
            $mk = " "
            if ($selectedPaths -contains $item.ServerRelativeUrl) { $mk = "*" }
            Write-Host (" [{0,2}] |  $mk  | $($item.Name)" -f $i)
            $menu[$i] = $item
        }
        
        $choice = Read-Host "`n[ID] toggle, o [ID] open, u up, done"
        if ($choice -eq "done") { break }
        if ($choice -eq "u") { 
            # Go up logic
            if ($browsePath -ne $BaseUrl) {
                $browsePath = $browsePath.Substring(0, $browsePath.LastIndexOf('/')) 
                if ($browsePath.Length -lt $BaseUrl.Length) { $browsePath = $BaseUrl }
            }
        }
        elseif ($choice -match "^o\s*(\d+)") {
            $idx = [int]$matches[1]
            if ($menu[$idx]) { $browsePath = $menu[$idx].ServerRelativeUrl }
        }
        elseif ($choice -match "^(\d+)") {
            $idx = [int]$matches[1]
            if ($menu[$idx]) {
                $p = $menu[$idx].ServerRelativeUrl
                if ($selectedPaths -contains $p) { $selectedPaths = $selectedPaths | Where-Object { $_ -ne $p } }
                else { $selectedPaths += $p }
            }
        }
    }
    return $selectedPaths
}

function Invoke-LocalBrowser {
    param($StartPath)
    
    # Load Assembly for GUI
    Add-Type -AssemblyName System.Windows.Forms
    
    $fbd = New-Object System.Windows.Forms.FolderBrowserDialog
    $fbd.ShowNewFolderButton = $true
    $fbd.Description = "Selecione a pasta para analisar ou cole o caminho abaixo"
    
    # Set initial path if valid
    if (-not [string]::IsNullOrWhiteSpace($StartPath) -and (Test-Path $StartPath)) {
        $fbd.SelectedPath = $StartPath
    }
    
    Write-Host "Aguardando selecao na janela..." -ForegroundColor Cyan
    
    # Show Dialog
    $result = $fbd.ShowDialog()
    
    if ($result -eq "OK") {
        return @($fbd.SelectedPath)
    }
    else {
        Write-Warning "Nenhuma pasta selecionada (Cancelado)."
        return @()
    }
}

# -------------------------------------------------------------------------
# 2. Main Logic
# -------------------------------------------------------------------------

$globalFiles = $null
$globalFolders = New-Object System.Collections.ArrayList

if ($CheckLongPaths -or $CheckDuplicates) {
    $globalFiles = New-Object System.Collections.ArrayList
}

# --- SHAREPOINT STARTUP ---
if ($Mode -eq "SharePoint") {
    # Check Module
    if (!(Get-Module -ListAvailable -Name SharePointPnPPowerShellOnline)) {
        Write-Host "Installing SharePointPnPPowerShellOnline..." -ForegroundColor Yellow
        try { Install-Module -Name SharePointPnPPowerShellOnline -Scope CurrentUser -Force -AllowClobber -ErrorAction Stop }
        catch { Write-Error "Failed to install PnP module."; exit }
    }
    Import-Module SharePointPnPPowerShellOnline -ErrorAction SilentlyContinue

    # Connect
    $validUrl = $SiteUrl # Simplified for brevity, assume valid or basic generic resolve
    try {
        Write-Host "Connecting to $validUrl..." -ForegroundColor Cyan
        $conn = Connect-PnPOnline -Url $validUrl -UseWebLogin -ReturnConnection -ErrorAction Stop
        $web = Get-PnPWeb -Connection $conn
        $webRelUrl = $web.ServerRelativeUrl
        Write-Host "Connected: $($web.Title)" -ForegroundColor Green
       
        # Get Lib
        $list = Get-PnPList -Identity $LibraryName -Connection $conn -ErrorAction Stop
        $startPath = $list.RootFolder.ServerRelativeUrl
    }
    catch { Write-Error "Connection/Library Error: $_"; exit }

    # Browser
    if ($TargetFolders.Count -eq 0) {
        $TargetFolders = Invoke-GenericBrowser -BaseUrl $startPath -Conn $conn -RunMode "SharePoint"
    }
    
    if (!$TargetFolders) { Write-Warning "No folders selected."; exit }

    # Analyze
    foreach ($path in $TargetFolders) {
        # If param provided just name, append to lib
        $fullPath = $path
        if (!$path.StartsWith("/")) { $fullPath = "$startPath/$path" }
        $name = $fullPath.Split('/')[-1]
        
        # Get Created Date for Root
        $rootDate = [DateTime]::MinValue
        try { 
            # Need to fetch folder object to get date
            $queryUrl = $fullPath
            if ($webRelUrl -ne "/" -and $queryUrl.StartsWith($webRelUrl)) {
                $queryUrl = $queryUrl.Substring($webRelUrl.Length).TrimStart('/')
            }
            $fObj = Get-PnPFolder -Url $queryUrl -Connection $conn -ErrorAction SilentlyContinue
            if ($fObj -and $fObj.TimeCreated) { $rootDate = $fObj.TimeCreated }
        }
        catch {}

        Get-FolderSizeRecursive -Target $fullPath -TargetName $name `
            -CurrentDepth 1 -MaxDepth $Depth `
            -AllFilesRef $globalFiles -FolderListRef $globalFolders `
            -RunMode "SharePoint" -Connection $conn -WebRelativeUrl $webRelUrl `
            -CreationDate $rootDate | Out-Null
    }
}

# --- LOCAL STARTUP ---
elseif ($Mode -eq "Local") {
    $startPath = $LocalPath
    if ([string]::IsNullOrWhiteSpace($startPath)) {
        $startPath = "C:\" 
    }
    
    if ($TargetFolders.Count -eq 0) {
        $TargetFolders = Invoke-GenericBrowser -BaseUrl $startPath -RunMode "Local"
    }
    
    if (!$TargetFolders) { Write-Warning "No folders selected."; exit }
    
    foreach ($path in $TargetFolders) {
        # Fix: Resolve path if relative
        $fullPath = $path
        if (-not (Test-Path $fullPath)) {
            $combined = Join-Path $startPath $path
            if (Test-Path $combined) { $fullPath = $combined }
        }

        try {
            $item = Get-Item -LiteralPath $fullPath -ErrorAction Stop
            $name = $item.Name
            
            Get-FolderSizeRecursive -Target $item.FullName -TargetName $name `
                -CurrentDepth 1 -MaxDepth $Depth `
                -AllFilesRef $globalFiles -FolderListRef $globalFolders `
                -RunMode "Local" `
                -CreationDate $item.CreationTime | Out-Null
        }
        catch {
            Write-Warning "Could not find folder: $path"
        }
    }
}

# -------------------------------------------------------------------------
# 3. Reports
# -------------------------------------------------------------------------
$timestamp = Get-Date -Format "yyyyMMdd_HHmm"
$rootFolders = @($globalFolders | Where-Object { $_.Level -eq 1 })

if ($rootFolders.Count -eq 0) { Write-Host "Nothing analyzed." -ForegroundColor Yellow; exit }

function New-ReportFile {
    param(
        $RootFolderObj,
        $AllFolderData,
        $AllFileData,
        $RunMode
    )

    $rootPath = $RootFolderObj.Path
    # Filter Tree
    $treeItems = $AllFolderData | Where-Object { 
        $_.Path -eq $rootPath -or $_.Path.StartsWith("$rootPath") 
    } | Sort-Object Path
    
    # Root Totals
    $treeBytes = $RootFolderObj.SizeBytes
    $treeSizeStr = Format-Size $treeBytes
    $treeCount = $RootFolderObj.FileCount
    
    $safeName = $RootFolderObj.Name -replace '[\\/*?:"<>|]', '_'
    $timestamp = Get-Date -Format "yyyyMMdd_HHmm"
    $reportName = "Relatorio_Tamanhos_${safeName}_${timestamp}.txt"
    
    $lines = @()
    $lines += "================================================================"
    $lines += " RELATORIO DE TAMANHO ($RunMode) - $($RootFolderObj.Name)"
    $lines += "================================================================"
    $lines += "Data/Hora: $(Get-Date)"
    $lines += "Origem: $rootPath"
    $lines += "----------------------------------------------------------------"
    $lines += " TOTAL SIZE: $treeSizeStr"
    $lines += " TOTAL FILES: $treeCount"
    $lines += "----------------------------------------------------------------"
    $lines += ""
    
    $table = $treeItems | ForEach-Object {
        $relLevel = $_.Level - $RootFolderObj.Level
        $indent = "  " * $relLevel
        [PSCustomObject]@{
            Folder  = "$indent$($_.Name)"
            Created = $_.Created.ToString("dd/MM/yyyy")
            Files   = $_.FileCount
            Size    = Format-Size $_.SizeBytes
        }
    } | Format-Table -AutoSize | Out-String -Width 4096
    
    $lines += $table
    
    # Long Paths
    if ($AllFileData -and $CheckLongPaths) {
        $lp = $AllFileData | Where-Object { 
            ($_.Path.StartsWith($rootPath)) -and ($_.Path.Length -gt $LongPathThreshold)
        }
        if ($lp) {
            $lines += "`n--- LONG PATHS (> $LongPathThreshold) ---"
            $lines += $lp | Select-Object Length, Path | Format-Table -AutoSize | Out-String
        }
    }
    
    $lines | Set-Content -Path (Join-Path $Pwd $reportName) -Encoding UTF8
    Write-Host "Created: $reportName" -ForegroundColor Green
}

# --- Main Reporting ---
foreach ($root in $rootFolders) {
    New-ReportFile -RootFolderObj $root -AllFolderData $globalFolders -AllFileData $globalFiles -RunMode $Mode
}

# --- Extra Subfolder Reporting ---
if ($rootFolders.Count -gt 0) {
    Write-Host "`n--- Relatorios Adicionais ---" -ForegroundColor Cyan
    $choice = Read-Host "Deseja selecionar subpastas para gerar relatorios individuais? (s/n)"
    if ($choice -eq 's') {
        # Get all immediate children of all roots
        $candidates = @()
        foreach ($root in $rootFolders) {
            $children = $globalFolders | Where-Object { $_.Level -eq ($root.Level + 1) -and $_.Path.StartsWith($root.Path) }
            $candidates += $children
        }

        if ($candidates) {
            $selectedHelpers = $candidates | Select-Object Name, @{N = 'Size'; E = { Format-Size $_.SizeBytes } }, @{N = 'Files'; E = { $_.FileCount } }, Path | Out-GridView -Title "Selecione subpastas para relatorio extra" -PassThru
            
            if ($selectedHelpers) {
                # Map back to original objects
                foreach ($helper in $selectedHelpers) {
                    $original = $globalFolders | Where-Object { $_.Path -eq $helper.Path } | Select-Object -First 1
                    if ($original) {
                        New-ReportFile -RootFolderObj $original -AllFolderData $globalFolders -AllFileData $globalFiles -RunMode $Mode
                    }
                }
            }
        }
        else {
            Write-Warning "Nenhuma subpasta encontrada para listar."
        }
    }
}

# Global Duplicates
if ($CheckDuplicates -and $globalFiles) {
    $dupes = $globalFiles | Group-Object Name, Length | Where-Object { $_.Count -gt 1 }
    if ($dupes) {
        $dReport = "Relatorio_Duplicatas_GLOBAL_${timestamp}.txt"
        $dLines = @()
        $dLines += "DUPLICATAS GLOBAIS"
        foreach ($g in $dupes) {
            $dLines += "File: $($g.Name) ($($g.Count))"
            $g.Group | ForEach-Object { $dLines += "  - $($_.Path)" }
        }
        $dLines | Set-Content (Join-Path $Pwd $dReport) -Encoding UTF8
        Write-Host "Created: $dReport" -ForegroundColor Green
    }
}

Write-Host "`nDone." -ForegroundColor Green

