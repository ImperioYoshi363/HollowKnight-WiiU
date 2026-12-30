# La ventana con un motor fingido (motor_falso.py). Partes sueltas, que se pueden correr a la vez (ventana.sh las corre todas):
#   entero: idioma, crear, terminar, limpiar    parar: a medias, idiomas, detener, cerrar    fallos    faltan: sin juego, sin motor    sd: copiar (con una unidad de mentira)
param([string]$exe,[string]$out,[string]$python,[string]$parte)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public static class U{[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr d,uint f);[DllImport("user32.dll")]public static extern bool GetWindowRect(IntPtr h,out R r);public struct R{public int l,t,r,b;}[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();}'
[void][U]::SetProcessDPIAware()
$A=[System.Windows.Automation.AutomationElement]; $script:bad=0
if(Test-Path $out){ if(Test-Path "$out\motor\python"){[IO.Directory]::Delete("$out\motor\python")}; Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force "$out\motor","$out\ajustes","$out\juego falso\hollow_knight_Data" | Out-Null
New-Item -ItemType Junction -Path "$out\motor\python" -Target $python | Out-Null; Copy-Item "$PSScriptRoot\motor_falso.py" "$out\motor\constructor.py"
Set-Content "$out\juego falso\hollow_knight.exe" 'x'; Set-Content "$out\juego falso\hollow_knight_Data\globalgamemanagers" 'x'
$T="$PSScriptRoot\..\salida\t_$parte"; if(Test-Path $T){Remove-Item -Recurse -Force $T}; $T=[IO.Path]::GetFullPath($T); $env:HKWIIU_MOTOR="$out\motor"; $env:HKWIIU_AJUSTES="$out\ajustes"; $env:FALSO_REG="$out\motor.txt"; $env:FALSO_JUEGO="$out\juego falso"; $env:FALSO_TRABAJO=$T; $env:FALSO=''
$ini="$out\ajustes\ajustes.ini"
function Open { $script:p=Start-Process $exe -PassThru; for($i=0;$i -lt 80 -and [int64]$p.MainWindowHandle -eq 0;$i++){Start-Sleep -m 100;$p.Refresh()}; Start-Sleep -m 900 }
function Find($id){ $A::FromHandle($p.MainWindowHandle).FindFirst('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::AutomationIdProperty,$id))) }
function Name($id){ $e=Find $id; if($e -and !$e.Current.IsOffscreen){$e.Current.Name}else{''} }
function On($id){ $e=Find $id; $e -and !$e.Current.IsOffscreen -and $e.Current.IsEnabled }
function Press($id){ (Find $id).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep -m 400 }
# la elige a proposito: puede haber una SD de verdad puesta
function Tarjeta($u){ $r=$A::FromHandle($p.MainWindowHandle).FindAll('Descendants',(New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty,[System.Windows.Automation.ControlType]::RadioButton))) | Where-Object {$_.Current.Name -match "$u"}; if($r){$r.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select(); $true}else{$false} }
function Until($s,$que){ for($i=0;$i -lt $s*10;$i++){ if(& $que){return $true}; Start-Sleep -m 100 }; $false }
function Shot($n){ $r=New-Object U+R; [void][U]::GetWindowRect($p.MainWindowHandle,[ref]$r); $b=New-Object Drawing.Bitmap ($r.r-$r.l),($r.b-$r.t); $g=[Drawing.Graphics]::FromImage($b); $d=$g.GetHdc(); [void][U]::PrintWindow($p.MainWindowHandle,$d,2); $g.ReleaseHdc($d); $b.Save("$out\$n.png") }
function Check($what,$ok){ if($ok){"BIEN  $what"}else{$script:bad++;"MAL   $what"} }
function Close-It { if($p -and !$p.HasExited){ [void]$p.CloseMainWindow(); if(!$p.WaitForExit(3000)){$p.Kill()} } }
$cont='Continuar donde iba','Carry on where it left off','Continuar de onde parou',('Reprendre o'+[char]0xF9+' il en '+[char]0xE9+'tait')
Set-Content "$ini" 'idioma=es'
try {
if($parte -eq 'entero'){ Remove-Item $ini
Open; Check 'la primera vez pregunta el idioma' ((Name 'Idioma0') -and !(On 'Crear')); Shot '1_idioma'; Press 'Idioma0'
Check 'encuentra el juego y deja crear' (Until 6 { On 'Crear' }); Check 'boton Crear' ((Name 'Crear') -ceq 'Crear'); Shot '2_inicio'
Press 'Crear'; Check 'se ve el progreso' (Until 5 { (Name 'Porciento') -match '^[1-9]' }); [void](Until 8 { (Name 'Porciento') -match '^[67]\d' }); Shot '3_marcha'
Check 'termina' (Until 12 { On 'Abrir' }); Start-Sleep -m 600; Shot '4_listo'
Press 'Limpiar'; Check 'pregunta antes de borrar' ((Name 'CapaSi') -ceq 'Borrar'); Shot '5_borrar'; Press 'CapaNo'; Check 'cancelar no borra' (Test-Path "$T\hkdata")
Press 'Limpiar'; Press 'CapaSi'; Check 'borra' (Until 6 { (Name 'CopiaTexto') -match '17' }); Check 'ya no ofrece borrar' (!(On 'Limpiar')); Shot '6_limpio'
Press 'Volver'; Check 'ya creado' ((Name 'Crear') -match 'SD'); Shot '7_inicio_listo'; Close-It }
if($parte -eq 'parar'){ New-Item -ItemType Directory "$T\work\done" | Out-Null; $env:FALSO='lento'
Open; Check 'recuerda el idioma' (!(Name 'Idioma0')); [void](Until 6 { On 'Crear' })
foreach($n in 1,2,3,0){ Press 'CambiarIdioma'; Press "Idioma$n"; Start-Sleep -m 300; Check "idioma $n" ((Name 'Crear') -ceq $cont[$n]); Shot "8_inicio_$n" }
Press 'Crear'; [void](Until 10 { (Get-Content $env:FALSO_REG | Select-Object -Last 1) -match 'hijo' }); $hijo=[int](((Get-Content $env:FALSO_REG | Select-Object -Last 1) | ConvertFrom-Json)[1])
foreach($n in 3,0){ Press 'CambiarIdioma'; Press "Idioma$n"; Start-Sleep -m 300; Shot "9_marcha_$n" }
[void]$p.CloseMainWindow(); Start-Sleep -m 600; Check 'cerrar a medias pregunta' ((Name 'CapaSi') -ceq 'Detener y cerrar'); Shot '10_cerrar'; Press 'CapaNo'; Check 'y puede seguir' (On 'Detener')
Press 'Detener'; Check 'detener vuelve al inicio' (Until 5 { On 'Crear' }); Check 'no deja nada corriendo' (!(Get-Process -Id $hijo -ErrorAction SilentlyContinue))
Press 'Crear'; Start-Sleep 3; [void]$p.CloseMainWindow(); Start-Sleep -m 500; Press 'CapaSi'; Check 'detener y cerrar cierra' ($p.WaitForExit(5000)) }
if($parte -eq 'fallos'){
foreach($c in 'descarga','paso','incompleto','en_uso'){ $env:FALSO="error:$c"; Open; [void](Until 6 { On 'Crear' }); Press 'Crear'; Check "fallo $c" (Until 10 { (Name 'CapaTitulo') -match 'No se pudo' }); Shot "11_$c"; Press 'CapaNo'; Check "  y se puede reintentar" (On 'Crear'); Close-It }
$env:FALSO='muere'; Open; [void](Until 6 { On 'Crear' }); Press 'Crear'; Check 'si el motor muere, lo dice' (Until 10 { (Name 'CapaTitulo') -match 'No se pudo' }); Press 'CapaNo'; Close-It }
if($parte -eq 'faltan'){ $env:FALSO_JUEGO=''; Open; Check 'sin juego: lo dice y no deja crear' (Until 6 { (Name 'JuegoTexto') -match 'No encontr' }); Check '  boton apagado' (!(On 'Crear')); Shot '12_sin_juego'; Close-It
$env:HKWIIU_MOTOR="$out\nada"; Open; Check 'sin descomprimir: lo explica' ((Name 'CapaTitulo') -match 'motor'); Shot '13_sin_motor'; Close-It }
if($parte -eq 'sd'){ $hay=[IO.DriveInfo]::GetDrives().Name; $u=90..75 | ForEach-Object {[char]$_+':'} | Where-Object {$hay -notcontains "$_\"} | Select-Object -First 1; New-Item -ItemType Directory "$out\tarjeta\wiiu","$T\hkdata","$T\Hollow Knight Wii U" | Out-Null; Set-Content "$T\terminado.json" '{}'; Set-Content $ini "idioma=es`r`ntrabajo=$T"
subst.exe $u "$out\tarjeta"; try { "unidad de mentira $u"; Open; [void](Until 6 { On 'Crear' }); Press 'Crear'; Check 've la tarjeta' (Until 5 { Tarjeta $u }); Check 'deja copiar' (On 'Copiar'); Shot '14_tarjeta'
Press 'Copiar'; Check 'mira lo que ya hay' (Until 4 { (Name 'CopiaTexto') -match 'Comprobando' }); Check 'copia' (Until 5 { (Name 'CopiaTexto') -match 'Copiando' }); Start-Sleep -m 900; Shot '15_copiando'; Check 'termina' (Until 8 { (Name 'ListoTitulo') -match 'Copiado' }); Shot '16_copiado'
Check 'copio a esa unidad' ((Get-Content $env:FALSO_REG | Select-Object -Last 1) -match "`"unidad`": `"$u")
$env:FALSO='error:sd_llena'; Close-It; Open; [void](Until 6 { On 'Crear' }); Press 'Crear'; [void](Until 5 { Tarjeta $u }); Press 'Copiar'; Check 'no cabe: lo dice' (Until 6 { (Name 'CapaTexto') -match '5.1 GB' }); Shot '17_llena'; Press 'CapaNo'; Check '  y vuelve a la tarjeta' (On 'Copiar') } finally { Close-It; subst.exe $u /D } }
if($parte -eq 'fotos'){ $env:FALSO='lento'; Open; [void](Until 6 { On 'Crear' }); Press 'Crear'; [void](Until 10 { (Get-Content $env:FALSO_REG | Select-Object -Last 1) -match 'hijo' }); Shot 'ventana_es'; Press 'CambiarIdioma'; Press 'Idioma1'; Start-Sleep -m 400; Shot 'window_en'; Press 'Detener'; Close-It }
if($parte -eq 'real'){ $env:HKWIIU_MOTOR=$null; Open; Check 'el motor de verdad encuentra el juego' (Until 15 { On 'Crear' }); (Name 'JuegoTexto'),(Name 'TrabajoTexto'),(Name 'EspacioTexto'); Start-Sleep 1; Shot '18_real'; Close-It }
"ordenes al motor:"; Get-Content "$out\motor.txt" -Encoding utf8 -ErrorAction SilentlyContinue | Select-Object -Unique
} finally { Close-It }
"FALLOS: $bad"
