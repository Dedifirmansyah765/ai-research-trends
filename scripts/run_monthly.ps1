<#
Menjalankan pembaruan bulanan dari komputer ini.
  scripts\run_monthly.ps1            -> uji coba (dry-run): tidak menulis apa pun
  scripts\run_monthly.ps1 -Publish   -> menulis ke database lokal dan menerbitkan ke Firebase
Log disimpan di folder WorkDir. Kunci Firebase dibaca dari file di luar proyek (tidak ada rahasia di skrip ini).
#>
param(
    [string]$Source  = "D:\S5\Bigdata\Projek Kelompok",
    [string]$WorkDir = "D:\S5\Bigdata\pipeline_runs",
    [string]$KeyFile = "D:\secrets\firebase-key.json",
    [string]$DbUrl   = "https://arxiv-topic-trends-default-rtdb.asia-southeast1.firebasedatabase.app",
    [string]$Snapshot = "",
    [switch]$Publish
)

$root = Split-Path -Parent $PSScriptRoot
$env:FIREBASE_SERVICE_ACCOUNT = $KeyFile
$env:FIREBASE_DATABASE_URL = $DbUrl
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

$version = "arXiv Dataset (Kaggle v312, downloaded 2026-11-21) + arXiv API through " + ((Get-Date).ToUniversalTime().ToString("yyyy-MM-dd"))
$cmd = @("$root\data-pipeline\monthly_update.py", "--source", $Source, "--work-dir", $WorkDir,
         "--confirm-backup", "--dataset-version", $version)
if ($Snapshot) { $cmd += @("--snapshot", $Snapshot) }
if ($Publish) { $cmd += "--publish" } else { $cmd += "--dry-run" }

$log = Join-Path $WorkDir ("run_{0:yyyyMMdd_HHmmss}.log" -f (Get-Date))
python @cmd 2>&1 | ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.Exception.Message } else { "$_" } } | Tee-Object -FilePath $log
exit $LASTEXITCODE
