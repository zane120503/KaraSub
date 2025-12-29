# run_karasub.ps1
# Wrapper script để tự động bypass execution policy và chạy run_karasub_gpu.ps1

param(
    [Parameter(Mandatory=$true)]
    [string]$VideoPath,
    
    [Parameter(Mandatory=$false)]
    [string]$OutputPath = "output.ass",
    
    [Parameter(Mandatory=$false)]
    [ValidateSet("ass", "lrc", "both")]
    [string]$Format = "ass",
    
    [Parameter(Mandatory=$false)]
    [string]$LyricsFile = $null
)

# Bypass execution policy cho session này
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process -Force -ErrorAction SilentlyContinue

# Chạy script chính
$scriptArgs = @{
    VideoPath = $VideoPath
    OutputPath = $OutputPath
    Format = $Format
}
if ($LyricsFile) {
    $scriptArgs["LyricsFile"] = $LyricsFile
}
& "$PSScriptRoot\run_karasub_gpu.ps1" @scriptArgs

