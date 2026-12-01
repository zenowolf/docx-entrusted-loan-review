# DocX 审单台 · Windows 一键安装
# 用法（在仓库根目录）：powershell -ExecutionPolicy Bypass -File deploy\install.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Resolve-Python {
    if ($env:DOCX_PYTHON) { return $env:DOCX_PYTHON }
    foreach ($c in @('python', 'py')) {
        $p = Get-Command $c -ErrorAction SilentlyContinue
        if ($p) { return $p.Source }
    }
    throw '未找到 Python，请先安装 Python 3.10+ 或设置 DOCX_PYTHON'
}

$py = Resolve-Python
Write-Host "[1/3] 创建虚拟环境 .venv"
if (-not (Test-Path "$root\.venv\Scripts\python.exe")) {
    & $py -m venv "$root\.venv"
}
$vpy = "$root\.venv\Scripts\python.exe"

Write-Host "[2/3] 安装依赖（OCR 用本地 onnxruntime，首次约数百 MB）"
& $vpy -m pip install --upgrade pip
& $vpy -m pip install -r "$root\requirements.txt"

Write-Host "[3/3] 建表与初始化 14 关技能卡"
$env:PYTHONIOENCODING = 'utf-8'
& $vpy -X utf8 "$root\deploy\init_db.py"

Write-Host ''
Write-Host '安装完成。启动：powershell -ExecutionPolicy Bypass -File deploy\start.ps1'
