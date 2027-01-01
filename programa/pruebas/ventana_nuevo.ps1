# Abre la ventana de verdad sobre un juego ya hecho con otra version y pulsa Actualizar. No borra nada: escribe solo en las carpetas que se le dan.
#   ventana_nuevo.ps1 <programa.exe> <carpeta nueva para ajustes y fotos> <carpeta de trabajo de prueba> <juego>
param([string]$exe,[string]$out,[string]$trabajo,[string]$juego)
$ErrorActionPreference='Stop'; if(Test-Path $out){ throw "$out ya existe" }
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public static class U{[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr d,uint f);[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);public struct R{public int l,t,r,b;}[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();}'
[void][U]::SetProcessDPIAware(); $A=[System.Windows.Automation.AutomationElement]; $script:bad=0
New-Item -ItemType Directory "$out\ajustes" | Out-Null; $env:HKWIIU_AJUSTES="$out\ajustes"
[IO.File]::WriteAllText("$out\ajustes\ajustes.ini","idioma=es`r`njuego=$juego`r`ntrabajo=$trabajo`r`nritmo=normal`r`n")
function Find($id){ $A::FromHandle($p.MainWindowHandle).FindFirst('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::AutomationIdProperty,$id))) }
function Name($id){ $e=Find $id; if($e -and !$e.Current.IsOffscreen){$e.Current.Name}else{''} }
function On($id){ $e=Find $id; $e -and !$e.Current.IsOffscreen -and $e.Current.IsEnabled }
function Press($id){ (Find $id).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -m 400 }
function Until($s,$que){ for($i=0;$i -lt $s*10;$i++){ if(& $que){return $true}; Start-Sleep -m 100 }; $false }
function Shot($n){ $r=New-Object U+R; [void][U]::GetWindowRect($p.MainWindowHandle,[ref]$r); $b=New-Object Drawing.Bitmap ($r.r-$r.l),($r.b-$r.t); $g=[Drawing.Graphics]::FromImage($b); $d=$g.GetHdc(); [void][U]::PrintWindow($p.MainWindowHandle,$d,2); $g.ReleaseHdc($d); $b.Save("$out\$n.png"); $g.Dispose(); $b.Dispose() }
function Check($what,$ok){ if($ok){"BIEN  $what"}else{$script:bad++;"MAL   $what"} }
$p=Start-Process $exe -PassThru; for($i=0;$i -lt 80 -and [int64]$p.MainWindowHandle -eq 0;$i++){Start-Sleep -m 100;$p.Refresh()}; Start-Sleep -m 900
try {
Check 'ofrece la version nueva' (Until 10 { On 'Actualizar' }); "      $(Name 'NuevoTitulo')"; Check '  y tambien copiar a la SD' (On 'Crear'); Shot '1_es'
foreach($n in 1,2,3,0){ Press 'CambiarIdioma'; Press "Idioma$n"; Start-Sleep -m 300; Shot "2_idioma$n" }
Press 'Actualizar'; Shot '3_actualizando'; Check 'termina y lo dice' (Until 15 { (Name 'CapaTitulo') -match '1\.\d' }); "      $(Name 'CapaTitulo') / $(Name 'CapaTexto')"; Shot '4_hecho'
Press 'CapaSi'; Start-Sleep -m 600; "      pagina siguiente: $(Name 'ListoTitulo')"; Shot '5_despues'; if(On 'Volver'){ Press 'Volver' }
Start-Sleep 3; Check 'ya no lo ofrece' (!(On 'Actualizar')); Shot '6_inicio'
} finally { [void]$p.CloseMainWindow(); if(!$p.WaitForExit(4000)){"la ventana sigue abierta: $($p.Id)"} }
"FALLOS: $bad"
