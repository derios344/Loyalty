<#
  Arranca Loyalty: motor de puntos + API + panel, en una sola ventana.
  Se detiene con Ctrl+C.

  Uso:  powershell -ExecutionPolicy Bypass -File .\start.ps1
        .\start.ps1 -Port 9000      (otro puerto)
        .\start.ps1 -Network        (accesible desde otros equipos de la red local)
#>
param(
  [int]$Port = 8000,
  [switch]$Network
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

function Fail([string]$text) { Write-Host "`nERROR: $text" -ForegroundColor Red; exit 1 }

function Read-EnvFile([string]$path) {
  $values = @{}
  foreach ($line in Get-Content $path) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
      $values[$Matches[1]] = $Matches[2].Trim('"').Trim("'")
    }
  }
  $values
}

function Find-Engine {
  $candidates = @(
    (Join-Path $root 'bin\points-engine.exe'),
    (Join-Path $root 'points-engine\target\release\points-engine.exe')
  )
  foreach ($candidate in $candidates) { if (Test-Path $candidate) { return $candidate } }
  return $null
}

function Test-Port([string]$hostName, [int]$port) {
  try {
    $client = New-Object System.Net.Sockets.TcpClient
    $pending = $client.BeginConnect($hostName, $port, $null, $null)
    $connected = $pending.AsyncWaitHandle.WaitOne(1000)
    if ($connected) { $client.EndConnect($pending) }
    $client.Close()
    return $connected
  } catch { return $false }
}

function Test-Engine([string]$url) {
  try { return ((Invoke-RestMethod "$url/health" -TimeoutSec 2).status -eq 'ok') } catch { return $false }
}

$python = Join-Path $root '.venv\Scripts\python.exe'
$envPath = Join-Path $root '.env'
if (-not (Test-Path $python) -or -not (Test-Path $envPath)) {
  Fail 'Todavía no está instalado. Ejecutá primero: powershell -ExecutionPolicy Bypass -File .\install.ps1'
}

$config = Read-EnvFile $envPath

# PostgreSQL tiene que estar en marcha.
if (-not ($config['DATABASE_URL'] -match '^postgres(?:ql)?://[^@]*@([^:/]+)(?::(\d+))?/')) {
  Fail 'DATABASE_URL del .env no tiene el formato esperado.'
}
$dbHost = $Matches[1]
$dbPort = if ($Matches[2]) { [int]$Matches[2] } else { 5432 }
if (-not (Test-Port $dbHost $dbPort)) {
  Fail "PostgreSQL no responde en ${dbHost}:$dbPort. Iniciá el servicio (por ejemplo, como administrador: Start-Service postgresql-x64-16)."
}

# El puerto elegido tiene que estar libre.
if (Test-Port '127.0.0.1' $Port) {
  Fail "El puerto $Port ya está en uso. ¿Ya hay una instancia corriendo? Probá otro con: .\start.ps1 -Port 9000"
}

# Motor de puntos: se arranca solo si no hay uno funcionando.
$engineUrl = if ($config['ENGINE_URL']) { $config['ENGINE_URL'] } else { 'http://127.0.0.1:8080' }
$engine = $null
if (Test-Engine $engineUrl) {
  Write-Host 'Motor de puntos ya en marcha.'
} else {
  $exe = Find-Engine
  if (-not $exe) { Fail 'No se encontró el motor compilado. Ejecutá install.ps1.' }
  New-Item -ItemType Directory -Force -Path "$root\logs" | Out-Null
  $env:HOST = '127.0.0.1'   # el motor no tiene autenticación: solo esta máquina
  $env:PORT = ([uri]$engineUrl).Port
  $engine = Start-Process -FilePath $exe -WorkingDirectory $root -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput "$root\logs\engine.log" -RedirectStandardError "$root\logs\engine.err.log"
  $ready = $false
  for ($i = 0; $i -lt 20 -and -not $ready; $i++) {
    Start-Sleep -Milliseconds 500
    $ready = Test-Engine $engineUrl
  }
  if (-not $ready) {
    if (-not $engine.HasExited) { Stop-Process -Id $engine.Id -Force }
    Fail 'El motor de puntos no respondió. Revisá logs\engine.err.log.'
  }
  Write-Host 'Motor de puntos iniciado.'
}

$bindHost = if ($Network) { '0.0.0.0' } else { '127.0.0.1' }
Write-Host "`nLoyalty en marcha: http://127.0.0.1:$Port   (Ctrl+C para detener)" -ForegroundColor Green
if ($Network) {
  Write-Host 'Accesible desde la red local. Windows puede pedir permiso en el firewall.' -ForegroundColor Yellow
  Write-Host 'Usalo solo en una red de confianza: las sesiones viajan sin cifrar (HTTP).' -ForegroundColor Yellow
}

Push-Location "$root\api"   # el .env se lee relativo a esta carpeta
try {
  & $python -m uvicorn app.main:app --host $bindHost --port $Port
} finally {
  Pop-Location
  if ($engine -and -not $engine.HasExited) {
    Stop-Process -Id $engine.Id -Force
    Write-Host 'Motor de puntos detenido.'
  }
}