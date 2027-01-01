// App.cs: la ventana de "Hollow Knight para Wii U". Pregunta lo justo y maneja motor/constructor.py, que hace el trabajo y avisa
// de como va con una linea JSON por aviso. Todo lo que arranca va en un "job" de Windows: si la ventana se cierra, se cierra.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Media;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Shell;
using System.Windows.Threading;

[assembly: AssemblyTitle("Hollow Knight para Wii U")]
[assembly: AssemblyProduct("Hollow Knight para Wii U")]
[assembly: AssemblyCopyright("ImperioYoshi363, GPL-3.0-or-later")]
[assembly: AssemblyVersion("1.2.0.0")]
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.7.2")]

class App
{
    static readonly string[] IdPasos = { "herramientas", "extraer", "indices", "objetos", "salas", "empacar", "juego", "decorados", "videos", "dibujos", "final", "instalable" };
    const int LargoMaximo = 60;          // de la carpeta de trabajo: dentro hay rutas largas y Windows corta en 260

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint PrivateExtractIcons(string f, int i, int w, int h, IntPtr[] ic, uint[] id, uint n, uint fl);
    [DllImport("user32.dll")] static extern bool DestroyIcon(IntPtr h);
    [DllImport("user32.dll")] static extern bool FlashWindow(IntPtr h, bool b);

