$ErrorActionPreference = "Stop"

Write-Host "Git upload helper" -ForegroundColor Green
Write-Host "Before running this script, create an empty repository on GitHub."
Write-Host "Example repository name: ru-arcport-drift-cps"
Write-Host ""

$repoUrl = Read-Host "Paste your GitHub repository URL"

if (-not (Test-Path ".git")) {
    git init
}

git branch -M main
git add .
git commit -m "Initial project version"

try {
    git remote add origin $repoUrl
}
catch {
    git remote set-url origin $repoUrl
}

git push -u origin main

Write-Host "Project uploaded successfully." -ForegroundColor Green
