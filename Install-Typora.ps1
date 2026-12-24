$ErrorActionPreference = "Stop"
$root = Join-Path $env:APPDATA "Typora\plugins"
$config = Join-Path $root "settings\plugins.json"
if (Get-Process -Name Typora -ErrorAction SilentlyContinue) { throw "Close Typora first." }
if (!(Test-Path $config)) { throw "Typora plugin core and its settings must already exist. See README." }
$dest = Join-Path $root "plugins\mathlink-bridge"
if (Test-Path $dest) { throw "mathlink-bridge already exists. No files changed." }
$settings = Get-Content -LiteralPath $config -Raw -Encoding UTF8 | ConvertFrom-Json
if ($settings -isnot [pscustomobject]) { throw "Unsupported settings file." }
$settings | Add-Member NoteProperty "mathlink-bridge" $true -Force
$backup = "$config.bak-$(Get-Date -Format yyyyMMddHHmmss)"
Copy-Item -LiteralPath $config -Destination $backup -ErrorAction Stop
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "mathlink-bridge") -Destination $dest -Recurse
[IO.File]::WriteAllText($config, ($settings | ConvertTo-Json -Depth 80), [Text.UTF8Encoding]::new($false))
Write-Host "Installed. Settings backup: $backup"