    readonly string dir = AppDomain.CurrentDomain.BaseDirectory;
    // para las pruebas: otra carpeta "motor", con un constructor.py que finge
    string Motor { get { return Environment.GetEnvironmentVariable("HKWIIU_MOTOR") ?? Path.Combine(dir, "motor"); } }
    Window w;
    readonly Dictionary<string, FrameworkElement> v = new Dictionary<string, FrameworkElement>();
    readonly Dictionary<string, TextBlock[]> filas = new Dictionary<string, TextBlock[]>();       // paso -> marca, nombre, detalle
    readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = 1 << 26 };
    readonly DispatcherTimer reloj = new DispatcherTimer { Interval = TimeSpan.FromSeconds(2) };
    string juego = "", trabajo = "", deDonde = "", unidad = "", listaSd = "", otp = "", pagina = "PagInicio";
    int hacenFalta = 25, hacenWup = 6, aLaVez = 2; bool buscado, idiomaElegido, conSd, parando, cerrar;
    Process proc; string haciendo; IntPtr job; Dictionary<string, object> fallo; Dictionary<string, object> ultimo;
    Action alSi, alNo;

    T1 Q<T1>(string n) where T1 : class { FrameworkElement e; if (!v.TryGetValue(n, out e)) v[n] = e = (FrameworkElement)w.FindName(n); return e as T1; }
    TextBlock Tx(string n) { return Q<TextBlock>(n); }
    Button Bt(string n) { return Q<Button>(n); }
    void Ver(string n, bool si) { Q<FrameworkElement>(n).Visibility = si ? Visibility.Visible : Visibility.Collapsed; }

    [STAThread]
    static int Main() { return new App().Correr(); }

    int Correr()
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("ventana.xaml")) w = (Window)XamlReader.Load(s);
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("icono.ico"))
        {
            var f = new IconBitmapDecoder(s, BitmapCreateOptions.None, BitmapCacheOption.OnLoad).Frames;
            w.Icon = f.OrderBy(x => -x.PixelWidth).First(); Q<Image>("Icono").Source = Q<Image>("IconoIdioma").Source = w.Icon;
        }
        foreach (var p in IdPasos) Fila(p);
        for (int i = 0; i < 4; i++) { int n = i; var b = Bt("Idioma" + n); b.Content = T.Nombres[n]; b.Click += delegate { T.Idioma = n; idiomaElegido = true; Ver("CapaIdioma", false); Ver("Contenido", true); Guardar(); Textos(); if (!buscado) Buscar(); }; }
        Bt("CambiarIdioma").Click += delegate { Ver("Contenido", false); Ver("CapaIdioma", true); Bt("Idioma" + T.Idioma).Focus(); };
        Bt("CambiarJuego").Click += delegate { ElegirJuego(); };
        Bt("CambiarTrabajo").Click += delegate { var c = Carpeta.Elegir(w, Directory.Exists(trabajo) ? trabajo : Raiz(trabajo)); if (c != null) { trabajo = c.Length <= 3 || Directory.Exists(c) && !Path.GetFileName(c).StartsWith("HollowKnightWiiU") && !File.Exists(Path.Combine(c, "registro.txt")) && Directory.EnumerateFileSystemEntries(c).Any() ? Path.Combine(c, "HollowKnightWiiU") : c; Guardar(); Refrescar(); } };
        Bt("Crear").Click += delegate { if (Listo()) Ir("PagListo"); else Crear(); };
        Bt("Actualizar").Click += delegate { Actualizar(); };
        Bt("Detener").Click += delegate { Parar(); };
        Bt("Copiar").Click += delegate { Copiar(); };
        Bt("Abrir").Click += delegate { try { Process.Start("explorer.exe", "\"" + Resultado + "\""); } catch { } };
        Bt("Limpiar").Click += delegate { Preguntar(T.S("limpiar_p"), T.S("limpiar_nota", trabajo), T.S("borrar"), T.S("cancelar"), Limpiar, null); };
        Bt("Volver").Click += delegate { conSd = false; Ir("PagInicio"); };
        Bt("CapaSi").Click += delegate { var a = alSi; Ver("Capa", false); Ver("Contenido", true); if (a != null) a(); };
        Bt("CapaNo").Click += delegate { var a = alNo; Ver("Capa", false); Ver("Contenido", true); if (a != null) a(); };
        w.SourceInitialized += delegate { int on = 1; DwmSetWindowAttribute(new WindowInteropHelper(w).Handle, 20, ref on, 4); };
        w.MaxHeight = SystemParameters.WorkArea.Height;
        w.Closing += (o, e) => { if (proc != null && !cerrar) { e.Cancel = true; Preguntar(T.S("cerrar_p"), T.S("cerrar_nota"), T.S("cerrar_si"), T.S("cerrar_no"), delegate { cerrar = true; if (proc == null) w.Close(); else Parar(); }, null); } };
        w.ContentRendered += delegate { if (!File.Exists(Path.Combine(Motor, "python", "python.exe"))) Preguntar(T.S("sin_motor"), T.S("sin_motor_nota"), T.S("abrir"), null, delegate { Process.Start("explorer.exe", "\"" + dir + "\""); cerrar = true; w.Close(); }, null); else if (idiomaElegido) Buscar(); };
        reloj.Tick += delegate { if (pagina == "PagListo") Tarjetas(false); else if (pagina == "PagInicio" && proc == null) Refrescar(); };
        Cargar(); Textos();
        foreach (var n in new[] { "Wuhb", "Wup" }) Q<RadioButton>(n).Checked += delegate { Guardar(); Refrescar(); };
        Bt("ElegirLlave").Click += delegate { ElegirLlave(); };
        if (!idiomaElegido) { Ver("Contenido", false); Ver("CapaIdioma", true); }
        reloj.Start();
        return new Application().Run(w);
    }

    // ---------------------------------------------------------------- ajustes
    string Ini { get { return Path.Combine(Environment.GetEnvironmentVariable("HKWIIU_AJUSTES") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "HollowKnightWiiU"), "ajustes.ini"); } }
    void Cargar()
    {
        try
        {
            foreach (var l in File.ReadAllLines(Ini))
            {
                int i = l.IndexOf('='); if (i < 0) continue; string k = l.Substring(0, i), x = l.Substring(i + 1);
                if (k == "idioma" && Array.IndexOf(T.Codigos, x) >= 0) { T.Idioma = Array.IndexOf(T.Codigos, x); idiomaElegido = true; }
                else if (k == "juego") juego = x; else if (k == "trabajo") trabajo = x; else if (k == "otp") otp = x; else if (k == "formato") Q<RadioButton>(x == "wup" ? "Wup" : "Wuhb").IsChecked = true; else if (k == "ritmo") Q<RadioButton>(x == "tranquila" ? "Tranquila" : "Normal").IsChecked = true;
            }
        }
        catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
    void Guardar()
    {
        try { Directory.CreateDirectory(Path.GetDirectoryName(Ini)); File.WriteAllLines(Ini, new[] { "idioma=" + T.Codigos[T.Idioma], "juego=" + juego, "trabajo=" + trabajo, "formato=" + (EsWup ? "wup" : "wuhb"), "otp=" + otp, "ritmo=" + (Q<RadioButton>("Tranquila").IsChecked == true ? "tranquila" : "normal") }); }
        catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    // ---------------------------------------------------------------- textos y paginas
    void Textos()
    {
        foreach (var k in T.Todos.Keys) w.Resources["t_" + k] = T.S(k);
        Tx("IdiomaActual").Text = T.Nombres[T.Idioma];
        foreach (var p in IdPasos) { filas[p][1].Text = T.S("p_" + p); Detalle(p); }
        Refrescar(); if (ultimo != null) Total(ultimo); Tarjetas(true); TextoListo();
    }
    void Ir(string p)
    {
        pagina = p; foreach (var x in new[] { "PagInicio", "PagMarcha", "PagListo" }) Ver(x, x == p);
        Ver("CambiarIdioma", true); if (p == "PagListo") { TextoListo(); Tarjetas(true); } if (p == "PagInicio") Refrescar();
    }

    void Preguntar(string titulo, string texto, string si, string no, Action a, Action b)
    {
        Tx("CapaTitulo").Text = titulo; Tx("CapaTexto").Text = texto; Bt("CapaSi").Content = si; Bt("CapaNo").Content = no; Ver("CapaNo", no != null); alSi = a; alNo = b;
        Ver("Contenido", false); Ver("CapaIdioma", false); Ver("Capa", true); Bt(no != null ? "CapaNo" : "CapaSi").Focus();
    }

    // ---------------------------------------------------------------- inicio
    static string Raiz(string p) { try { return Path.GetPathRoot(p); } catch (ArgumentException) { return "C:\\"; } }
    static bool EsJuego(string p) { try { return p != "" && File.Exists(Path.Combine(p, "hollow_knight.exe")) && File.Exists(Path.Combine(p, "hollow_knight_Data", "globalgamemanagers")); } catch (ArgumentException) { return false; } }
    bool Terminado() { return trabajo != "" && File.Exists(Path.Combine(trabajo, "terminado.json")) && File.Exists(Path.Combine(EnPc, "datos", "datos.idx")); }
    string EnPc { get { return Path.Combine(trabajo, "Hollow Knight Wii U", "wiiu", "apps", "HollowKnight"); } }

    // ---- el formato: la app de la SD (.wuhb) o el instalable (WUP), que se arma con el juego ya hecho y la llave de la consola
    bool EsWup { get { return Q<RadioButton>("Wup").IsChecked == true; } }
    string Resultado { get { return Path.Combine(trabajo, EsWup ? "Hollow Knight Wii U (WUP)" : "Hollow Knight Wii U"); } }
    bool HayWup() { return trabajo != "" && File.Exists(Path.Combine(trabajo, "Hollow Knight Wii U (WUP)", "install", "HollowKnightWiiU", "title.tmd")); }
    string sumaRpx;
    bool Listo()
    {
        if (!EsWup) return Terminado(); if (!Terminado() || !HayWup()) return false;
        try
        {
            if (sumaRpx == null) using (var h = System.Security.Cryptography.SHA1.Create()) sumaRpx = BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(Path.Combine(Motor, "consola", "hollowknight.rpx")))).Replace("-", "").ToLowerInvariant();
            return St(json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(trabajo, "instalable.json"))), "rpx") == sumaRpx;
        }
        catch (IOException) { return false; } catch (UnauthorizedAccessException) { return false; } catch (ArgumentException) { return false; } catch (InvalidOperationException) { return false; }
    }
    readonly Dictionary<string, bool> llaves = new Dictionary<string, bool>();
    bool LlaveBien(string p)
    {
        // la misma comprobacion que herramientas/wup.py: el comienzo del sha256 de la clave comun
        try
        {
            if (p == "") return false; var f = new FileInfo(p); if (!f.Exists || f.Length != 1024) return false; string k = p + "|" + f.LastWriteTimeUtc.Ticks; bool x; if (llaves.TryGetValue(k, out x)) return x;
            byte[] b = File.ReadAllBytes(p); using (var h = System.Security.Cryptography.SHA256.Create()) x = b.Length == 1024 && BitConverter.ToString(h.ComputeHash(b, 0xE0, 16), 0, 8).Replace("-", "") == "3B4011E584AE694F"; Array.Clear(b, 0, b.Length);
            return llaves[k] = x;
        }
        catch (IOException) { return false; } catch (UnauthorizedAccessException) { return false; } catch (ArgumentException) { return false; } catch (NotSupportedException) { return false; }
    }
    void BuscarLlave()
    {
        // donde lo dejan OTP2SD y Dumpling
        foreach (var d in Tarjetas()) foreach (var r in new[] { "otp.bin", "dumpling\\Online Files\\otp.bin", "dumpling\\otp.bin" }) if (LlaveBien(Path.Combine(d.Name, r))) { otp = Path.Combine(d.Name, r); Guardar(); return; }
    }
    void ElegirLlave()
    {
        var d = new Microsoft.Win32.OpenFileDialog { Filter = "otp.bin|*.bin", Title = T.S("llave"), CheckFileExists = true };
        if (d.ShowDialog(w) != true) return; if (LlaveBien(d.FileName)) { otp = d.FileName; llaveMal = DateTime.MinValue; Guardar(); } else llaveMal = DateTime.Now; Refrescar();
    }
    DateTime llaveMal;

    // ---- un juego ya hecho (en el PC o en la SD) con el programa de la consola de otra version: se cambia solo eso
    static readonly string Version = Assembly.GetExecutingAssembly().GetName().Version.ToString(2);
    readonly Dictionary<string, bool> vistos = new Dictionary<string, bool>(); bool pcViejo; string sdVieja = "";
    bool Viejo(string c)
    {
        string wu = Path.Combine(c, "hollowknight.wuhb"), r = Path.Combine(Motor, "consola", "hollowknight.rpx");
        try
        {
            var f = new FileInfo(wu); if (!f.Exists || !File.Exists(Path.Combine(c, "datos", "datos.idx")) || !File.Exists(r)) return false;
            string k = wu + "|" + f.Length + "|" + f.LastWriteTimeUtc.Ticks; bool x; if (vistos.TryGetValue(k, out x)) return x;
            // el programa es lo primero de los datos de un .wuhb; donde empiezan lo dice su cabecera (constructor.py, dentro_wuhb)
            byte[] a = File.ReadAllBytes(r), b = new byte[a.Length], h = new byte[80]; x = true;
            using (var s = f.OpenRead())
                if (s.Read(h, 0, 80) == 80 && h[0] == 'W' && h[1] == 'U' && h[2] == 'H' && h[3] == 'B')
                {
                    long o = 0; for (int i = 72; i < 80; i++) o = o << 8 | h[i]; int n = 0, q;
                    if (o >= 80 && o < f.Length) { s.Position = o; while (n < b.Length && (q = s.Read(b, n, b.Length - n)) > 0) n += q; x = n < b.Length || !a.SequenceEqual(b); }
                }
            return vistos[k] = x;
        }
        catch (IOException) { return false; } catch (UnauthorizedAccessException) { return false; } catch (ArgumentException) { return false; }
    }
    void Nuevo()
    {
        if (haciendo == "actualizar") return;
        pcViejo = !EsWup && Terminado() && Viejo(EnPc); sdVieja = "";
        foreach (var d in Tarjetas()) if (Viejo(Path.Combine(d.Name, "wiiu", "apps", "HollowKnight"))) { sdVieja = d.Name; break; }
        Ver("PanelNuevo", pcViejo || sdVieja != ""); if (!pcViejo && sdVieja == "") return;
        Tx("NuevoTitulo").Text = sdVieja != "" ? T.S("nuevo_sd", sdVieja.TrimEnd('\\'), Version) : T.S("nuevo_pc", Version);
        Tx("NuevoTexto").Text = T.S("nuevo_nota"); Bt("Actualizar").Content = T.S("actualizar"); Bt("Actualizar").IsEnabled = buscado && proc == null;
    }
    void Actualizar()
    {
        if (proc != null || !pcViejo && sdVieja == "") return;
        string a = "actualizar"; if (pcViejo) a += " --trabajo " + Entre(trabajo); if (sdVieja != "") a += " --unidad " + Entre(sdVieja); if (EsJuego(juego)) a += " --juego " + Entre(juego);
        Lanzar("actualizar", a); if (proc == null) return; Tx("NuevoTexto").Text = T.S("actualizando"); Bt("Actualizar").IsEnabled = Bt("Crear").IsEnabled = false;
    }
    bool Empezado() { return trabajo != "" && Directory.Exists(Path.Combine(trabajo, "work", "done")); }

    void Buscar()
    {
        Lanzar("buscar", "buscar");
    }

    void ElegirJuego()
    {
        var c = Carpeta.Elegir(w, juego != "" ? juego : null); if (c == null) return;
        if (Path.GetFileName(c).Equals("hollow_knight_Data", StringComparison.OrdinalIgnoreCase)) c = Path.GetDirectoryName(c);
        if (EsJuego(c)) { juego = c; deDonde = ""; Guardar(); Refrescar(); } else { Refrescar(); Tx("JuegoTexto").Text = T.S("juego_mal"); Tx("JuegoTexto").Foreground = (Brush)w.Resources["Aviso"]; malElegido = DateTime.Now; }
    }
    DateTime malElegido;

    void Refrescar()
    {
        Brush suave = (Brush)w.Resources["Suave"], aviso = (Brush)w.Resources["Aviso"]; bool hay = EsJuego(juego);
        if ((DateTime.Now - malElegido).TotalSeconds > 8)
        {
            Tx("JuegoTexto").Text = hay ? juego + (deDonde != "" ? "  (" + deDonde + ")" : "") : T.S(buscado ? "juego_no" : "juego_buscando"); Tx("JuegoTexto").Foreground = hay || !buscado ? suave : aviso;
        }
        Bt("CambiarJuego").Content = T.S(hay ? "cambiar" : "elegir"); AutomationProperties.SetName(Bt("CambiarJuego"), Bt("CambiarJuego").Content + ": " + T.S("juego")); AutomationProperties.SetName(Bt("CambiarTrabajo"), T.S("cambiar") + ": " + T.S("trabajo"));
        if (hay && iconoDe != juego) { iconoDe = juego; Icono(); }
        bool wup = EsWup, hecho = Terminado(), listo = Listo(), empezado = Empezado(), bien = trabajo != "", llave = true; Tx("TrabajoTexto").Text = trabajo; string nota = ""; bool mal = false;
        if (wup)
        {
            llave = LlaveBien(otp); if (!llave) { BuscarLlave(); llave = LlaveBien(otp); } bool mala = (DateTime.Now - llaveMal).TotalSeconds < 8;
            Tx("LlaveTexto").Text = mala ? T.S("llave_mal") : llave ? T.S("llave_si", otp) : T.S("llave_no"); Tx("LlaveTexto").Foreground = mala ? aviso : suave; Bt("ElegirLlave").Content = T.S(llave ? "cambiar" : "elegir"); AutomationProperties.SetName(Bt("ElegirLlave"), Bt("ElegirLlave").Content + ": " + T.S("llave"));
        }
        Ver("PanelLlave", wup && !listo); Ver("WupViejo", wup && hecho && !listo && HayWup()); int falta = hecho ? hacenWup : hacenFalta + (wup ? hacenWup : 0);
        if (hecho && !hay) hay = File.Exists(Path.Combine(trabajo, "portada", "bootMovie.h264"));          // para el instalable ya no hace falta el juego
        if (bien && !listo)
        {
            double libre = -1; try { libre = new DriveInfo(Raiz(trabajo)).AvailableFreeSpace / 1e9; } catch (IOException) { } catch (UnauthorizedAccessException) { } catch (ArgumentException) { }
            if (!hecho && trabajo.Length > LargoMaximo) { nota = T.S("ruta_larga", Path.Combine(Raiz(trabajo), "HollowKnightWiiU")); mal = true; bien = false; }
            else if (libre < 0) { nota = T.S("e_carpeta"); mal = true; bien = false; }
            else if ((hecho || !empezado) && libre < falta) { nota = T.S("espacio_mal", libre, falta); mal = true; bien = false; }
            else if (hecho || !empezado) nota = T.S("espacio", libre, falta);
        }
        Tx("EspacioTexto").Text = nota; Tx("EspacioTexto").Foreground = mal ? aviso : suave; Ver("EspacioTexto", nota != ""); Ver("PanelRitmo", !hecho);
        Bt("Crear").Content = T.S(listo ? "ver_listo" : hecho ? "crear_wup" : empezado ? "continuar" : "crear"); Bt("Crear").IsEnabled = haciendo != "actualizar" && (listo || (buscado && hay && bien && llave && proc == null)); Nuevo();
    }
    string iconoDe;
    void Icono()
    {
        // la mascara, del propio juego de quien lo usa
        var h = new IntPtr[1]; var id = new uint[1];
        try
        {
            if (PrivateExtractIcons(Path.Combine(juego, "hollow_knight.exe"), 0, 256, 256, h, id, 1, 0) != 1 || h[0] == IntPtr.Zero) return;
            var s = Imaging.CreateBitmapSourceFromHIcon(h[0], Int32Rect.Empty, BitmapSizeOptions.FromEmptyOptions()); s.Freeze(); Q<Image>("Icono").Source = s; DestroyIcon(h[0]);
        }
        catch (Exception e) { if (e is OutOfMemoryException) throw; }
    }

    // ---------------------------------------------------------------- el motor
    static string Entre(string s) { return "\"" + (s.EndsWith("\\") ? s + "\\" : s) + "\""; }
    void Lanzar(string que, string args)
    {
        if (proc != null) return;
        var i = new ProcessStartInfo(Path.Combine(Motor, "python", "python.exe"), "-s " + Entre(Path.Combine(Motor, "constructor.py")) + " " + args) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true, StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8, WorkingDirectory = Motor };
        foreach (var k in new[] { "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP" }) i.EnvironmentVariables.Remove(k);
        i.EnvironmentVariables["PYTHONUTF8"] = "1"; i.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        fallo = null; parando = false; haciendo = que; var err = new StringBuilder(); var p = new Process { StartInfo = i, EnableRaisingEvents = true };
        try { p.Start(); } catch (System.ComponentModel.Win32Exception e) { Fallo(new Dictionary<string, object> { { "codigo", "interno" }, { "detalle", e.Message } }); return; }
        proc = p; if (job == IntPtr.Zero) job = Trabajo.Crear(); Trabajo.Meter(job, p.Handle); p.StandardInput.Close();
        p.ErrorDataReceived += (o, e) => { if (e.Data != null) lock (err) if (err.Length < 4000) err.AppendLine(e.Data); };
        p.BeginErrorReadLine();
        new Thread(() =>
        {
            string l; while ((l = p.StandardOutput.ReadLine()) != null)
            {
                Dictionary<string, object> d; try { d = json.Deserialize<Dictionary<string, object>>(l); } catch (ArgumentException) { continue; } catch (InvalidOperationException) { continue; }
                w.Dispatcher.BeginInvoke(new Action(() => { if (proc == p) Aviso(d); }));
            }
            p.WaitForExit(); int c = p.ExitCode; string e2; lock (err) e2 = err.ToString();
            w.Dispatcher.BeginInvoke(new Action(() => { if (proc == p) Acabo(c, e2); }));
        }) { IsBackground = true }.Start();
        Refrescar();
    }

    static string St(Dictionary<string, object> d, string k) { object o; return d.TryGetValue(k, out o) && o != null ? Convert.ToString(o, System.Globalization.CultureInfo.InvariantCulture) : ""; }
    static double Nu(Dictionary<string, object> d, string k) { object o; return d.TryGetValue(k, out o) && o != null ? Convert.ToDouble(o, System.Globalization.CultureInfo.InvariantCulture) : -1; }

    void Aviso(Dictionary<string, object> d)
    {
        string ev = St(d, "ev"), p = St(d, "paso");
        if (ev == "buscar")
        {
            hacenFalta = (int)Nu(d, "hacen"); aLaVez = Math.Max(1, (int)Nu(d, "a_la_vez")); if (Nu(d, "instalable") > 0) hacenWup = (int)Nu(d, "instalable"); buscado = true;
            foreach (Dictionary<string, object> j in (System.Collections.IEnumerable)d["juegos"]) if (!EsJuego(juego) || St(j, "ruta").Equals(juego, StringComparison.OrdinalIgnoreCase)) { juego = St(j, "ruta"); deDonde = St(j, "de"); }
            if (trabajo == "") trabajo = St(d, "trabajo");
        }
        else if (ev == "pasos") VerPasos(((System.Collections.IEnumerable)d["pasos"]).Cast<object>().Select(Convert.ToString));
        else if (ev == "paso" && filas.ContainsKey(p)) Marca(p, St(d, "estado"));
        else if (ev == "avance" && filas.ContainsKey(p)) { avances[p] = d; Detalle(p); }
        else if (ev == "total") Total(d);
        else if (ev == "copia")
        {
            Tx("CopiaTexto").Text = T.S(St(d, "que") == "comparar" ? "comparando" : "copiando"); Q<ProgressBar>("Copia").Value = Nu(d, "p"); BarraTareas(Nu(d, "p")); Tx("CopiaMb").Text = Math.Floor(Nu(d, "p") * 100) + " %   " + Tiempo(Nu(d, "falta"));
        }
        else if (ev == "copiado") conSd = true;
        else if (ev == "limpio") limpio = Nu(d, "gb");
        else if (ev == "actualizado") actualizado = ((System.Collections.IEnumerable)d["cambio"]).Cast<object>().Select(Convert.ToString).ToArray();
        else if (ev == "error") fallo = d;
    }
    double limpio = -1; string[] actualizado = new string[0];
    readonly Dictionary<string, Dictionary<string, object>> avances = new Dictionary<string, Dictionary<string, object>>();
    void Detalle(string p)
    {
        Dictionary<string, object> d; if (!avances.TryGetValue(p, out d)) return; string que = St(d, "que"); double n = Nu(d, "n"), de = Nu(d, "de"), f = Nu(d, "p");
        filas[p][2].Text = que != "" && Nu(d, "mb") >= 0 ? T.S("mb_de", que, Nu(d, "mb"), de) : n >= 0 && de > 0 ? T.S("n_de", n, de) : f > 0 ? Math.Floor(f * 100) + " %" : "";
    }

    string Tiempo(double s) { return s < 0 ? "" : s < 60 ? T.S("falta_poco") : s < 3600 ? T.S("falta_m", Math.Ceiling(s / 60)) : T.S("falta_h", Math.Floor(s / 3600), Math.Floor(s % 3600 / 60)); }
    void Total(Dictionary<string, object> d)
    {
        ultimo = d; double p = Math.Max(0, Nu(d, "p")), f = Nu(d, "falta"); Q<ProgressBar>("Total").Value = p; Tx("Porciento").Text = Math.Floor(p * 100) + " %"; Tx("Falta").Text = f < 0 ? T.S("calculando") : Tiempo(f); if (pagina == "PagMarcha") BarraTareas(p);
    }
    void BarraTareas(double p) { var b = w.TaskbarItemInfo; if (p < 0) b.ProgressState = TaskbarItemProgressState.None; else { b.ProgressState = TaskbarItemProgressState.Normal; b.ProgressValue = p; } }

    void Fila(string p)
    {
        var g = new DockPanel { Margin = new Thickness(0, 5, 0, 5) };
        var m = new TextBlock { FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 14, Width = 20, TextAlignment = TextAlignment.Center, VerticalAlignment = VerticalAlignment.Center, RenderTransformOrigin = new Point(.5, .5) };
        var n = new TextBlock { Margin = new Thickness(12, 0, 0, 0), VerticalAlignment = VerticalAlignment.Center }; var d = new TextBlock { FontSize = 13, Foreground = (Brush)w.Resources["Suave"], VerticalAlignment = VerticalAlignment.Center };
        DockPanel.SetDock(d, Dock.Right); g.Children.Add(m); g.Children.Add(d); g.Children.Add(n); Q<StackPanel>("Pasos").Children.Add(g); filas[p] = new[] { m, n, d }; Marca(p, "");
    }
    void Marca(string p, string estado)
    {
        var f = filas[p]; bool va = estado == "empieza", ya = estado == "listo"; f[0].Text = ya ? "\uE73E" : va ? "\uE895" : "\uEA3A"; f[0].Foreground = (Brush)w.Resources[ya || va ? "Acento" : "Borde"];
        f[1].Foreground = va || ya ? w.Foreground : (Brush)w.Resources["Suave"]; f[1].FontWeight = va ? FontWeights.SemiBold : FontWeights.Normal; if (!va) { f[2].Text = ""; avances.Remove(p); }
        if (va && SystemParameters.ClientAreaAnimation) { var r = new RotateTransform(); f[0].RenderTransform = r; r.BeginAnimation(RotateTransform.AngleProperty, new DoubleAnimation(0, 360, TimeSpan.FromSeconds(2.4)) { RepeatBehavior = RepeatBehavior.Forever }); } else f[0].RenderTransform = Transform.Identity;
    }

    void VerPasos(IEnumerable<string> L) { foreach (var p in IdPasos) ((FrameworkElement)filas[p][1].Parent).Visibility = L.Contains(p) ? Visibility.Visible : Visibility.Collapsed; }

    void Crear()
    {
        bool wup = EsWup, hecho = Terminado(); if (!EsJuego(juego) && !hecho || wup && !LlaveBien(otp)) { Refrescar(); return; }
        try { Directory.CreateDirectory(trabajo); string t = Path.Combine(trabajo, "prueba.tmp"); File.WriteAllText(t, "x"); File.Delete(t); }
        catch (Exception e) { if (!(e is IOException || e is UnauthorizedAccessException || e is ArgumentException || e is NotSupportedException)) throw; Tx("EspacioTexto").Text = T.S("sin_permiso"); Tx("EspacioTexto").Foreground = (Brush)w.Resources["Aviso"]; Ver("EspacioTexto", true); return; }
        Guardar(); foreach (var p in IdPasos) Marca(p, ""); VerPasos(IdPasos.Where(p => p == "instalable" ? wup : !hecho).ToArray()); ultimo = null; Q<ProgressBar>("Total").Value = 0; Tx("Porciento").Text = "0 %"; Tx("Falta").Text = T.S("calculando"); conSd = false; Ir("PagMarcha");
        int n = Q<RadioButton>("Tranquila").IsChecked == true ? Math.Max(1, aLaVez / 2) : aLaVez;
        Lanzar("crear", "crear --juego " + Entre(juego) + " --trabajo " + Entre(trabajo) + " --a-la-vez " + n + (wup ? " --formato wup --otp " + Entre(otp) : ""));
    }

    void Parar() { if (proc == null) return; parando = true; Trabajo.Matar(job); job = IntPtr.Zero; }       // con todo lo que haya arrancado

    void Acabo(int codigo, string err)
    {
        string que = haciendo; proc.Dispose(); proc = null; haciendo = null; BarraTareas(-1);
        if (cerrar) { w.Close(); return; }
        if (que == "buscar") { buscado = true; if (codigo != 0) Fallo(fallo ?? new Dictionary<string, object> { { "codigo", "interno" }, { "detalle", err } }); Refrescar(); TextoListo(); return; }
        if (que == "sd" || que == "limpiar") { Copiando(false); TextoListo(); }
        if (que == "actualizar") Refrescar();
        if (parando) { Ir("PagInicio"); return; }
        if (codigo != 0) { Atencion(false); Fallo(fallo ?? new Dictionary<string, object> { { "codigo", "interno" }, { "detalle", err } }); return; }
        if (que == "actualizar") { bool enSd = actualizado.Contains("sd"); Atencion(true); Preguntar(T.S("actualizado", Version), T.S(enSd ? "actualizado_sd" : "actualizado_pc"), T.S(enSd ? "volver" : "seguir"), null, delegate { if (!enSd && Listo()) Ir("PagListo"); }, null); }
        else if (que == "crear") { Atencion(true); Ir("PagListo"); } else if (que == "sd") { Atencion(true); TextoListo(); }
        else if (que == "limpiar") { Tx("CopiaTexto").Text = T.S("limpio", limpio); Ver("PanelCopia", true); Ver("Copia", false); Tx("CopiaMb").Text = ""; Ver("Limpiar", false); }
    }
    void Atencion(bool bien) { (bien ? SystemSounds.Asterisk : SystemSounds.Exclamation).Play(); if (!w.IsActive) FlashWindow(new WindowInteropHelper(w).Handle, true); }

    void Fallo(Dictionary<string, object> d)
    {
        string c = St(d, "codigo"), paso = St(d, "paso"), det = St(d, "detalle"), t;
        if (!c.StartsWith("sd_") && (det.Contains("No space left") || det.Contains("Errno 28") || det.Contains("WinError 112"))) c = "disco";
        if (c == "final") { c = "paso"; paso = "final"; }
        t = c == "descarga" ? T.S("e_descarga", St(d, "que")) : c == "paso" ? T.S("e_paso", paso != "" && T.Hay("p_" + paso) ? T.S("p_" + paso) : "?") : c == "sd_llena" ? T.S("e_sd_llena", Nu(d, "hacen"), Nu(d, "hay")) : T.S(T.Hay("e_" + c) ? "e_" + c : "e_interno");
        bool enListo = pagina == "PagListo"; string reg = Path.Combine(trabajo == "" ? dir : trabajo, "registro.txt");
        // lo que se va a leer si alguien pide ayuda: el registro; si el motor ni arranco, el error en la misma ventana
        if (c == "interno" && !File.Exists(reg) && det != "") t += "\n\n" + (det.Length > 600 ? det.Substring(det.Length - 600) : det);
        Action volver = delegate { if (!enListo) Ir("PagInicio"); };
        Preguntar(T.S("e_titulo"), t, File.Exists(reg) ? T.S("ver_registro") : T.S("volver"), File.Exists(reg) ? T.S("volver") : null, delegate { if (File.Exists(reg)) try { Process.Start("notepad.exe", "\"" + reg + "\""); } catch (System.ComponentModel.Win32Exception) { } volver(); }, volver);
    }

    // ---------------------------------------------------------------- terminado y la SD
    double Pesa() { try { return new DirectoryInfo(Resultado).EnumerateFiles("*", SearchOption.AllDirectories).Sum(f => (double)f.Length) / 1e9; } catch (IOException) { return 0; } catch (UnauthorizedAccessException) { return 0; } }
    void TextoListo()
    {
        Tx("ListoTitulo").Text = T.S(conSd ? "copiado" : "listo"); Tx("ListoNota").Text = EsWup ? T.S(conSd ? "copiado_wup" : "listo_wup", Pesa()) : T.S(conSd ? "copiado_nota" : "listo_nota"); if (pagina == "PagListo") Bt("Copiar").Content = T.S("copiar", Pesa());
        Bt("Copiar").IsEnabled = unidad != "" && proc == null; if (proc == null) Ver("Limpiar", Directory.Exists(Path.Combine(trabajo == "" ? dir : trabajo, "hkdata")));
        if (haciendo == "sd") Tx("CopiaTexto").Text = T.S("copiando");
    }

    static List<DriveInfo> Tarjetas()
    {
        var L = new List<DriveInfo>(); string sis = Raiz(Environment.SystemDirectory), solo = Environment.GetEnvironmentVariable("HKWIIU_TARJETA");          // solo: para las pruebas, que no toquen otras ("W:,I:")
        foreach (var d in DriveInfo.GetDrives())
        {
            try { if (solo != null && !solo.Split(',').Contains(d.Name.TrimEnd('\\'))) continue; if (d.IsReady && !d.Name.Equals(sis, StringComparison.OrdinalIgnoreCase) && (d.DriveType == DriveType.Removable || d.DriveType == DriveType.Fixed && Directory.Exists(Path.Combine(d.Name, "wiiu")))) L.Add(d); }
            catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
        return L;
    }

    void Tarjetas(bool siempre)
    {
        if (pagina != "PagListo" || (proc != null && !siempre)) return;
        var L = new List<string[]>();
        foreach (var d in Tarjetas())
        {
            try { L.Add(new[] { d.Name, d.VolumeLabel, Directory.Exists(Path.Combine(d.Name, "wiiu")) ? "1" : "", T.S("sd_libre", d.AvailableFreeSpace / 1e9) }); }
            catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
        L = L.OrderBy(x => x[2] == "").ThenBy(x => x[0]).ToList(); string s = string.Join("|", L.Select(x => string.Join(";", x))) + T.Idioma; if (s == listaSd && !siempre) return;
        listaSd = s; var q = Q<StackPanel>("Tarjetas"); q.Children.Clear(); Ver("SdNo", L.Count == 0); if (!L.Any(x => x[0] == unidad)) unidad = L.Where(x => x[2] != "").Select(x => x[0]).FirstOrDefault() ?? "";
        foreach (var x in L)
        {
            string u = x[0]; var g = new DockPanel(); var i = new TextBlock { Text = "\uE7F1", FontFamily = new FontFamily("Segoe MDL2 Assets"), FontSize = 22, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 14, 0) };
            var t = new StackPanel(); t.Children.Add(new TextBlock { Text = (x[1] != "" ? x[1] + "  " : "") + "(" + u.TrimEnd('\\') + ")", Style = (Style)w.Resources["Titulo"] }); t.Children.Add(new TextBlock { Text = x[3] + "  ·  " + T.S(x[2] != "" ? "sd_wiiu" : "sd_otra"), Style = (Style)w.Resources["Nota"] }); g.Children.Add(i); g.Children.Add(t);
            var r = new RadioButton { Content = g, Style = (Style)w.Resources["Tarjeta"], GroupName = "sd", IsChecked = u == unidad, Margin = new Thickness(0, 0, 0, 8) }; AutomationProperties.SetName(r, x[1] + " " + u);
            r.Checked += delegate { unidad = u; conSd = false; TextoListo(); }; q.Children.Add(r);
        }
        TextoListo();
    }

    void Copiando(bool si)
    {
        Ver("PanelCopia", si); Ver("Copia", true); Ver("Copiar", !si); Ver("Otros", !si); Ver("PanelSd", !si); Q<ProgressBar>("Copia").Value = 0; Tx("CopiaMb").Text = "";
    }
    void Copiar() { if (unidad == "") return; conSd = false; Copiando(true); Tx("CopiaTexto").Text = T.S("copiando"); Lanzar("sd", "sd --trabajo " + Entre(trabajo) + " --unidad " + Entre(unidad) + (EsWup ? " --formato wup" : "")); TextoListo(); }
    void Limpiar() { Copiando(true); Ver("Copia", false); Tx("CopiaTexto").Text = T.S("limpiando"); Lanzar("limpiar", "limpiar --trabajo " + Entre(trabajo)); }
}

