Get-CimInstance Win32_Process |
  Where-Object {
    ($_.Name -match 'python|node|npm') -and (
      $_.CommandLine -match 'ilovemydocs\\backend|ilovemydocs\\frontend|manage.py runserver|vite'
    )
  } |
  ForEach-Object {
    Write-Host "Stopping PID $($_.ProcessId): $($_.Name)"
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
  }
Write-Host "Done."
