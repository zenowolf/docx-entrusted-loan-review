# DocX 审单台 · 启动后端（前台运行，Ctrl+C 退出）
# 用法：powershell -ExecutionPolicy Bypass -File deploy\start.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

$py = if ($env:DOCX_PYTHON) { $env:DOCX_PYTHON }
      elseif (Test-Path "$root\.venv\Scripts\python.exe") { "$root\.venv\Scripts\python.exe" }
      else { (Get-Command python).Source }

if (-not $env:DOCX_DATA) { $env:DOCX_DATA = Join-Path $env:USERPROFILE '.docx-data' }
if (-not $env:DOCX_PORT) { $env:DOCX_PORT = '8787' }
if (-not $env:DOCX_HOST) { $env:DOCX_HOST = '127.0.0.1' }
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "docx-api 启动中：$($env:DOCX_HOST):$($env:DOCX_PORT)  数据根=$($env:DOCX_DATA)"
Set-Location (Join-Path $root 'server')
& $py -X utf8 app.py
