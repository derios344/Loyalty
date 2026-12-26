<#
  Instala Loyalty en esta máquina: entorno de Python, .env, base de datos,
  migraciones, motor de puntos y panel web. Se puede ejecutar más de una vez.

  Uso:  powershell -ExecutionPolicy Bypass -File .\install.ps1
        .\install.ps1 -Rebuild     (recompila motor y panel, por ejemplo tras actualizar)
#>
param(
  [switch]$Rebuild
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root

function Step([string]$text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Fail([string]$text) { Write-Host "`nERROR: $text" -ForegroundColor Red; exit 1 }

# Los programas externos (pip, cargo, npm) escriben avisos normales por stderr;
# con 'Stop' PowerShell los trataría como errores, así que acá se relaja.
function Run([scriptblock]$command, [string]$what) {
  $previous = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  try { & $command } finally { $ErrorActionPreference = $previous }
  if ($LASTEXITCODE -ne 0) { Fail "Falló $what." }
}

function Capture([scriptblock]$command) {
  $previous = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  try { & $command } finally { $ErrorActionPreference = $previous }
}

function New-Secret([int]$bytes) {
  $buffer = New-Object byte[] $bytes
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $rng.GetBytes($buffer)
  $rng.Dispose()
  -join ($buffer | ForEach-Object { $_.ToString('x2') })
}

function Read-EnvFile([string]$path) {
  $values = @{}
  foreach ($line in Get-Content $path) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
      $values[$Matches[1]] = $Matches[2].Trim('"').Trim("'")
    }
  }
  $values
}

function Find-Psql {
  $command = Get-Command psql -ErrorAction SilentlyContinue
  if ($command) { return $command.Source }
  $found = Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\psql.exe' -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -First 1
  if ($found) { return $found.FullName }
  return $null
}

function Find-Engine {
  $candidates = @(
    (Join-Path $root 'bin\points-engine.exe'),
    (Join-Path $root 'points-engine\target\release\points-engine.exe')
  )
  foreach ($candidate in $candidates) { if (Test-Path $candidate) { return $candidate } }
  return $null
}

# -w: nunca pedir contraseña por teclado (si falta o es incorrecta, falla de inmediato).
function Test-Database([string]$url) {
  Capture { & $psql -w $url -tAqc 'SELECT 1' 2>&1 | Out-Null }
  return ($LASTEXITCODE -eq 0)
}

# ---------------------------------------------------------------- requisitos
Step 'Verificando requisitos'
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Fail 'No se encontró Python. Instalá la versión 3.11 o superior desde https://www.python.org/downloads/ (marcá "Add python.exe to PATH") y volvé a ejecutar.'
}
$pythonOk = Capture { python -c 'import sys; print(sys.version_info >= (3, 11))' 2>$null }
if ("$pythonOk".Trim() -ne 'True') {
  Fail 'Se necesita Python 3.11 o superior instalado de verdad (el acceso directo de Microsoft Store no alcanza).'
}
$psql = Find-Psql
if (-not $psql) {
  Fail 'No se encontró PostgreSQL. Instalá la versión 16 desde https://www.postgresql.org/download/windows/ y volvé a ejecutar.'
}
$env:PGCONNECT_TIMEOUT = '5'   # ninguna conexión a PostgreSQL espera más de 5 segundos
Write-Host 'Python y PostgreSQL encontrados.'

# ------------------------------------------------------------ entorno python
Step 'Entorno de Python'
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
  Run { python -m venv "$root\.venv" } 'la creación del entorno virtual'
}
Run { & $venvPython -m pip install --quiet --upgrade pip } 'la actualización de pip'
Run { & $venvPython -m pip install --quiet -r "$root\api\requirements.txt" } 'la instalación de dependencias'

