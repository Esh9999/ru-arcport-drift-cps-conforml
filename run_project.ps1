$ErrorActionPreference = "Stop"

Write-Host "RU-ArcPort Drift-CPS project launch" -ForegroundColor Green

Write-Host "Python version:"
python --version

Write-Host "Running project..."
python main.py

Write-Host ""
Write-Host "Done. Check folders: outputs and figures." -ForegroundColor Green