// un "job": Windows cierra todo lo que hay dentro cuando se cierra
static class Trabajo
{
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr a, string n);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr h, int c, IntPtr p, uint n);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr h, IntPtr p);
    [DllImport("kernel32.dll")] static extern bool TerminateJobObject(IntPtr h, uint c);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    public static IntPtr Crear()
    {
        IntPtr h = CreateJobObject(IntPtr.Zero, null); int n = IntPtr.Size == 8 ? 144 : 112; IntPtr m = Marshal.AllocHGlobal(n); for (int i = 0; i < n; i++) Marshal.WriteByte(m, i, 0);
        Marshal.WriteInt32(m, 16, 0x2000); SetInformationJobObject(h, 9, m, (uint)n); Marshal.FreeHGlobal(m); return h;         // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    }
    public static void Meter(IntPtr h, IntPtr p) { AssignProcessToJobObject(h, p); }
    public static void Matar(IntPtr h) { if (h != IntPtr.Zero) { TerminateJobObject(h, 1); CloseHandle(h); } }
}

// el dialogo de Windows para elegir una carpeta
static class Carpeta
{
    [ComImport, Guid("DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7")] class Dialogo { }
    [ComImport, Guid("42f85136-db7e-439c-85f1-e4075d135fc8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IFileDialog
    {
        [PreserveSig] int Show(IntPtr h); void SetFileTypes(uint n, IntPtr t); void SetFileTypeIndex(uint i); void GetFileTypeIndex(out uint i); void Advise(IntPtr e, out uint c); void Unadvise(uint c);
        void SetOptions(uint o); void GetOptions(out uint o); void SetDefaultFolder(IShellItem i); void SetFolder(IShellItem i); void GetFolder(out IShellItem i); void GetCurrentSelection(out IShellItem i);
        void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string n); void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string n); void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string t);
        void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string t); void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string t); void GetResult(out IShellItem i);
    }
    [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IShellItem { void BindToHandler(IntPtr p, ref Guid b, ref Guid r, out IntPtr v); void GetParent(out IShellItem i); void GetDisplayName(uint s, [MarshalAs(UnmanagedType.LPWStr)] out string n); }
    [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)] static extern void SHCreateItemFromParsingName(string p, IntPtr b, ref Guid r, out IShellItem i);
    public static string Elegir(Window w, string desde)
    {
        var d = (IFileDialog)new Dialogo(); uint o; d.GetOptions(out o); d.SetOptions(o | 0x20 | 0x40);         // carpetas, y solo del disco
        if (desde != null && Directory.Exists(desde)) { IShellItem i; var g = typeof(IShellItem).GUID; SHCreateItemFromParsingName(desde, IntPtr.Zero, ref g, out i); d.SetFolder(i); }
        if (d.Show(new WindowInteropHelper(w).Handle) != 0) return null;
        IShellItem r; d.GetResult(out r); string n; r.GetDisplayName(0x80058000, out n); return n;
    }
}
