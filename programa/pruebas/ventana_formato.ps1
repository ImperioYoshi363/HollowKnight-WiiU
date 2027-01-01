# El formato en la ventana: .wuhb o instalable. Dos partes, que se pueden correr a la vez. No borra nada; $out no debe existir.
#   ventana_formato.ps1 real  <programa.exe> <out> <juego> <trabajo: el que deja "instalable.py ... preparar"> <otp.bin, en la raiz de su unidad> <letra libre, W:>
#   ventana_formato.ps1 nuevo <programa.exe> <out> <copia de la carpeta motor con motor_falso.py como constructor.py> - <otp.bin>
param([string]$parte,[string]$exe,[string]$out,[string]$juego,[string]$trabajo,[string]$otp,[string]$letra='W:')
$ErrorActionPreference='Stop'; if(Test-Path $out){ throw "$out ya existe" }
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public static class U{[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr d,uint f);[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);public struct R{public int l,t,r,b;}[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();}'
[void][U]::SetProcessDPIAware(); $A=[System.Windows.Automation.AutomationElement]; $script:bad=0
New-Item -ItemType Directory "$out\ajustes" | Out-Null; $env:HKWIIU_AJUSTES="$out\ajustes"; $ini="$out\ajustes\ajustes.ini"
function Open { $script:p=Start-Process $exe -PassThru; for($i=0;$i -lt 80 -and [int64]$p.MainWindowHandle -eq 0;$i++){Start-Sleep -m 100;$p.Refresh()}; Start-Sleep -m 900 }
function Find($id){ $A::FromHandle($p.MainWindowHandle).FindFirst('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::AutomationIdProperty,$id))) }
function Name($id){ $e=Find $id; if($e -and !$e.Current.IsOffscreen){$e.Current.Name}else{''} }
function On($id){ $e=Find $id; $e -and !$e.Current.IsOffscreen -and $e.Current.IsEnabled }
function Press($id){ (Find $id).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -m 400 }
function Elige($e){ $e.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select(); Start-Sleep -m 400 }
function Tarjeta($u){ $r=$A::FromHandle($p.MainWindowHandle).FindAll('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty,[System.Windows.Automation.ControlType]::RadioButton))) | Where-Object {$_.Current.Name -match "$u"}; if($r){Elige $r; $true}else{$false} }
function Textos { $A::FromHandle($p.MainWindowHandle).FindAll('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty,[System.Windows.Automation.ControlType]::Text))) | Where-Object {$_.Current.BoundingRectangle.Height -gt 0} | ForEach-Object {$_.Current.Name} }
function Until($s,$que){ for($i=0;$i -lt $s*10;$i++){ if(& $que){return $true}; Start-Sleep -m 100 }; $false }
function Shot($n){ $r=New-Object U+R; [void][U]::GetWindowRect($p.MainWindowHandle,[ref]$r); $b=New-Object Drawing.Bitmap ($r.r-$r.l),($r.b-$r.t); $g=[Drawing.Graphics]::FromImage($b); $d=$g.GetHdc(); [void][U]::PrintWindow($p.MainWindowHandle,$d,2); $g.ReleaseHdc($d); $b.Save("$out\$n.png"); $g.Dispose(); $b.Dispose() }
function Check($what,$ok){ if($ok){"BIEN  $what"}else{$script:bad++;"MAL   $what"} }
function Close-It { if($p -and !$p.HasExited){ [void]$p.CloseMainWindow(); if(!$p.WaitForExit(4000)){"la ventana sigue abierta: $($p.Id)"} } }
if($parte -eq 'real'){
if(Test-Path "$letra\"){ throw "$letra esta ocupada" }; New-Item -ItemType Directory "$out\tarjeta\wiiu\apps\HollowKnight" | Out-Null; Set-Content "$out\tarjeta\wiiu\apps\HollowKnight\save1.dat" 'mia'; subst.exe $letra "$out\tarjeta"
try { $env:HKWIIU_TARJETA=$letra; [IO.File]::WriteAllText($ini,"idioma=es`r`njuego=$juego`r`ntrabajo=$trabajo`r`nritmo=normal`r`n"); Open
Check 'con ajustes de la 1.0: .wuhb elegido' (Until 10 { (Find 'Wuhb').GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected -and (On 'Crear') }); Check '  y el juego ya esta' ((Name 'Crear') -match 'copiarlo'); Check '  sin pedir llaves' (!(On 'ElegirLlave')); Shot '1_wuhb'
Elige (Find 'Wup'); Check 'instalable: pide el otp.bin y no deja seguir' ((Name 'LlaveTexto') -match 'Dumpling' -and !(On 'Crear') -and (Name 'Crear') -ceq 'Crear el instalable')
foreach($n in 1,2,3,0){ Press 'CambiarIdioma'; Press "Idioma$n"; Start-Sleep -m 300; Shot "2_wup_$n" }; Close-It
Check 'recuerda el formato' ((Get-Content $ini) -contains 'formato=wup'); $env:HKWIIU_TARJETA="$letra,$(Split-Path -Qualifier $otp)"; Open
Check 'encuentra el otp.bin de la tarjeta' (Until 10 { (Name 'LlaveTexto') -match 'otp\.bin' -and (On 'Crear') }); "      $((Name 'LlaveTexto') -replace "`n",' / ')"; Shot '3_con_llave'; Close-It
$env:HKWIIU_TARJETA=$letra; Open; Check 'y lo recuerda' (Until 10 { On 'Crear' })
Press 'Crear'; Start-Sleep -m 700; $t=Textos; Check 'solo enseña el paso del instalable' (($t -contains 'Armar y comprobar el instalable') -and !($t -match 'Extraer el juego')); Shot '4_marcha'
Check 'lo arma' (Until 40 { On 'Abrir' }); Start-Sleep -m 500; Check '  y dice que se instala' ((Name 'ListoNota') -match 'se instala desde la consola'); Shot '5_listo'
[void](Until 5 { Tarjeta $letra }); Press 'Copiar'; Check 'lo copia' (Until 30 { (Name 'ListoTitulo') -ceq 'Copiado y comprobado' }); Shot '6_copiado'
$x=Get-ChildItem "$trabajo\Hollow Knight Wii U (WUP)\install\HollowKnightWiiU"; Check '  a install\HollowKnightWiiU, igual' ($x.Count -gt 10 -and !($x | Where-Object { (Get-FileHash $_.FullName).Hash -ne (Get-FileHash "$letra\install\HollowKnightWiiU\$($_.Name)").Hash })); Check '  sin tocar las partidas' ((Get-Content "$letra\wiiu\apps\HollowKnight\save1.dat") -ceq 'mia')
Press 'Volver'; Check 'ya esta: no pide nada' (Until 3 { (Name 'Crear') -match 'copiarlo' -and !(On 'ElegirLlave') }); Shot '7_ya'
$j="$trabajo\instalable.json"; [IO.File]::WriteAllText($j,([IO.File]::ReadAllText($j) -replace '"rpx": "....','"rpx": "0000')); Check 'hecho con otra version: lo dice' (Until 6 { (Name 'WupViejo') -match 'otra versi' -and (Name 'Crear') -ceq 'Crear el instalable' }); Shot '8_viejo'
Elige (Find 'Wuhb'); Check 'y el .wuhb sigue ahi' ((Name 'Crear') -match 'copiarlo' -and !(Name 'WupViejo')); Close-It } finally { Close-It; subst.exe $letra /D } }
if($parte -eq 'nuevo'){
$env:HKWIIU_TARJETA='-'; $env:HKWIIU_MOTOR=$juego; $env:FALSO_REG="$out\motor.txt"; $env:FALSO_TRABAJO="$env:SystemDrive\hkf$PID"; $env:FALSO=''; New-Item -ItemType Directory "$out\juego falso\hollow_knight_Data" | Out-Null; $env:FALSO_JUEGO="$out\juego falso"
Set-Content "$out\juego falso\hollow_knight.exe" 'x'; Set-Content "$out\juego falso\hollow_knight_Data\globalgamemanagers" 'x'; [IO.File]::WriteAllText($ini,"idioma=es`r`ntrabajo=$out\t`r`notp=$otp`r`n"); $T="$out\t"
if($T.Length -gt 60){ throw "$T es muy larga para la ventana" }
try { Open; Check 'un juego nuevo' (Until 10 { On 'Crear' }); "      $(Name 'EspacioTexto')"; Elige (Find 'Wup'); Check 'con el instalable hace falta mas disco' ((Name 'EspacioTexto') -match ' 31 GB'); Shot '1_inicio'
Press 'Crear'; Start-Sleep -m 900; $t=Textos; Check 'enseña todos los pasos y el del instalable' (($t -contains 'Armar y comprobar el instalable') -and ($t -match 'Extraer el juego')); Shot '2_marcha'; Check 'termina' (Until 15 { On 'Abrir' }); Start-Sleep -m 400; Shot '3_listo'
Check 'se lo pide asi al motor' ((Get-Content "$out\motor.txt" | Select-Object -Last 1) -match '"formato": "wup", "otp": "'); Close-It } finally { Close-It } }
"FALLOS: $bad"
