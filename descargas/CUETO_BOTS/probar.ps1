# Cueto & Co. - un bot por mercado: compila y corre las pruebas de las carpetas REAL y GFT en el Probador de MT5.
# No pide ni guarda contrasenas. No cierra programas: si MT5 esta abierto, espera a que lo cierres tu.
# (texto sin acentos a proposito: Windows PowerShell 5 los muestra mal)
param([string]$Hasta = "2026.12.04", [int]$Deposito = 100000,
      [string]$SimboloBTC = "BTCUSD", [string]$SimboloOro = "XAUUSD", [string]$SimboloSP = "US500", [string]$SimboloNQ = "USTEC", [string]$SimboloPlata = "XAGUSD", [string]$Salida = "")
$ErrorActionPreference = "Stop"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Join-Path $env:APPDATA "MetaQuotes"

function Buscar-MT5 {
  $r = @()
  foreach ($o in (Get-ChildItem -Path (Join-Path $base "Terminal/*/origin.txt") -ErrorAction SilentlyContinue)) {
    $inst = (Get-Content $o.FullName -Raw).Trim([char]0xFEFF, [char]0, " ", "`r", "`n")
    $exe = Join-Path $inst "terminal64.exe"; $datos = Split-Path -Parent $o.FullName
    if ((Test-Path $exe) -and (Test-Path (Join-Path $datos "MQL5"))) {
      $r += [pscustomobject]@{ Inst = $inst; Exe = $exe; Datos = $datos; Hash = (Split-Path -Leaf $datos) } }
  }
  return ,$r
}
# limpieza sin borrar: aparta a "antes" los valores recordados y los registros viejos de estos bots
$script:propios = "^(FibFVG_Mezcla_|FibFVG_Hold_|CC_FVG2FVG_|CC_M1_Asistente_).*\.csv$"
function Limpiar($m) {
  $a = Join-Path $script:sal "antes"; New-Item -ItemType Directory -Force $a | Out-Null
  $v = @(Get-ChildItem (Join-Path $m.Datos "MQL5/Profiles/Tester") -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "^(CC_|GFT_)" })
  $v += @(Get-ChildItem (Join-Path $base "Tester/$($m.Hash)") -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match $script:propios })
  $i = 0; foreach ($f in $v) { $i++; Move-Item $f.FullName (Join-Path $a "$($i)_$($f.Name)") -Force }
}
function Fuente($nombre) { foreach ($d in @("REAL", "GFT")) { $f = Join-Path $aqui "$d/$nombre.mq5"; if (Test-Path $f) { return $f } }; return $null }
function Compilar($m, $nombre) {
  $dest = Join-Path $m.Datos "MQL5/Experts/CuetoCo"; New-Item -ItemType Directory -Force $dest | Out-Null
  $src = Join-Path $dest "$nombre.mq5"; $ex5 = Join-Path $dest "$nombre.ex5"; $log = Join-Path $dest "$nombre.log"
  Copy-Item (Fuente $nombre) $src -Force
  if (Test-Path $ex5) { Remove-Item $ex5 }
  $med = Join-Path $m.Inst "MetaEditor64.exe"
  if (-not (Test-Path $med)) { throw "No encuentro MetaEditor64.exe en $($m.Inst)" }
  Start-Process -FilePath $med -ArgumentList "/compile:`"$src`"", "/log:`"$log`"" -Wait
  if (-not (Test-Path $ex5)) {
    if (Test-Path $log) { Copy-Item $log $script:sal; Get-Content $log | Select-Object -Last 15 | Write-Host }
    throw "No compilo $nombre. Mandame la carpeta de resultados." }
  Write-Host "  Compilado: $nombre" -ForegroundColor Green
}
function Correr($m, $nombre, $simbolo, $tf, $Desde, $apal) {
  $ini = Join-Path $script:sal "$nombre.ini"; $rep = "Reporte_$nombre"
  foreach ($d in @($m.Datos, $m.Inst)) { Get-ChildItem -Path $d -Filter "$rep*" -File -ErrorAction SilentlyContinue | Remove-Item -ErrorAction SilentlyContinue }
  @("[Tester]", "Expert=CuetoCo\$nombre", "Symbol=$simbolo", "Period=$tf", "Model=1", "ExecutionMode=0", "Optimization=0",
    "FromDate=$Desde", "ToDate=$Hasta", "ForwardMode=0", "Deposit=$Deposito", "Currency=USD", "Leverage=$apal",
    "Visual=0", "Report=$rep", "ReplaceReport=1", "ShutdownTerminal=1") | Set-Content -Path $ini -Encoding ASCII
  Start-Process -FilePath $m.Exe -ArgumentList "/config:`"$ini`"" -Wait
  $f = @()
  foreach ($d in @($m.Datos, $m.Inst)) { $f += @(Get-ChildItem -Path $d -Filter "$rep*" -File -ErrorAction SilentlyContinue) }
  $f | ForEach-Object { Copy-Item $_.FullName $script:sal -Force }
  return ($f.Count -gt 0)
}
function Guardar-Registros($m, $nombre, $desdeHora) {
  $t = Join-Path $base "Tester/$($m.Hash)"
  if (-not (Test-Path $t)) { return "" }
  $txt = ""
  foreach ($l in (Get-ChildItem $t -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $desdeHora -and ($_.Extension -eq ".log" -or $_.Name -match $script:propios) })) {
    $n = "{0}_{1}_{2}" -f $nombre, $l.Directory.Parent.Name, $l.Name
    if ($l.Extension -eq ".log") {   # zip ligero: solo las lineas utiles
      $todo = @(Get-Content $l.FullName)
      $util = @($todo | Select-Object -First 150) + @($todo | Where-Object { $_ -match "CUETO|ULTIMATE C|error|fail|stop out|history|quality|synchron|balance" } | Select-Object -First 4000) + @($todo | Select-Object -Last 60)
      $util | Set-Content (Join-Path $script:sal $n) -Encoding UTF8
      $txt += ($util -join "`n")
    } else { Copy-Item $l.FullName (Join-Path $script:sal $n) -Force }
  }
  return $txt
}

