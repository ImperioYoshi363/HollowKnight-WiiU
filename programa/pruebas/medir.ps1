# Cada 5 s: hora, memoria libre, procesos del conversor (cuantos, suma y mayor, en MB) y disco libre.  medir.ps1 <carpeta del motor> <unidad> <salida>
param([string]$motor,[string]$unidad,[string]$out)
while($true){ $o=Get-CimInstance Win32_OperatingSystem; $q=@(Get-Process python,ffmpeg,AssetRipper* -ErrorAction SilentlyContinue | Where-Object {$_.Path -like "$motor*" -or $_.Path -like '*prueba completa*'}); $m=@($q | ForEach-Object {[int]($_.PrivateMemorySize64/1MB)}); $s=$m | Measure-Object -Sum -Maximum
('{0} {1} {2} {3} {4} {5:N1}' -f (Get-Date -Format HH:mm:ss),[int]($o.FreePhysicalMemory/1024),$q.Count,$s.Sum,$s.Maximum,((Get-PSDrive $unidad).Free/1GB)) | Out-File -Append -Encoding ascii $out; Start-Sleep 5 }
