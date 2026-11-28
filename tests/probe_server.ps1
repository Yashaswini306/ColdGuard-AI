$proc = Start-Process python -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000" -RedirectStandardOutput "uv_out.log" -RedirectStandardError "uv_err.log" -PassThru
Start-Sleep -Seconds 6
try {
    $health = curl.exe -s http://127.0.0.1:8000/api/health
    Write-Output "HEALTH_RESPONSE: $health"
    $docs = curl.exe -s -I http://127.0.0.1:8000/docs | Select-String "HTTP/"
    Write-Output "DOCS_STATUS: $docs"
} finally {
    if (-not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
    }
}
Write-Output "=== UV_OUT ==="
Get-Content uv_out.log -Raw
Write-Output "=== UV_ERR ==="
Get-Content uv_err.log -Raw