if (-not $Salida) { $Salida = Join-Path ([Environment]::GetFolderPath("Desktop")) "Resultados_CUETO" }
$script:sal = Join-Path $Salida (Get-Date -Format "yyyyMMdd_HHmmss"); New-Item -ItemType Directory -Force $script:sal | Out-Null
try {
  $lista = Buscar-MT5
  if ($lista.Count -eq 0) { throw "No encontre MetaTrader 5 en este ordenador. Abrelo una vez, cierralo y repite." }
  $m = $lista[0]
  if ($lista.Count -gt 1) {
    Write-Host "Hay varios MT5. Elige el de IC Markets:"
    for ($i = 0; $i -lt $lista.Count; $i++) { Write-Host "  $($i + 1)) $($lista[$i].Inst)" }
    $k = 0; while ($k -lt 1 -or $k -gt $lista.Count) { [void][int]::TryParse((Read-Host "Numero"), [ref]$k) }
    $m = $lista[$k - 1]
  }
  Write-Host "MT5: $($m.Inst)"
  while (@(Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $m.Exe }).Count -gt 0) {
    Read-Host "MT5 esta abierto. Cierralo tu (los bots de la demo se paran mientras tanto) y pulsa Enter" | Out-Null }
  $pruebas = @(@("CC_USTEC", $SimboloNQ, "M15", "2022.11.01"), @("CC_US500", $SimboloSP, "M15", "2022.11.01"), @("GFT_USTEC", $SimboloNQ, "M15", "2022.11.01"), @("GFT_US500", $SimboloSP, "M15", "2022.11.01"), @("CC_PLATA", $SimboloPlata, "H1", "2022.11.01"),
    @("CC_BTC", $SimboloBTC, "H1", "2022.11.01"), @("GFT_BTC", $SimboloBTC, "H1", "2022.11.01"), @("CC_ORO", $SimboloOro, "M15", "2022.11.01"), @("GFT_ORO", $SimboloOro, "M15", "2022.11.01")) | Where-Object { Fuente $_[0] }
  Limpiar $m
  foreach ($p in $pruebas) { Compilar $m $p[0] }
  $fallo = $false
  foreach ($p in $pruebas) {
    Write-Host "Probando $($p[0]) en $($p[1]) $($p[2]). MT5 se abre y se cierra solo; no lo toques..." -ForegroundColor Cyan
    $ini0 = Get-Date
    $ok = Correr $m $p[0] $p[1] $p[2] $p[3] "1:100"; $txt = Guardar-Registros $m $p[0] $ini0; Limpiar $m
    if ($txt -match "APALANCAMIENTO_BAJO") { $ini0 = Get-Date; $ok = Correr $m $p[0] $p[1] $p[2] $p[3] "100"; $txt = Guardar-Registros $m $p[0] $ini0 }
    $res = @($txt -split "`n" | Where-Object { $_ -match "CUETO - (RESUMEN|DETALLE|VEREDICTO|ERROR)" } | ForEach-Object { $_ -replace "^.*CUETO - ", "" })
    $res | ForEach-Object { Write-Host "  $_" }; $res | Add-Content (Join-Path $script:sal "RESUMEN.txt")
    if ($ok) { Write-Host "  Listo: reporte guardado" -ForegroundColor Green }
    else { $fallo = $true; Write-Host "  MT5 no dejo reporte. Guarde los registros para revisarlos." -ForegroundColor Yellow }
  }
  if ($fallo) { Write-Host "Alguna prueba no termino. Mandame igual el .zip." -ForegroundColor Yellow }
} catch { Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red; $_ | Out-String | Set-Content (Join-Path $script:sal "ERROR.txt") }
$zip = "$($script:sal).zip"
Compress-Archive -Path @(Get-ChildItem $script:sal | Where-Object { $_.Name -ne "antes" } | ForEach-Object { $_.FullName }) -DestinationPath $zip -Force
if ($env:OS -eq "Windows_NT") { Start-Process explorer.exe "/select,`"$zip`"" }
Write-Host ""; Write-Host "Mandame este archivo: $zip" -ForegroundColor Green
