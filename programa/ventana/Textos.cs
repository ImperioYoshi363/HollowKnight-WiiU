// Textos.cs: todo lo que dice la ventana, en los cuatro idiomas de GreenU, UForce, WiiForce y WUP Stream PC.
using System;
using System.Collections.Generic;
using System.Globalization;

static class T
{
    public static readonly string[] Codigos = { "es", "en", "pt", "fr" }, Nombres = { "Español", "English", "Português", "Français" };
    public static int Idioma = DeWindows();
    static int DeWindows() { int i = Array.IndexOf(Codigos, CultureInfo.InstalledUICulture.TwoLetterISOLanguageName); return i >= 0 ? i : 1; }
    public static CultureInfo Numeros { get { return CultureInfo.GetCultureInfo(new[] { "es-MX", "en-US", "pt-BR", "fr-FR" }[Idioma]); } }
    public static bool Hay(string k) { return Todos.ContainsKey(k); }
    public static string S(string k, params object[] con) { string s = Todos[k][Idioma]; return con.Length == 0 ? s : string.Format(Numeros, s, con); }

    public static readonly Dictionary<string, string[]> Todos = new Dictionary<string, string[]>
    {
        { "titulo", new[] { "Hollow Knight para Wii U", "Hollow Knight for Wii U", "Hollow Knight para Wii U", "Hollow Knight pour Wii U" } },
        { "lema", new[] { "Convierte tu copia de PC en un juego para tu Wii U", "Turns your PC copy into a game for your Wii U", "Converte sua cópia de PC em um jogo para o seu Wii U", "Convertit votre copie PC en un jeu pour votre Wii U" } },
        { "cambiar_idioma", new[] { "Cambiar idioma", "Change language", "Mudar idioma", "Changer de langue" } },
        { "cambiar", new[] { "Cambiar", "Change", "Alterar", "Changer" } },
        { "elegir", new[] { "Elegir", "Choose", "Escolher", "Choisir" } },
        // inicio
        { "juego", new[] { "Tu juego", "Your game", "Seu jogo", "Votre jeu" } },
        { "juego_buscando", new[] { "Buscando Hollow Knight en este PC…", "Looking for Hollow Knight on this PC…", "Procurando Hollow Knight neste PC…", "Recherche de Hollow Knight sur ce PC…" } },
        { "juego_no", new[] { "No encontré Hollow Knight. Instálalo desde Steam o GOG, o elige su carpeta.", "Hollow Knight was not found. Install it from Steam or GOG, or choose its folder.", "Hollow Knight não foi encontrado. Instale pela Steam ou GOG, ou escolha a pasta.", "Hollow Knight est introuvable. Installez-le depuis Steam ou GOG, ou choisissez son dossier." } },
        { "juego_mal", new[] { "En esa carpeta no está Hollow Knight. Elige la que tiene hollow_knight.exe.", "Hollow Knight is not in that folder. Choose the one with hollow_knight.exe.", "Hollow Knight não está nessa pasta. Escolha a que tem hollow_knight.exe.", "Hollow Knight n'est pas dans ce dossier. Choisissez celui qui contient hollow_knight.exe." } },
        { "trabajo", new[] { "Carpeta de trabajo", "Work folder", "Pasta de trabalho", "Dossier de travail" } },
        { "espacio", new[] { "{0:N0} GB libres. Hacen falta unos {1} GB mientras se crea.", "{0:N0} GB free. About {1} GB are needed while it is created.", "{0:N0} GB livres. São necessários cerca de {1} GB durante a criação.", "{0:N0} Go libres. Il faut environ {1} Go pendant la création." } },
        { "espacio_mal", new[] { "Solo quedan {0:N0} GB libres y hacen falta unos {1}. Elige otra unidad o libera espacio.", "Only {0:N0} GB are free and about {1} are needed. Choose another drive or free up space.", "Só há {0:N0} GB livres e são necessários cerca de {1}. Escolha outra unidade ou libere espaço.", "Il ne reste que {0:N0} Go et il en faut environ {1}. Choisissez un autre disque ou libérez de l'espace." } },
        { "ruta_larga", new[] { "Esa ruta es muy larga para Windows. Elige una corta, como {0}.", "That path is too long for Windows. Choose a short one, like {0}.", "Esse caminho é longo demais para o Windows. Escolha um curto, como {0}.", "Ce chemin est trop long pour Windows. Choisissez-en un court, comme {0}." } },
        { "sin_permiso", new[] { "Windows no deja escribir en esa carpeta. Elige otra.", "Windows does not allow writing to that folder. Choose another one.", "O Windows não permite gravar nessa pasta. Escolha outra.", "Windows n'autorise pas l'écriture dans ce dossier. Choisissez-en un autre." } },
        { "ritmo", new[] { "Velocidad", "Speed", "Velocidade", "Vitesse" } },
        { "normal", new[] { "Normal", "Normal", "Normal", "Normale" } },
        { "normal_nota", new[] { "Aprovecha casi todo el PC. Es la más rápida.", "Uses almost the whole PC. This is the fastest.", "Usa quase todo o PC. É a mais rápida.", "Utilise presque tout le PC. C'est la plus rapide." } },
        { "tranquila", new[] { "Tranquila", "Light", "Leve", "Légère" } },
        { "tranquila_nota", new[] { "Para seguir usando el PC. Tarda cerca del doble.", "To keep using the PC. Takes about twice as long.", "Para continuar usando o PC. Leva cerca do dobro.", "Pour continuer à utiliser le PC. Environ deux fois plus long." } },
        { "nota", new[] { "Tarda unas 2 horas en un PC de 6 núcleos con 16 GB de memoria, y de 4 a 6 en uno de 4 núcleos con 8 GB. Puedes detenerlo cuando quieras: después sigue donde iba. Descarga dos programas de sus páginas oficiales, AssetRipper y ffmpeg. Tu juego no se modifica y nada de él sale de este PC.",
                          "It takes about 2 hours on a 6-core PC with 16 GB of memory, and 4 to 6 on a 4-core one with 8 GB. You can stop it whenever you like: it carries on where it left off. It downloads two programs from their official pages, AssetRipper and ffmpeg. Your game is not modified and nothing of it leaves this PC.",
                          "Leva cerca de 2 horas em um PC de 6 núcleos com 16 GB de memória, e de 4 a 6 em um de 4 núcleos com 8 GB. Você pode parar quando quiser: depois continua de onde parou. Baixa dois programas das páginas oficiais, AssetRipper e ffmpeg. Seu jogo não é modificado e nada dele sai deste PC.",
                          "Cela prend environ 2 heures sur un PC à 6 cœurs avec 16 Go de mémoire, et 4 à 6 sur un PC à 4 cœurs avec 8 Go. Vous pouvez l'arrêter quand vous voulez : il reprendra où il en était. Il télécharge deux programmes depuis leurs pages officielles, AssetRipper et ffmpeg. Votre jeu n'est pas modifié et rien n'en sort de ce PC." } },
        { "crear", new[] { "Crear", "Create", "Criar", "Créer" } },
        { "continuar", new[] { "Continuar donde iba", "Carry on where it left off", "Continuar de onde parou", "Reprendre où il en était" } },
        { "ver_listo", new[] { "Ya está creado: copiarlo a la SD", "Already created: copy it to the SD card", "Já está criado: copiar para o cartão SD", "Déjà créé : le copier sur la carte SD" } },
        // progreso
        { "creando", new[] { "Creando tu juego", "Creating your game", "Criando seu jogo", "Création de votre jeu" } },
        { "calculando", new[] { "Calculando cuánto falta…", "Working out the time left…", "Calculando o tempo restante…", "Calcul du temps restant…" } },
        { "falta_h", new[] { "Quedan unas {0} h {1} min", "About {0} h {1} min left", "Faltam cerca de {0} h {1} min", "Encore {0} h {1} min environ" } },
        { "falta_m", new[] { "Quedan unos {0} min", "About {0} min left", "Faltam cerca de {0} min", "Encore {0} min environ" } },
        { "falta_poco", new[] { "Queda menos de un minuto", "Less than a minute left", "Falta menos de um minuto", "Moins d'une minute" } },
        { "detener", new[] { "Detener", "Stop", "Parar", "Arrêter" } },
        { "detener_nota", new[] { "Puedes detenerlo o cerrar la ventana: lo que ya está hecho se guarda.", "You can stop it or close the window: what is already done is kept.", "Você pode parar ou fechar a janela: o que já foi feito fica salvo.", "Vous pouvez l'arrêter ou fermer la fenêtre : ce qui est fait est conservé." } },
        { "p_herramientas", new[] { "Descargar AssetRipper y ffmpeg", "Download AssetRipper and ffmpeg", "Baixar AssetRipper e ffmpeg", "Télécharger AssetRipper et ffmpeg" } },
        { "p_extraer", new[] { "Extraer el juego", "Extract the game", "Extrair o jogo", "Extraire le jeu" } },
        { "p_indices", new[] { "Preparar los índices", "Prepare the indexes", "Preparar os índices", "Préparer les index" } },
        { "p_objetos", new[] { "Enemigos, personajes y objetos", "Enemies, characters and objects", "Inimigos, personagens e objetos", "Ennemis, personnages et objets" } },
        { "p_salas", new[] { "Salas y salidas", "Rooms and exits", "Salas e saídas", "Salles et sorties" } },
        { "p_empacar", new[] { "Animaciones, efectos y sonidos", "Animations, effects and sounds", "Animações, efeitos e sons", "Animations, effets et sons" } },
        { "p_juego", new[] { "Menús, mapa, textos y música", "Menus, map, text and music", "Menus, mapa, textos e música", "Menus, carte, textes et musique" } },
        { "p_decorados", new[] { "Escenarios a 720p", "Scenery at 720p", "Cenários em 720p", "Décors en 720p" } },
        { "p_dibujos", new[] { "Personajes a 720p", "Characters at 720p", "Personagens em 720p", "Personnages en 720p" } },
        { "p_videos", new[] { "Cinemáticas", "Cutscenes", "Cinemáticas", "Cinématiques" } },
        { "p_final", new[] { "Armar el juego para la Wii U", "Put the Wii U game together", "Montar o jogo para o Wii U", "Assembler le jeu pour la Wii U" } },
        { "n_de", new[] { "{0} de {1}", "{0} of {1}", "{0} de {1}", "{0} sur {1}" } },
        { "mb_de", new[] { "{0}: {1} de {2} MB", "{0}: {1} of {2} MB", "{0}: {1} de {2} MB", "{0} : {1} sur {2} Mo" } },
        // terminado
        { "listo", new[] { "Tu juego está listo", "Your game is ready", "Seu jogo está pronto", "Votre jeu est prêt" } },
        { "listo_nota", new[] { "Pon en este PC la tarjeta SD de tu Wii U y cópialo. Si ya lo tenías, tus partidas y ajustes se quedan como están.", "Put your Wii U's SD card in this PC and copy it. If you already had it, your saves and settings stay as they are.", "Coloque o cartão SD do seu Wii U neste PC e copie. Se você já tinha o jogo, seus saves e ajustes ficam como estão.", "Insérez la carte SD de votre Wii U dans ce PC et copiez-le. Si vous l'aviez déjà, vos sauvegardes et réglages ne changent pas." } },
        { "sd", new[] { "Tarjeta SD", "SD card", "Cartão SD", "Carte SD" } },
        { "sd_no", new[] { "No veo ninguna tarjeta. Conéctala y aparecerá aquí.", "No card found. Insert it and it will appear here.", "Nenhum cartão encontrado. Conecte-o e ele aparecerá aqui.", "Aucune carte détectée. Insérez-la et elle apparaîtra ici." } },
        { "sd_libre", new[] { "{0:N1} GB libres", "{0:N1} GB free", "{0:N1} GB livres", "{0:N1} Go libres" } },
        { "sd_wiiu", new[] { "Tiene la carpeta wiiu", "Has the wiiu folder", "Tem a pasta wiiu", "Contient le dossier wiiu" } },
        { "sd_otra", new[] { "No tiene la carpeta wiiu: ¿es la de tu Wii U?", "No wiiu folder: is it your Wii U's card?", "Não tem a pasta wiiu: é o cartão do seu Wii U?", "Pas de dossier wiiu : est-ce la carte de votre Wii U ?" } },
        { "copiar", new[] { "Copiar a la SD ({0:N1} GB)", "Copy to the SD card ({0:N1} GB)", "Copiar para o cartão SD ({0:N1} GB)", "Copier sur la carte SD ({0:N1} Go)" } },
        { "copiando", new[] { "Copiando y comprobando…", "Copying and checking…", "Copiando e verificando…", "Copie et vérification…" } },
        { "comparando", new[] { "Comprobando lo que ya está en la tarjeta…", "Checking what is already on the card…", "Verificando o que já está no cartão…", "Vérification de ce qui est déjà sur la carte…" } },
        { "copiado", new[] { "Copiado y comprobado", "Copied and checked", "Copiado e verificado", "Copié et vérifié" } },
        { "copiado_nota", new[] { "Expulsa la tarjeta desde Windows y ponla en tu Wii U. Con Aroma, Hollow Knight aparece en el menú de la consola.", "Eject the card from Windows and put it in your Wii U. With Aroma, Hollow Knight appears in the console's menu.", "Ejete o cartão pelo Windows e coloque no seu Wii U. Com o Aroma, Hollow Knight aparece no menu do console.", "Éjectez la carte depuis Windows et mettez-la dans votre Wii U. Avec Aroma, Hollow Knight apparaît dans le menu de la console." } },
        { "abrir", new[] { "Abrir la carpeta", "Open the folder", "Abrir a pasta", "Ouvrir le dossier" } },
        { "limpiar", new[] { "Borrar lo temporal", "Delete temporary files", "Apagar temporários", "Supprimer les fichiers temporaires" } },
        { "limpiar_p", new[] { "¿Borrar los archivos temporales?", "Delete the temporary files?", "Apagar os arquivos temporários?", "Supprimer les fichiers temporaires ?" } },
        { "limpiar_nota", new[] { "Se borra lo que quedó de la conversión en {0}. El juego terminado se conserva. Si más adelante sale una versión nueva de este programa, habrá que convertirlo todo otra vez.", "This deletes what the conversion left in {0}. The finished game is kept. If a new version of this program comes out later, everything will have to be converted again.", "Isto apaga o que sobrou da conversão em {0}. O jogo pronto é mantido. Se sair uma versão nova deste programa, será preciso converter tudo de novo.", "Cela supprime ce que la conversion a laissé dans {0}. Le jeu terminé est conservé. Si une nouvelle version de ce programme sort, il faudra tout reconvertir." } },
        { "limpiando", new[] { "Borrando…", "Deleting…", "Apagando…", "Suppression…" } },
        { "limpio", new[] { "Se liberaron {0:N1} GB", "{0:N1} GB freed", "{0:N1} GB liberados", "{0:N1} Go libérés" } },
        { "volver", new[] { "Volver", "Back", "Voltar", "Retour" } },
        { "borrar", new[] { "Borrar", "Delete", "Apagar", "Supprimer" } },
        { "cancelar", new[] { "Cancelar", "Cancel", "Cancelar", "Annuler" } },
        // cerrar a medias
        { "cerrar_p", new[] { "¿Detener y cerrar?", "Stop and close?", "Parar e fechar?", "Arrêter et fermer ?" } },
        { "cerrar_nota", new[] { "Lo que ya está hecho se guarda. La próxima vez que abras el programa sigue donde iba.", "What is already done is kept. The next time you open the program it carries on where it left off.", "O que já foi feito fica salvo. Na próxima vez que abrir o programa, ele continua de onde parou.", "Ce qui est fait est conservé. À la prochaine ouverture, le programme reprendra où il en était." } },
        { "cerrar_si", new[] { "Detener y cerrar", "Stop and close", "Parar e fechar", "Arrêter et fermer" } },
        { "cerrar_no", new[] { "Seguir", "Keep going", "Continuar", "Continuer" } },
        // fallos
        { "reintentar", new[] { "Intentar otra vez", "Try again", "Tentar de novo", "Réessayer" } },
        { "ver_registro", new[] { "Ver el registro", "See the log", "Ver o registro", "Voir le journal" } },
        { "sin_motor", new[] { "Falta la carpeta motor", "The motor folder is missing", "Falta a pasta motor", "Le dossier motor est absent" } },
        { "sin_motor_nota", new[] { "Descomprime el archivo .zip completo en una carpeta y abre el programa desde ahí.", "Extract the whole .zip file to a folder and open the program from there.", "Extraia o arquivo .zip completo em uma pasta e abra o programa a partir dela.", "Extrayez tout le fichier .zip dans un dossier et ouvrez le programme depuis celui-ci." } },
        { "e_titulo", new[] { "No se pudo terminar", "It could not finish", "Não foi possível terminar", "Impossible de terminer" } },
        { "e_descarga", new[] { "No se pudo descargar {0}. Revisa la conexión a internet y que el antivirus no lo bloquee, y vuelve a intentarlo.", "{0} could not be downloaded. Check the internet connection and that the antivirus is not blocking it, then try again.", "Não foi possível baixar {0}. Verifique a conexão com a internet e se o antivírus não está bloqueando, e tente de novo.", "Impossible de télécharger {0}. Vérifiez la connexion à Internet et que l'antivirus ne le bloque pas, puis réessayez." } },
        { "e_extraer", new[] { "AssetRipper no pudo extraer el juego. En Steam, usa «Verificar integridad de los archivos» y vuelve a intentarlo.", "AssetRipper could not extract the game. In Steam, use \"Verify integrity of game files\" and try again.", "O AssetRipper não conseguiu extrair o jogo. Na Steam, use \"Verificar integridade dos arquivos\" e tente de novo.", "AssetRipper n'a pas pu extraire le jeu. Dans Steam, utilisez « Vérifier l'intégrité des fichiers », puis réessayez." } },
        { "e_paso", new[] { "Falló el paso «{0}». A veces es falta de memoria: cierra otros programas o usa la velocidad Tranquila. Lo que ya estaba hecho se conserva.", "The step \"{0}\" failed. Sometimes it is a lack of memory: close other programs or use the Light speed. What was already done is kept.", "A etapa \"{0}\" falhou. Às vezes é falta de memória: feche outros programas ou use a velocidade Leve. O que já estava feito é mantido.", "L'étape « {0} » a échoué. C'est parfois un manque de mémoire : fermez d'autres programmes ou choisissez la vitesse Légère. Ce qui était fait est conservé." } },
        { "e_disco", new[] { "La unidad de la carpeta de trabajo se quedó sin espacio. Libera espacio y vuelve a intentarlo: sigue donde iba.", "The work folder's drive ran out of space. Free up some space and try again: it carries on where it left off.", "A unidade da pasta de trabalho ficou sem espaço. Libere espaço e tente de novo: continua de onde parou.", "Le disque du dossier de travail est plein. Libérez de l'espace et réessayez : il reprendra où il en était." } },
        { "e_incompleto", new[] { "Al juego creado le faltan archivos, así que no se armó. Mira el registro para saber cuáles.", "The created game is missing files, so it was not put together. See the log to find out which.", "Faltam arquivos no jogo criado, então ele não foi montado. Veja o registro para saber quais.", "Il manque des fichiers au jeu créé, il n'a donc pas été assemblé. Consultez le journal pour savoir lesquels." } },
        { "e_carpeta", new[] { "No se puede escribir en la carpeta de trabajo. Elige otra.", "The work folder cannot be written to. Choose another one.", "Não é possível gravar na pasta de trabalho. Escolha outra.", "Impossible d'écrire dans le dossier de travail. Choisissez-en un autre." } },
        { "e_en_uso", new[] { "Otra ventana de este programa ya está usando esa carpeta.", "Another window of this program is already using that folder.", "Outra janela deste programa já está usando essa pasta.", "Une autre fenêtre de ce programme utilise déjà ce dossier." } },
        { "e_juego", new[] { "Hollow Knight ya no está en la carpeta elegida.", "Hollow Knight is no longer in the chosen folder.", "Hollow Knight não está mais na pasta escolhida.", "Hollow Knight n'est plus dans le dossier choisi." } },
        { "e_no_borra", new[] { "Windows no dejó borrar un archivo temporal. Cierra las ventanas que tengan abierta esa carpeta y vuelve a intentarlo.", "Windows did not allow a temporary file to be deleted. Close any window that has that folder open and try again.", "O Windows não permitiu apagar um arquivo temporário. Feche as janelas com essa pasta aberta e tente de novo.", "Windows n'a pas permis de supprimer un fichier temporaire. Fermez les fenêtres où ce dossier est ouvert et réessayez." } },
        { "e_sin_terminar", new[] { "En esa carpeta no hay un juego terminado.", "There is no finished game in that folder.", "Não há um jogo pronto nessa pasta.", "Il n'y a pas de jeu terminé dans ce dossier." } },
        { "e_sin_sd", new[] { "La tarjeta ya no está conectada.", "The card is no longer connected.", "O cartão não está mais conectado.", "La carte n'est plus connectée." } },
        { "e_sd_llena", new[] { "No cabe en la tarjeta: hacen falta {0:N1} GB y hay {1:N1}. Libera espacio y vuelve a intentarlo.", "It does not fit on the card: {0:N1} GB are needed and {1:N1} are free. Free up space and try again.", "Não cabe no cartão: são necessários {0:N1} GB e há {1:N1}. Libere espaço e tente de novo.", "Pas assez de place sur la carte : il faut {0:N1} Go et il y en a {1:N1}. Libérez de l'espace et réessayez." } },
        { "e_sd_mala", new[] { "Lo que se leyó de la tarjeta no es igual a lo que se copió. La tarjeta o el lector pueden estar fallando: prueba con otro lector o con otra tarjeta.", "What was read back from the card is not what was copied. The card or the reader may be failing: try another reader or another card.", "O que foi lido do cartão não é igual ao que foi copiado. O cartão ou o leitor pode estar com defeito: tente outro leitor ou outro cartão.", "Ce qui a été relu sur la carte diffère de ce qui a été copié. La carte ou le lecteur est peut-être défaillant : essayez un autre lecteur ou une autre carte." } },
        { "e_sd_error", new[] { "Windows no pudo escribir en la tarjeta. Revisa que no tenga puesto el seguro contra escritura y vuelve a conectarla.", "Windows could not write to the card. Check that its write-protect switch is off and connect it again.", "O Windows não conseguiu gravar no cartão. Verifique se a trava de proteção está desligada e conecte-o de novo.", "Windows n'a pas pu écrire sur la carte. Vérifiez que la protection en écriture est désactivée et reconnectez-la." } },
        { "e_interno", new[] { "Pasó algo inesperado. El registro tiene los detalles.", "Something unexpected happened. The log has the details.", "Aconteceu algo inesperado. O registro tem os detalhes.", "Un problème inattendu est survenu. Le journal contient les détails." } },
    };
}
