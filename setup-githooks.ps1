# Run once per clone: register local pre-commit hook path for this repository.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
git config core.hooksPath githooks
Write-Host "Set core.hooksPath to githooks (this repo). Pre-commit will block user_communities.json and .env files."
