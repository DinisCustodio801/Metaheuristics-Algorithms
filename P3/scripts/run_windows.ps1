# Corre a experiencia final e a ablacao do Trabalho 3 no Windows (tempos do relatorio).
# Uso (na pasta P3):  powershell -ExecutionPolicy Bypass -File scripts\run_windows.ps1
# Os resultados ficam em results\win\. Durante a execucao (cerca de 1h30) o portatil deve
# ficar ligado, sem suspender e sem outras tarefas pesadas.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$out = Join-Path $root "out"
$win = Join-Path $root "results\win"
New-Item -ItemType Directory -Force $out, $win | Out-Null

Write-Host "== Compilacao e autoteste =="
$sources = Get-ChildItem (Join-Path $root "src\*.java") | ForEach-Object { $_.FullName }
& javac -encoding UTF-8 -d $out $sources
& java -cp $out Main selftest --dir instances

# informacao da maquina, para o relatorio
(Get-CimInstance Win32_Processor | Select-Object -First 1).Name | Out-File -Encoding utf8 (Join-Path $win "cpu.txt")
cmd /c "java -version 2>&1" | Out-File -Encoding utf8 (Join-Path $win "java.txt")
(Get-CimInstance Win32_OperatingSystem).Caption | Out-File -Encoding utf8 (Join-Path $win "os.txt")

$common = "--dir instances --evals 10000000 --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0.04 --ga-tour 2 --ga-elite 1"

function Start-Run($name, $argsLine) {
    $log = Join-Path $win "$name.log"
    Start-Process -WorkingDirectory $root -FilePath "java" -ArgumentList "-cp `"$out`" Main $argsLine" -NoNewWindow -PassThru `
        -RedirectStandardOutput $log -RedirectStandardError (Join-Path $win "$name.err")
}

Write-Host "== Experiencia final (3 processos em paralelo) =="
$t0 = Get-Date
$groups = @(@("msnahc", "nahc", "vna"), @("msvna", "sa"), @("ga"))
$procs = @()
$k = 0
foreach ($g in $groups) {
    $k++
    $cmds = ($g | ForEach-Object { "java -cp `"$out`" Main $_ $common --runs 30 --warmup 1 --ga-local 1 --out results\win\f_$_.csv --conv results\win\fc_$_.csv" }) -join " && "
    $procs += Start-Process -WorkingDirectory $root -FilePath "cmd.exe" -ArgumentList "/c $cmds > results\win\final_$k.log 2>&1" -NoNewWindow -PassThru
}
$procs | Wait-Process
Write-Host ("   terminado em {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

Write-Host "== Ablacao: GA sem procura local (3 processos em paralelo, cerca de 75 min) =="
$t0 = Get-Date
$procs = @()
foreach ($i in @("uf100-01", "uf250-01", "uf250-03")) {
    $procs += Start-Run "ap_$i" "ga $common --instances $i --runs 30 --warmup 1 --ga-local 0 --out results\win\ap_$i.csv --conv results\win\apc_$i.csv"
}
$procs | Wait-Process
Write-Host ("   terminado em {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

Write-Host "== Ablacao: GA memetico (3 processos em paralelo) =="
$procs = @()
foreach ($i in @("uf100-01", "uf250-01", "uf250-03")) {
    $procs += Start-Run "am_$i" "ga $common --instances $i --runs 30 --warmup 1 --ga-local 1 --out results\win\am_$i.csv --conv results\win\amc_$i.csv"
}
$procs | Wait-Process

Get-Date -Format "yyyy-MM-dd HH:mm" | Out-File -Encoding utf8 (Join-Path $win "DONE.txt")
Write-Host "== Concluido. Resultados em results\win\ =="