# ------------------------------------------------------------------- .env
Step 'Configuración (.env)'
$envPath = Join-Path $root '.env'
if (-not (Test-Path $envPath)) {
  $text = [System.IO.File]::ReadAllText((Join-Path $root '.env.example'))
  $text = $text -replace '(?m)^DATABASE_URL=[^\r\n]*', "DATABASE_URL=postgresql://loyalty:$(New-Secret 16)@127.0.0.1:5432/loyalty"
  $text = $text -replace '(?m)^JWT_SECRET=[^\r\n]*', "JWT_SECRET=$(New-Secret 32)"
  # UTF-8 sin BOM: con BOM, la primera variable queda con un carácter invisible.
  [System.IO.File]::WriteAllText($envPath, $text, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host 'Se creó .env con claves generadas para esta instalación.'
} else {
  Write-Host '.env ya existe: se conserva tal cual.'
}

# ---------------------------------------------------------- base de datos
Step 'Base de datos'
$config = Read-EnvFile $envPath
$dbUrl = $config['DATABASE_URL']
if (-not ($dbUrl -match '^postgres(?:ql)?://([^:/@]+):([^@]*)@([^:/]+)(?::(\d+))?/([^?]+)')) {
  Fail 'DATABASE_URL del .env no tiene el formato postgresql://usuario:clave@host:puerto/base.'
}
$dbUser = $Matches[1]
$dbPass = [uri]::UnescapeDataString($Matches[2])
$dbHost = $Matches[3]
$dbPort = if ($Matches[4]) { $Matches[4] } else { '5432' }
$dbName = $Matches[5]

if (Test-Database $dbUrl) {
  Write-Host 'La base de datos ya está lista.'
} else {
  Write-Host "No se pudo entrar con el usuario '$dbUser'. Se va a crear."
  if ($dbHost -notin @('127.0.0.1', 'localhost')) {
    Fail "La base está en '$dbHost'. Solo creo bases en esta máquina; creala a mano y revisá DATABASE_URL."
  }
  if ($dbUser -eq 'postgres' -or $dbUser -notmatch '^[a-z0-9_]+$' -or $dbName -notmatch '^[a-z0-9_]+$' -or $dbPass.Contains("'")) {
    Fail 'Con estos datos no puedo crear la base automáticamente. Usá un usuario y una base propios (minúsculas, números y guion bajo) o creala a mano como indica el README.'
  }
  Write-Host "Si el usuario '$dbUser' ya existía con otra clave, se le va a poner la del .env."
  Write-Host ''
  Write-Host "Escribí la contraseña del usuario 'postgres' y apretá Enter." -ForegroundColor Yellow
  Write-Host '(Mientras escribís puede no verse nada: es normal.)' -ForegroundColor Yellow
  $secure = Read-Host "Contraseña de 'postgres'" -AsSecureString
  $env:PGPASSWORD = (New-Object System.Net.NetworkCredential('', $secure)).Password
  try {
    $roleExists = Capture { & $psql -w -h $dbHost -p $dbPort -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname = '$dbUser'" }
    if ($LASTEXITCODE -ne 0) {
      Fail 'No se pudo conectar como postgres. Revisá la contraseña y que el servicio de PostgreSQL esté en marcha.'
    }
    $verb = if ("$roleExists".Trim() -eq '1') { 'ALTER' } else { 'CREATE' }
    Run { & $psql -w -h $dbHost -p $dbPort -U postgres -c "$verb USER $dbUser WITH PASSWORD '$dbPass'" } 'la creación del usuario'
    $dbExists = Capture { & $psql -w -h $dbHost -p $dbPort -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$dbName'" }
    if ("$dbExists".Trim() -ne '1') {
      Run { & $psql -w -h $dbHost -p $dbPort -U postgres -c "CREATE DATABASE $dbName OWNER $dbUser" } 'la creación de la base'
    }
  } finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
  }
  if (-not (Test-Database $dbUrl)) { Fail 'La base se creó pero no se puede entrar con los datos del .env.' }
}

Step 'Migraciones'
Push-Location "$root\api"
try { Run { & $venvPython -m alembic upgrade head } 'las migraciones' } finally { Pop-Location }

# ----------------------------------------------------------- motor de puntos
Step 'Motor de puntos'
if ((Find-Engine) -and -not $Rebuild) {
  Write-Host 'Motor ya disponible.'
} elseif (Get-Command cargo -ErrorAction SilentlyContinue) {
  Write-Host 'Compilando el motor (la primera vez tarda unos minutos)...'
  Push-Location "$root\points-engine"
  try { Run { cargo build --release } 'la compilación del motor' } finally { Pop-Location }
} elseif (Find-Engine) {
  Write-Host 'Rust no está instalado: se usa el motor ya disponible.'
} else {
  Fail 'No hay un motor compilado ni Rust para compilarlo. Instalá Rust desde https://rustup.rs y volvé a ejecutar.'
}

# --------------------------------------------------------------- panel web
Step 'Panel web'
$panelReady = Test-Path "$root\web\dist\index.html"
if ($panelReady -and -not $Rebuild) {
  Write-Host 'Panel ya compilado.'
} elseif (Get-Command npm.cmd -ErrorAction SilentlyContinue) {
  Push-Location "$root\web"
  try {
    Run { npm.cmd install } 'npm install'
    Run { npm.cmd run build } 'la compilación del panel'
  } finally { Pop-Location }
} elseif ($panelReady) {
  Write-Host 'Node.js no está instalado: se usa el panel ya compilado.'
} else {
  Fail 'No hay un panel compilado ni Node.js para compilarlo. Instalá la versión LTS desde https://nodejs.org y volvé a ejecutar.'
}

Write-Host "`nListo. Para arrancar el sistema:  .\start.ps1" -ForegroundColor Green
Write-Host 'La primera vez, abrí el panel y creá la cuenta del dueño del negocio.'