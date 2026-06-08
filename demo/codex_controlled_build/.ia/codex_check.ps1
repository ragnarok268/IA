if (Get-Command ia -ErrorAction SilentlyContinue) {
    ia check
} elseif ($env:PYTHONPATH) {
    python -m ia.cli check
} else {
    Write-Error 'IA is not installed and PYTHONPATH is not set.'
    exit 2
}
