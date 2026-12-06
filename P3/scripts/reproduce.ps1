# Reproduz o estudo completo do Trabalho 3 (MAXSAT) a partir de P3/.
# Uso: powershell -ExecutionPolicy Bypass -File scripts/reproduce.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $out = Join-Path $root "out"
    New-Item -ItemType Directory -Force $out | Out-Null
    New-Item -ItemType Directory -Force (Join-Path $root "results") | Out-Null
    New-Item -ItemType Directory -Force (Join-Path $root "Assignment_delivery") | Out-Null

    Write-Host "== Compilacao =="
    $sources = Get-ChildItem (Join-Path $root "src\*.java") | ForEach-Object { $_.FullName }
    & javac -encoding UTF-8 -d $out $sources

    Write-Host "== Autoteste da avaliacao incremental =="
    java -cp $out Main selftest --dir (Join-Path $root "instances")

    Write-Host "== Experiencia final (1620 execucoes) =="
    java -cp $out Main all --dir (Join-Path $root "instances") --runs 30 `
        --evals 10000000 --warmup 1 `
        --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 `
        --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 `
        --ga-elite 1 --ga-local 1 `
        --out (Join-Path $root "results\final.csv") `
        --conv (Join-Path $root "results\final_conv.csv")

    Write-Host "== Ablacao (30 execucoes por instancia) =="
    java -cp $out Main ga --dir (Join-Path $root "instances") `
        --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 1000000 `
        --warmup 1 --ga-local 0 `
        --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 `
        --ga-elite 1 `
        --out (Join-Path $root "results\ablation_pure.csv") `
        --conv (Join-Path $root "results\ablation_pure_conv.csv")
    java -cp $out Main ga --dir (Join-Path $root "instances") `
        --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 1000000 `
        --warmup 1 --ga-local 1 `
        --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 `
        --ga-elite 1 `
        --out (Join-Path $root "results\ablation_memetic.csv") `
        --conv (Join-Path $root "results\ablation_memetic_conv.csv")

    Write-Host "== Analise, figuras e relatorio =="
    python (Join-Path $root "scripts\analyze.py")
    python (Join-Path $root "scripts\make_figures.py")
    python (Join-Path $root "scripts\make_report.py")

    $soffice = Get-Command soffice -ErrorAction SilentlyContinue
    if ($soffice) {
        Write-Host "== Conversao para PDF =="
        $loProfile = "file:///" + ((Join-Path $env:TEMP "p3_lo_profile") -replace "\\", "/")
        & $soffice.Source --headless "-env:UserInstallation=$loProfile" `
            --convert-to pdf:writer_pdf_Export `
            --outdir (Join-Path $root "Assignment_delivery") `
            (Join-Path $root "Assignment_delivery\Report.docx")
    } else {
        Write-Warning "LibreOffice nao encontrado; Report.pdf nao foi gerado."
    }
} finally {
    Pop-Location
}
