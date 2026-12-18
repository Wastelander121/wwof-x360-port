# tbc launcher text in German, French, Spanish and Italian, keyed by the English (the code's own).
#
# Translated by AI (Claude) and not yet checked by native speakers: the launcher says so beside its
# language selector. The source is the "Launcher Text" sheet (installer text, all 281 strings of
# 0.3.0), plus the strings added since. A string missing here shows in English, so a new English
# string never breaks a translated launcher; add its four translations here when there's time.
#
# Placeholders in {braces} stay as they are: tr() fills them in after translating.

import ctypes
import re

LANGUAGE_CODES = ("en", "de", "fr", "es", "it")
NATIVE_NAMES = {"en": "English", "de": "Deutsch", "fr": "Français", "es": "Español", "it": "Italiano"}
# The game's language setting (the launcher's Audio tab) -> a launcher language.
GAME_LANGUAGE_CODE = {"English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it"}
_COLUMN = {"de": 0, "fr": 1, "es": 2, "it": 3}
_language = "en"


def set_language(code):
    global _language
    _language = code if code in LANGUAGE_CODES else "en"


def language():
    return _language


def system_language():
    """Windows' display language, if the launcher has it; else English."""
    try:
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    except (AttributeError, OSError):
        return "en"
    return {0x07: "de", 0x0C: "fr", 0x0A: "es", 0x10: "it", 0x11: "ja"}.get(primary, "en")


def resolve(choice, game_language=None):
    """The launcher language for the setting: a code, or "same" (as the game; Windows' language
    when there's no game setting yet)."""
    if choice in LANGUAGE_CODES:
        return choice
    if game_language in GAME_LANGUAGE_CODE:
        return GAME_LANGUAGE_CODE[game_language]
    return system_language()


class Text(str):
    """A translated text that remembers its English: logs stay in English (user, 4 Dec), whatever the UI shows."""
    english = ""


def english(text):
    """The English of a text tr() made (or of an exception whose message it made); anything else as it is."""
    if isinstance(text, BaseException):
        text = text.args[0] if len(text.args) == 1 else str(text)
    return getattr(text, "english", None) or str(text)


def tr(text, context=None, **values):
    """The text in the launcher's language, with {placeholders} filled in from values."""
    source = text
    if _language != "en":
        row = CONTEXT.get((context, text)) or TEXT.get(text)
        if row:
            text = row[_COLUMN[_language]]
    out = Text(text.format(**values) if values else text)
    out.english = source.format(**values) if values else source
    return out


_PARTS = re.compile(r"^(.*?)( \([^()]*\))$")


def tr_label(label):
    """A setting's choice: the whole label if it's known, else its words in brackets at the end
    (render resolutions are built from numbers and such a part: "1680×720 (original height)")."""
    if _language == "en" or label in TEXT:
        return tr(label)
    m = _PARTS.match(label)
    if m and m.group(2) in TEXT:
        return m.group(1) + tr(m.group(2))
    return label


# The same English with another meaning: (context, English).
CONTEXT = {
    ("column", "Save"): ("Spielstand", "Sauvegarde", "Partida", "Salvataggio"),
}

TEXT = {
    'The Bourne Conspiracy': (
        'The Bourne Conspiracy',
        'The Bourne Conspiracy',
        'The Bourne Conspiracy',
        'The Bourne Conspiracy'),
    'THE BOURNE CONSPIRACY': (
        'THE BOURNE CONSPIRACY',
        'THE BOURNE CONSPIRACY',
        'THE BOURNE CONSPIRACY',
        'THE BOURNE CONSPIRACY'),
    'Launcher {version}': (
        'Launcher {version}',
        'Lanceur {version}',
        'Lanzador {version}',
        'Launcher {version}'),
    "Your game was built with {built}; this launcher is {version}. Reinstall to rebuild the game with this version's changes.": (
        'Dein Spiel wurde mit {built} erstellt, dieser Launcher ist {version}. Installiere neu, um das Spiel mit den Änderungen dieser Version neu zu erstellen.',
        'Votre jeu a été compilé avec la version {built} ; ce lanceur est la version {version}. Réinstallez pour recompiler le jeu avec les changements de cette version.',
        'Tu juego se compiló con la versión {built}; este lanzador es la {version}. Reinstala para recompilar el juego con los cambios de esta versión.',
        'Il gioco è stato compilato con la versione {built}; questo launcher è la {version}. Reinstalla per ricompilare il gioco con le modifiche di questa versione.'),
    'Reinstall now': (
        'Jetzt neu installieren',
        'Réinstaller maintenant',
        'Reinstalar ahora',
        'Reinstalla ora'),
    'Update available: {version} (you have {current}).': (
        'Update verfügbar: {version} (du hast {current}).',
        'Mise à jour disponible : {version} (vous avez la {current}).',
        'Actualización disponible: {version} (tienes la {current}).',
        'Aggiornamento disponibile: {version} (hai la {current}).'),
    'Download and update': (
        'Herunterladen und aktualisieren',
        'Télécharger et mettre à jour',
        'Descargar y actualizar',
        'Scarica e aggiorna'),
    "What's new": (
        'Was ist neu',
        'Nouveautés',
        'Novedades',
        'Novità'),
    'Game files': (
        'Spieldateien',
        'Fichiers du jeu',
        'Archivos del juego',
        'File di gioco'),
    'Display': (
        'Anzeige',
        'Affichage',
        'Pantalla',
        'Schermo'),
    'Graphics': (
        'Grafik',
        'Graphismes',
        'Gráficos',
        'Grafica'),
    'Camera': (
        'Kamera',
        'Caméra',
        'Cámara',
        'Telecamera'),
    'Controls': (
        'Steuerung',
        'Commandes',
        'Controles',
        'Comandi'),
    'Saves': (
        'Spielstände',
        'Sauvegardes',
        'Partidas guardadas',
        'Salvataggi'),
    'Achievements': (
        'Erfolge',
        'Succès',
        'Logros',
        'Obiettivi'),
    'Installed in {folder}': (
        'Installiert in {folder}',
        'Installé dans {folder}',
        'Instalado en {folder}',
        'Installato in {folder}'),
    'Reinstall from a disc image...': (
        'Von einem Disc-Abbild neu installieren...',
        'Réinstaller depuis une image disque...',
        'Reinstalar desde una imagen de disco...',
        "Reinstalla da un'immagine disco..."),
    'Use a different install...': (
        'Andere Installation verwenden...',
        'Utiliser une autre installation...',
        'Usar otra instalación...',
        "Usa un'altra installazione..."),
    'Help': (
        'Hilfe',
        'Aide',
        'Ayuda',
        'Aiuto'),
    'Open logs': (
        'Logs öffnen',
        'Ouvrir les journaux',
        'Abrir registros',
        'Apri i log'),
    'Save crash report': (
        'Absturzbericht speichern',
        'Enregistrer un rapport de plantage',
        'Guardar informe de error',
        'Salva rapporto di arresto anomalo'),
    'Check for updates': (
        'Nach Updates suchen',
        'Rechercher des mises à jour',
        'Buscar actualizaciones',
        'Cerca aggiornamenti'),
    'Game': (
        'Spiel',
        'Jeu',
        'Juego',
        'Gioco'),
    'Language': (
        'Sprache',
        'Langue',
        'Idioma',
        'Lingua'),
    'English': (
        'Englisch',
        'Anglais',
        'Inglés',
        'Inglese'),
    'German': (
        'Deutsch',
        'Allemand',
        'Alemán',
        'Tedesco'),
    'French': (
        'Französisch',
        'Français',
        'Francés',
        'Francese'),
    'Spanish': (
        'Spanisch',
        'Espagnol',
        'Español',
        'Spagnolo'),
    'Italian': (
        'Italienisch',
        'Italien',
        'Italiano',
        'Italiano'),
    "The game's voices, subtitles and text, all in this language (each language has only its own voices and subtitles). The achievement names follow it too.": (
        'Stimmen, Untertitel und Texte des Spiels, alle in dieser Sprache (jede Sprache hat nur ihre eigenen Stimmen und Untertitel). Auch die Namen der Erfolge folgen ihr.',
        "Les voix, sous-titres et textes du jeu, tous dans cette langue (chaque langue n'a que ses propres voix et sous-titres). Les noms des succès la suivent aussi.",
        'Las voces, subtítulos y textos del juego, todo en este idioma (cada idioma solo tiene sus propias voces y subtítulos). Los nombres de los logros también lo siguen.',
        'Voci, sottotitoli e testi del gioco, tutti in questa lingua (ogni lingua ha solo le proprie voci e i propri sottotitoli). Anche i nomi degli obiettivi la seguono.'),
    'Renderer': (
        'Renderer',
        'Moteur de rendu',
        'Renderizador',
        'Renderer'),
    'Native (Vulkan, recommended)': (
        'Nativ (Vulkan, empfohlen)',
        'Natif (Vulkan, recommandé)',
        'Nativo (Vulkan, recomendado)',
        'Nativo (Vulkan, consigliato)'),
    'Xenos (Direct3D 12)': (
        'Xenos (Direct3D 12)',
        'Xenos (Direct3D 12)',
        'Xenos (Direct3D 12)',
        'Xenos (Direct3D 12)'),
    'Fullscreen': (
        'Vollbild',
        'Plein écran',
        'Pantalla completa',
        'Schermo intero'),
    'Output resolution': (
        'Ausgabeauflösung',
        'Résolution de sortie',
        'Resolución de salida',
        'Risoluzione di uscita'),
    'Original (720p)': (
        'Standard (720p)',
        'Standard (720p)',
        'Estándar (720p)',
        'Standard (720p)'),
    '1080p': (
        '1080p',
        '1080p',
        '1080p',
        '1080p'),
    '1440p': (
        '1440p',
        '1440p',
        '1440p',
        '1440p'),
    '4K': (
        '4K',
        '4K',
        '4K',
        '4K'),
    '2560×1080 ultrawide (experimental)': (
        '2560×1080 Ultrawide (experimentell)',
        '2560×1080 ultra-large (expérimental)',
        '2560×1080 ultrapanorámico (experimental)',
        '2560×1080 ultrawide (sperimentale)'),
    '3440×1440 ultrawide (experimental)': (
        '3440×1440 Ultrawide (experimentell)',
        '3440×1440 ultra-large (expérimental)',
        '3440×1440 ultrapanorámico (experimental)',
        '3440×1440 ultrawide (sperimentale)'),
    '3840×1600 ultrawide (experimental)': (
        '3840×1600 Ultrawide (experimentell)',
        '3840×1600 ultra-large (expérimental)',
        '3840×1600 ultrapanorámico (experimental)',
        '3840×1600 ultrawide (sperimentale)'),
    'Ultrawide outputs are experimental and need the native renderer.': (
        'Ultrawide-Ausgaben sind experimentell und benötigen den nativen Renderer.',
        'Les sorties ultra-larges sont expérimentales et nécessitent le moteur de rendu natif.',
        'Las salidas ultrapanorámicas son experimentales y necesitan el renderizador nativo.',
        'Le uscite ultrawide sono sperimentali e richiedono il renderer nativo.'),
    'Render resolution (sharper, slower)': (
        'Renderauflösung (schärfer, langsamer)',
        'Résolution de rendu (plus nette, plus lente)',
        'Resolución de renderizado (más nítida, más lenta)',
        'Risoluzione di rendering (più nitida, più lenta)'),
    '1280×720 (original)': (
        '1280×720 (Standard)',
        '1280×720 (standard)',
        '1280×720 (estándar)',
        '1280×720 (standard)'),
    '1920×1080 (Xenos: 1440p)': (
        '1920×1080 (Xenos: 1440p)',
        '1920×1080 (Xenos : 1440p)',
        '1920×1080 (Xenos: 1440p)',
        '1920×1080 (Xenos: 1440p)'),
    '2560×1440 (demanding)': (
        '2560×1440 (anspruchsvoll)',
        '2560×1440 (exigeant)',
        '2560×1440 (exigente)',
        '2560×1440 (impegnativo)'),
    '3840×2160 (very demanding)': (
        '3840×2160 (sehr anspruchsvoll)',
        '3840×2160 (très exigeant)',
        '3840×2160 (muy exigente)',
        '3840×2160 (molto impegnativo)'),
    ' (original height)': (
        ' (Standardhöhe)',
        ' (hauteur standard)',
        ' (altura estándar)',
        ' (altezza standard)'),
    ' (your screen)': (
        ' (dein Bildschirm)',
        ' (votre écran)',
        ' (tu pantalla)',
        ' (il tuo schermo)'),
    ' (very demanding)': (
        ' (sehr anspruchsvoll)',
        ' (très exigeant)',
        ' (muy exigente)',
        ' (molto impegnativo)'),
    'Graphics path': (
        'Grafikpfad',
        'Chemin graphique',
        'Ruta gráfica',
        'Percorso grafico'),
    'Auto (ROV above 720p)': (
        'Auto (ROV über 720p)',
        'Auto (ROV au-dessus de 720p)',
        'Auto (ROV por encima de 720p)',
        'Auto (ROV sopra 720p)'),
    'Render targets (RTV)': (
        'Render-Targets (RTV)',
        'Cibles de rendu (RTV)',
        'Destinos de renderizado (RTV)',
        'Render target (RTV)'),
    'Shader EDRAM (ROV)': (
        'Shader-EDRAM (ROV)',
        'EDRAM par shader (ROV)',
        'EDRAM por shader (ROV)',
        'EDRAM via shader (ROV)'),
    'Upscaling filter': (
        'Skalierungsfilter',
        "Filtre de mise à l'échelle",
        'Filtro de escalado',
        'Filtro di upscaling'),
    'Bilinear (original)': (
        'Bilinear (Standard)',
        'Bilinéaire (standard)',
        'Bilineal (estándar)',
        'Bilineare (standard)'),
    'FSR (sharper 3D, softer text)': (
        'FSR (schärferes 3D, weicherer Text)',
        'FSR (3D plus net, texte plus doux)',
        'FSR (3D más nítido, texto más suave)',
        'FSR (3D più nitido, testo più morbido)'),
    'CAS (sharpen only)': (
        'CAS (nur Schärfen)',
        'CAS (netteté uniquement)',
        'CAS (solo nitidez)',
        'CAS (solo nitidezza)'),
    'Anti-aliasing': (
        'Kantenglättung',
        'Anticrénelage',
        'Antialiasing',
        'Antialiasing'),
    'Off': (
        'Aus',
        'Désactivé',
        'Desactivado',
        'Disattivato'),
    'FXAA': (
        'FXAA',
        'FXAA',
        'FXAA',
        'FXAA'),
    'Frame rate': (
        'Bildrate',
        "Fréquence d'images",
        'Velocidad de fotogramas',
        'Frequenza fotogrammi'),
    '30 (original)': (
        '30 (Standard)',
        '30 (standard)',
        '30 (estándar)',
        '30 (standard)'),
    '120 (experimental)': (
        '120 (experimentell)',
        '120 (expérimental)',
        '120 (experimental)',
        '120 (sperimentale)'),
    '144 (experimental)': (
        '144 (experimentell)',
        '144 (expérimental)',
        '144 (experimental)',
        '144 (sperimentale)'),
    'Unlimited (experimental)': (
        'Unbegrenzt (experimentell)',
        'Illimitée (expérimental)',
        'Ilimitada (experimental)',
        'Illimitata (sperimentale)'),
    'FPS counter': (
        'FPS-Anzeige',
        "Compteur d'IPS",
        'Contador de FPS',
        'Contatore FPS'),
    'FPS': (
        'FPS',
        'IPS',
        'FPS',
        'FPS'),
    'Detailed (GPU, CPU, memory)': (
        'Detailliert (GPU, CPU, Speicher)',
        'Détaillé (GPU, CPU, mémoire)',
        'Detallado (GPU, CPU, memoria)',
        'Dettagliato (GPU, CPU, memoria)'),
    'VSync (off: may tear, can be faster)': (
        'VSync (aus: kann reißen, kann schneller sein)',
        'VSync (désactivée : déchirures possibles, peut être plus rapide)',
        'VSync (desactivada: puede haber tearing, puede ir más rápido)',
        'VSync (disattivata: possibile tearing, può essere più veloce)'),
    'Original Xbox 360 frame pacing (slower)': (
        'Bildtakt der Xbox 360 (langsamer)',
        "Cadence d'images de la Xbox 360 (plus lente)",
        'Ritmo de fotogramas de Xbox 360 (más lento)',
        'Cadenza fotogrammi della Xbox 360 (più lenta)'),
    'Achievement pop-ups': (
        'Erfolgs-Pop-ups',
        'Notifications de succès',
        'Avisos de logros',
        'Popup degli obiettivi'),
    'Native renderer by the Skullburglar project (github.com/nlwstein/skullburglar, BSD 3-Clause).': (
        'Nativer Renderer vom Skullburglar-Projekt (github.com/nlwstein/skullburglar, BSD 3-Clause).',
        'Moteur de rendu natif par le projet Skullburglar (github.com/nlwstein/skullburglar, BSD 3-Clause).',
        'Renderizador nativo del proyecto Skullburglar (github.com/nlwstein/skullburglar, BSD 3-Clause).',
        'Renderer nativo del progetto Skullburglar (github.com/nlwstein/skullburglar, BSD 3-Clause).'),
    'Motion blur': (
        'Bewegungsunschärfe',
        'Flou de mouvement',
        'Desenfoque de movimiento',
        'Sfocatura di movimento'),
    'Depth of field': (
        'Tiefenschärfe',
        'Profondeur de champ',
        'Profundidad de campo',
        'Profondità di campo'),
    'Bloom': (
        'Bloom',
        'Bloom',
        'Bloom',
        'Bloom'),
    'Lens flares': (
        'Linsenreflexe',
        "Reflets d'objectif",
        'Destellos de lente',
        'Riflessi lente'),
    'Heat haze / distortion': (
        'Hitzeflimmern / Verzerrung',
        'Brume de chaleur / distorsion',
        'Calima / distorsión',
        'Foschia di calore / distorsione'),
    'Brightness (%)': (
        'Helligkeit (%)',
        'Luminosité (%)',
        'Brillo (%)',
        'Luminosità (%)'),
    'Brightness is for the native renderer (Xenos ignores it); black and white stay as they are.': (
        'Helligkeit gilt für den nativen Renderer (Xenos ignoriert sie); Schwarz und Weiß bleiben unverändert.',
        "La luminosité s'applique au moteur de rendu natif (Xenos l'ignore) ; le noir et le blanc restent inchangés.",
        'El brillo es para el renderizador nativo (Xenos lo ignora); el negro y el blanco no cambian.',
        'La luminosità vale per il renderer nativo (Xenos la ignora); nero e bianco restano invariati.'),
    'Field of view (%)': (
        'Sichtfeld (%)',
        'Champ de vision (%)',
        'Campo de visión (%)',
        'Campo visivo (%)'),
    'Look further up and down': (
        'Weiter nach oben und unten schauen',
        'Regarder plus loin en haut et en bas',
        'Mirar más arriba y abajo',
        'Guarda più in alto e in basso'),
    'No camera auto-recentre': (
        'Keine automatische Kamera-Zentrierung',
        'Pas de recentrage automatique de la caméra',
        'Sin recentrado automático de la cámara',
        'Nessun ricentramento automatico della telecamera'),
    'Linear stick turning (no turn acceleration, controller)': (
        'Lineares Stick-Drehen (keine Dreh-Beschleunigung, Controller)',
        'Rotation linéaire au stick (sans accélération, manette)',
        'Giro lineal con el stick (sin aceleración de giro, mando)',
        'Rotazione lineare con lo stick (senza accelerazione, controller)'),
    'Keyboard and mouse': (
        'Tastatur und Maus',
        'Clavier et souris',
        'Teclado y ratón',
        'Tastiera e mouse'),
    'Key binds': (
        'Tastenbelegung',
        'Touches',
        'Asignación de teclas',
        'Tasti'),
    'Stick dead zone (%)': (
        'Stick-Totzone (%)',
        'Zone morte du stick (%)',
        'Zona muerta del stick (%)',
        'Zona morta dello stick (%)'),
    'Stick turn speed (%)': (
        'Stick-Drehgeschwindigkeit (%)',
        'Vitesse de rotation du stick (%)',
        'Velocidad de giro del stick (%)',
        'Velocità di rotazione dello stick (%)'),
    'Controller vibration (%, 0 = off)': (
        'Controller-Vibration (%, 0 = aus)',
        'Vibrations de la manette (%, 0 = désactivées)',
        'Vibración del mando (%, 0 = desactivada)',
        'Vibrazione del controller (%, 0 = disattivata)'),
    'Mouse': (
        'Maus',
        'Souris',
        'Ratón',
        'Mouse'),
    'Mouse turns the camera directly (mouse look)': (
        'Maus dreht die Kamera direkt (Maussteuerung)',
        'La souris tourne directement la caméra (visée souris)',
        'El ratón gira la cámara directamente (vista con ratón)',
        'Il mouse ruota direttamente la telecamera (mouse look)'),
    'Direct (1:1)': (
        'Direkt (1:1)',
        'Direct (1:1)',
        'Directo (1:1)',
        'Diretto (1:1)'),
    'Mouse sensitivity (%)': (
        'Mausempfindlichkeit (%)',
        'Sensibilité de la souris (%)',
        'Sensibilidad del ratón (%)',
        'Sensibilità del mouse (%)'),
    'Aiming sensitivity (% of mouse)': (
        'Zielempfindlichkeit (% der Maus)',
        'Sensibilité de visée (% de la souris)',
        'Sensibilidad al apuntar (% del ratón)',
        'Sensibilità di mira (% del mouse)'),
    'Mouse camera smoothing (%)': (
        'Kameraglättung der Maus (%)',
        'Lissage de la caméra à la souris (%)',
        'Suavizado de cámara con ratón (%)',
        'Smussamento della telecamera col mouse (%)'),
    "Smoothing: how much of the game's camera easing stays with mouse look (lower is more responsive). Aiming sensitivity applies over the shoulder and when shooting from cover.": (
        'Glättung: wie viel der Kameraverzögerung des Spiels bei Maussteuerung bleibt (weniger reagiert direkter). Die Zielempfindlichkeit gilt beim Zielen über die Schulter und beim Schießen aus der Deckung.',
        "Lissage : la part de l'amortissement de caméra du jeu conservée avec la souris (moins = plus réactif). La sensibilité de visée s'applique en visée par-dessus l'épaule et en tirant depuis un abri.",
        'Suavizado: cuánto del suavizado de cámara del juego se mantiene con el ratón (menos es más directo). La sensibilidad al apuntar se aplica al apuntar sobre el hombro y al disparar desde cobertura.',
        "Smussamento: quanta parte dell'ammorbidimento della telecamera del gioco resta con il mouse (meno è più reattivo). La sensibilità di mira vale mirando sopra la spalla e sparando dalla copertura."),
    'Open saves folder': (
        'Spielstand-Ordner öffnen',
        'Ouvrir le dossier des sauvegardes',
        'Abrir carpeta de partidas',
        'Apri la cartella dei salvataggi'),
    'Back up saves': (
        'Spielstände sichern',
        'Sauvegarder les parties',
        'Copia de seguridad de partidas',
        'Esegui backup dei salvataggi'),
    'Refresh': (
        'Aktualisieren',
        'Actualiser',
        'Actualizar',
        'Aggiorna'),
    'Save': (
        'Speichern',
        'Enregistrer',
        'Guardar',
        'Salva'),
    'Last saved': (
        'Zuletzt gespeichert',
        'Dernier enregistrement',
        'Guardada por última vez',
        'Ultimo salvataggio'),
    'Size': (
        'Größe',
        'Taille',
        'Tamaño',
        'Dimensione'),
    'Folder': (
        'Ordner',
        'Dossier',
        'Carpeta',
        'Cartella'),
    '{n} KB': (
        '{n} KB',
        '{n} Ko',
        '{n} KB',
        '{n} KB'),
    '{n} saved game. ': (
        '{n} Spielstand. ',
        '{n} sauvegarde. ',
        '{n} partida guardada. ',
        '{n} salvataggio. '),
    '{n} saved games. ': (
        '{n} Spielstände. ',
        '{n} sauvegardes. ',
        '{n} partidas guardadas. ',
        '{n} salvataggi. '),
    'No saved games yet. ': (
        'Noch keine Spielstände. ',
        "Aucune sauvegarde pour l'instant. ",
        'Aún no hay partidas guardadas. ',
        'Ancora nessun salvataggio. '),
    'Saves folder: {folder}': (
        'Spielstand-Ordner: {folder}',
        'Dossier des sauvegardes : {folder}',
        'Carpeta de partidas: {folder}',
        'Cartella dei salvataggi: {folder}'),
    'Double-click a save to open its folder.': (
        'Doppelklicke auf einen Spielstand, um seinen Ordner zu öffnen.',
        'Double-cliquez sur une sauvegarde pour ouvrir son dossier.',
        'Haz doble clic en una partida para abrir su carpeta.',
        'Fai doppio clic su un salvataggio per aprirne la cartella.'),
    '{got} of {total} unlocked    {score} of {max} G': (
        '{got} von {total} freigeschaltet    {score} von {max} G',
        '{got} sur {total} débloqués    {score} sur {max} G',
        '{got} de {total} desbloqueados    {score} de {max} G',
        '{got} di {total} sbloccati    {score} di {max} G'),
    'Unlocked {date}': (
        'Freigeschaltet am {date}',
        'Débloqué le {date}',
        'Desbloqueado el {date}',
        'Sbloccato il {date}'),
    'Locked': (
        'Gesperrt',
        'Verrouillé',
        'Bloqueado',
        'Bloccato'),
    'Start the game once (to the title screen) and its achievements appear here.': (
        'Starte das Spiel einmal (bis zum Titelbildschirm), dann erscheinen hier seine Erfolge.',
        "Lancez le jeu une fois (jusqu'à l'écran titre) et ses succès apparaîtront ici.",
        'Inicia el juego una vez (hasta la pantalla de título) y sus logros aparecerán aquí.',
        'Avvia il gioco una volta (fino alla schermata del titolo) e i suoi obiettivi appariranno qui.'),
    'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec': (
        'Jan. Feb. März Apr. Mai Juni Juli Aug. Sep. Okt. Nov. Dez.',
        'janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.',
        'ene. feb. mar. abr. may. jun. jul. ago. sept. oct. nov. dic.',
        'gen feb mar apr mag giu lug ago set ott nov dic'),
    '{n} G': (
        '{n} G',
        '{n} G',
        '{n} G',
        '{n} G'),
    "Couldn't read the achievements: {error}": (
        'Die Erfolge konnten nicht gelesen werden: {error}',
        'Impossible de lire les succès : {error}',
        'No se pudieron leer los logros: {error}',
        'Impossibile leggere gli obiettivi: {error}'),
    'Play': (
        'Spielen',
        'Jouer',
        'Jugar',
        'Gioca'),
    'Quit': (
        'Beenden',
        'Quitter',
        'Salir',
        'Esci'),
    'Defaults': (
        'Standardwerte',
        'Par défaut',
        'Predeterminado',
        'Predefiniti'),
    'Close launcher when the game starts': (
        'Launcher beim Spielstart schließen',
        'Fermer le lanceur au lancement du jeu',
        'Cerrar el lanzador al iniciar el juego',
        "Chiudi il launcher all'avvio del gioco"),
    'Experimental options may cause glitches. Set them back to default to restore the original game.': (
        'Experimentelle Optionen können Fehler verursachen. Setze sie auf Standard zurück, um das ursprüngliche Spiel wiederherzustellen.',
        'Les options expérimentales peuvent causer des problèmes. Remettez-les par défaut pour retrouver le jeu tel quel.',
        'Las opciones experimentales pueden causar fallos. Devuélvelas a sus valores predeterminados para recuperar el juego tal cual.',
        "Le opzioni sperimentali possono causare problemi. Riportale ai valori predefiniti per ripristinare il gioco così com'è."),
    'Settings saved.': (
        'Einstellungen gespeichert.',
        'Paramètres enregistrés.',
        'Ajustes guardados.',
        'Impostazioni salvate.'),
    'Started with {summary}.': (
        'Gestartet mit {summary}.',
        'Lancé avec {summary}.',
        'Iniciado con {summary}.',
        'Avviato con {summary}.'),
    'original game config': (
        'ursprüngliche Spielkonfiguration',
        'configuration standard du jeu',
        'configuración estándar del juego',
        'configurazione standard del gioco'),
    '{n} config change(s)': (
        '{n} Konfigurationsänderung(en)',
        '{n} modification(s) de configuration',
        '{n} cambio(s) de configuración',
        '{n} modifica/e alla configurazione'),
    'Checking for updates...': (
        'Suche nach Updates...',
        'Recherche de mises à jour...',
        'Buscando actualizaciones...',
        'Ricerca aggiornamenti...'),
    "Couldn't reach GitHub to check for updates.": (
        'GitHub war nicht erreichbar, um nach Updates zu suchen.',
        'Impossible de joindre GitHub pour rechercher des mises à jour.',
        'No se pudo conectar con GitHub para buscar actualizaciones.',
        'Impossibile raggiungere GitHub per cercare aggiornamenti.'),
    'Version {version} is out: "Download and update" above.': (
        'Version {version} ist erschienen: oben "Herunterladen und aktualisieren".',
        'La version {version} est disponible : « Télécharger et mettre à jour » ci-dessus.',
        'Ya está la versión {version}: "Descargar y actualizar" arriba.',
        'È uscita la versione {version}: "Scarica e aggiorna" qui sopra.'),
    'You have the latest version ({version}).': (
        'Du hast die neueste Version ({version}).',
        'Vous avez la dernière version ({version}).',
        'Tienes la versión más reciente ({version}).',
        "Hai l'ultima versione ({version})."),
    'Downloading {version}...': (
        'Lade {version} herunter...',
        'Téléchargement de la {version}...',
        'Descargando {version}...',
        'Download di {version}...'),
    'Download failed ({error}). Use "What\'s new" to download it yourself.': (
        'Download fehlgeschlagen ({error}). Lade es über "Was ist neu" selbst herunter.',
        'Échec du téléchargement ({error}). Utilisez « Nouveautés » pour le télécharger vous-même.',
        'La descarga falló ({error}). Usa "Novedades" para descargarlo tú mismo.',
        'Download non riuscito ({error}). Usa "Novità" per scaricarlo tu.'),
    'Downloaded {version} to {folder}.': (
        '{version} nach {folder} heruntergeladen.',
        '{version} téléchargée dans {folder}.',
        '{version} descargada en {folder}.',
        '{version} scaricata in {folder}.'),
    'On foot': (
        'Zu Fuß',
        'À pied',
        'A pie',
        'A piedi'),
    'Move': (
        'Bewegen',
        'Se déplacer',
        'Moverse',
        'Muoversi'),
    'Look around': (
        'Umsehen',
        'Regarder autour',
        'Mirar alrededor',
        'Guardarsi intorno'),
    'Left mouse': (
        'Linke Maustaste',
        'Clic gauche',
        'Botón izquierdo',
        'Tasto sinistro'),
    'Fire': (
        'Schießen',
        'Tirer',
        'Disparar',
        'Spara'),
    'Right mouse': (
        'Rechte Maustaste',
        'Clic droit',
        'Botón derecho',
        'Tasto destro'),
    'Aim; in cover with a gun, pop out': (
        'Zielen; in Deckung mit Waffe: hervorkommen',
        'Viser ; à couvert avec une arme, sortir',
        'Apuntar; a cubierto con un arma, asomarse',
        "Mira; in copertura con un'arma, sporgiti"),
    'Shift': (
        'Umschalt',
        'Maj',
        'Mayús',
        'Maiusc'),
    'Sprint': (
        'Sprinten',
        'Sprinter',
        'Esprintar',
        'Scatto'),
    'Ctrl': (
        'Strg',
        'Ctrl',
        'Ctrl',
        'Ctrl'),
    'Crouch': (
        'Ducken',
        "S'accroupir",
        'Agacharse',
        'Accovacciarsi'),
    'Space or Enter': (
        'Leertaste oder Eingabe',
        'Espace ou Entrée',
        'Espacio o Intro',
        'Spazio o Invio'),
    'Action: doors, climb, vault, cover; block': (
        'Aktion: Türen, klettern, springen, Deckung; blocken',
        'Action : portes, escalader, sauter, se mettre à couvert ; bloquer',
        'Acción: puertas, trepar, saltar, cobertura; bloquear',
        'Azione: porte, arrampicarsi, scavalcare, copertura; parata'),
    'F or Backspace': (
        'F oder Rücktaste',
        'F ou Retour arrière',
        'F o Retroceso',
        'F o Backspace'),
    'Takedown; skip cutscenes': (
        'Takedown; Zwischensequenzen überspringen',
        'Neutralisation ; passer les cinématiques',
        'Derribo; saltar escenas',
        'Atterramento; salta i filmati'),
    'E or R': (
        'E oder R',
        'E ou R',
        'E o R',
        'E o R'),
    'Reload': (
        'Nachladen',
        'Recharger',
        'Recargar',
        'Ricarica'),
    'Bourne Instinct': (
        'Bourne-Instinkt',
        'Instinct de Bourne',
        'Instinto Bourne',
        'Istinto di Bourne'),
    'Draw / holster the gun': (
        'Waffe ziehen / wegstecken',
        "Dégainer / ranger l'arme",
        'Sacar / guardar el arma',
        "Estrai / riponi l'arma"),
    'Middle mouse': (
        'Mittlere Maustaste',
        'Clic du milieu',
        'Botón central',
        'Tasto centrale'),
    'Recentre the camera; switch shoulder when aiming': (
        'Kamera zentrieren; beim Zielen Schulter wechseln',
        "Recentrer la caméra ; changer d'épaule en visant",
        'Recentrar la cámara; cambiar de hombro al apuntar',
        'Ricentra la telecamera; cambia spalla mirando'),
    'D-pad up / down / left / right': (
        'Steuerkreuz hoch / runter / links / rechts',
        'Croix directionnelle haut / bas / gauche / droite',
        'Cruceta arriba / abajo / izquierda / derecha',
        'Croce direzionale su / giù / sinistra / destra'),
    'Esc': (
        'Esc',
        'Échap',
        'Esc',
        'Esc'),
    'Pause': (
        'Pause',
        'Pause',
        'Pausa',
        'Pausa'),
    'Tab': (
        'Tab',
        'Tab',
        'Tab',
        'Tab'),
    'Back': (
        'Zurück',
        'Retour',
        'Atrás',
        'Indietro'),
    'Fights': (
        'Kämpfe',
        'Combats',
        'Peleas',
        'Combattimenti'),
    'Light attack': (
        'Leichter Angriff',
        'Attaque légère',
        'Ataque ligero',
        'Attacco leggero'),
    'Heavy attack': (
        'Schwerer Angriff',
        'Attaque lourde',
        'Ataque fuerte',
        'Attacco pesante'),
    'Space': (
        'Leertaste',
        'Espace',
        'Espacio',
        'Spazio'),
    'Block': (
        'Blocken',
        'Bloquer',
        'Bloquear',
        'Parata'),
    'Takedown, once a tier of the adrenaline meter is full': (
        'Takedown, sobald eine Stufe der Adrenalinanzeige voll ist',
        "Neutralisation, dès qu'un niveau de la jauge d'adrénaline est plein",
        'Derribo, cuando un nivel del medidor de adrenalina está lleno',
        "Atterramento, quando un livello dell'indicatore di adrenalina è pieno"),
    "Quick-time events: the button's place on the diamond": (
        'Quick-Time-Events: Position der Taste auf der Raute',
        'Actions contextuelles : position du bouton sur le losange',
        'Eventos rápidos: posición del botón en el rombo',
        'Quick time event: posizione del tasto sul rombo'),
    'Top (Y)': (
        'Oben (Y)',
        'Haut (Y)',
        'Arriba (Y)',
        'Sopra (Y)'),
    'Left (X)': (
        'Links (X)',
        'Gauche (X)',
        'Izquierda (X)',
        'Sinistra (X)'),
    'Bottom (A)': (
        'Unten (A)',
        'Bas (A)',
        'Abajo (A)',
        'Sotto (A)'),
    'Right (B)': (
        'Rechts (B)',
        'Droite (B)',
        'Derecha (B)',
        'Destra (B)'),
    'Menus': (
        'Menüs',
        'Menus',
        'Menús',
        'Menu'),
    'Enter or Space': (
        'Eingabe oder Leertaste',
        'Entrée ou Espace',
        'Intro o Espacio',
        'Invio o Spazio'),
    'Accept; start on the title screen': (
        'Bestätigen; auf dem Titelbildschirm starten',
        "Valider ; démarrer sur l'écran titre",
        'Aceptar; empezar en la pantalla de título',
        'Conferma; avvia nella schermata del titolo'),
    'Backspace or F': (
        'Rücktaste oder F',
        'Retour arrière ou F',
        'Retroceso o F',
        'Backspace o F'),
    'W / S or arrow keys': (
        'W / S oder Pfeiltasten',
        'W / S ou flèches',
        'W / S o flechas',
        'W / S o frecce'),
    'Move up and down': (
        'Hoch und runter bewegen',
        'Monter et descendre',
        'Mover arriba y abajo',
        'Muovi su e giù'),
    'The layout is fixed: the prompts and the key images in the game are drawn for it.': (
        'Die Belegung ist fest: Die Hinweise und Tastenbilder im Spiel sind dafür gezeichnet.',
        'La disposition est fixe : les indications et les images de touches du jeu sont dessinées pour elle.',
        'La distribución es fija: los avisos y las imágenes de teclas del juego están hechos para ella.',
        'La disposizione è fissa: i suggerimenti e le immagini dei tasti nel gioco sono disegnati per essa.'),
    'Close': (
        'Schließen',
        'Fermer',
        'Cerrar',
        'Chiudi'),
    'Full page with notes': (
        'Ganze Seite mit Hinweisen',
        'Page complète avec notes',
        'Página completa con notas',
        'Pagina completa con note'),
    'Update': (
        'Update',
        'Mise à jour',
        'Actualización',
        'Aggiornamento'),
    'Crash report': (
        'Absturzbericht',
        'Rapport de plantage',
        'Informe de error',
        'Rapporto di arresto anomalo'),
    'Locate': (
        'Suchen',
        'Localiser',
        'Localizar',
        'Individua'),
    'Install running': (
        'Installation läuft',
        'Installation en cours',
        'Instalación en curso',
        'Installazione in corso'),
    '{version} is downloaded.\n\nStart it now? This launcher closes, and the new one asks you to reinstall the game (pick your disc image) so the game is rebuilt with the update.': (
        '{version} ist heruntergeladen.\n\nJetzt starten? Dieser Launcher wird geschlossen, und der neue bittet dich, das Spiel neu zu installieren (wähle dein Disc-Abbild), damit es mit dem Update neu erstellt wird.',
        'La {version} est téléchargée.\n\nLa lancer maintenant ? Ce lanceur se ferme, et le nouveau vous demande de réinstaller le jeu (choisissez votre image disque) pour le recompiler avec la mise à jour.',
        'La {version} está descargada.\n\n¿Iniciarla ahora? Este lanzador se cierra y el nuevo te pedirá reinstalar el juego (elige tu imagen de disco) para recompilarlo con la actualización.',
        "La {version} è stata scaricata.\n\nAvviarla ora? Questo launcher si chiude e il nuovo ti chiederà di reinstallare il gioco (scegli la tua immagine disco) per ricompilarlo con l'aggiornamento."),
    "Couldn't start {file}: {error}": (
        '{file} konnte nicht gestartet werden: {error}',
        'Impossible de lancer {file} : {error}',
        'No se pudo iniciar {file}: {error}',
        'Impossibile avviare {file}: {error}'),
    "Couldn't open {folder}: {error}": (
        '{folder} konnte nicht geöffnet werden: {error}',
        "Impossible d'ouvrir {folder} : {error}",
        'No se pudo abrir {folder}: {error}',
        'Impossibile aprire {folder}: {error}'),
    "Couldn't back up the saves: {error}": (
        'Die Spielstände konnten nicht gesichert werden: {error}',
        'Impossible de sauvegarder les parties : {error}',
        'No se pudo hacer la copia de seguridad de las partidas: {error}',
        'Impossibile eseguire il backup dei salvataggi: {error}'),
    'Saved {file} to {folder}.\n\nTo restore it, close the game and unzip it into {saves folder}, replacing the files there.': (
        '{file} wurde in {folder} gespeichert.\n\nZum Wiederherstellen schließe das Spiel und entpacke die Datei nach {saves folder}, wobei die vorhandenen Dateien ersetzt werden.',
        '{file} enregistré dans {folder}.\n\nPour le restaurer, fermez le jeu et décompressez-le dans {saves folder} en remplaçant les fichiers existants.',
        '{file} guardado en {folder}.\n\nPara restaurarlo, cierra el juego y descomprímelo en {saves folder}, reemplazando los archivos que haya.',
        '{file} salvato in {folder}.\n\nPer ripristinarlo, chiudi il gioco ed estrailo in {saves folder}, sostituendo i file presenti.'),
    "Couldn't open the folder: {error}": (
        'Der Ordner konnte nicht geöffnet werden: {error}',
        "Impossible d'ouvrir le dossier : {error}",
        'No se pudo abrir la carpeta: {error}',
        'Impossibile aprire la cartella: {error}'),
    "Couldn't save the report: {error}": (
        'Der Bericht konnte nicht gespeichert werden: {error}',
        "Impossible d'enregistrer le rapport : {error}",
        'No se pudo guardar el informe: {error}',
        'Impossibile salvare il rapporto: {error}'),
    'Saved {file} to {folder}.\n\nAttach it when you report a problem. It contains the game log, your launcher settings and any crash dump (no game files).': (
        '{file} wurde in {folder} gespeichert.\n\nHänge die Datei an, wenn du ein Problem meldest. Sie enthält das Spiel-Log, deine Launcher-Einstellungen und ggf. einen Absturz-Dump (keine Spieldateien).',
        '{file} enregistré dans {folder}.\n\nJoignez-le quand vous signalez un problème. Il contient le journal du jeu, vos paramètres du lanceur et un éventuel vidage de plantage (aucun fichier du jeu).',
        '{file} guardado en {folder}.\n\nAdjúntalo cuando informes de un problema. Contiene el registro del juego, tus ajustes del lanzador y cualquier volcado de error (ningún archivo del juego).',
        '{file} salvato in {folder}.\n\nAllegalo quando segnali un problema. Contiene il log del gioco, le impostazioni del launcher ed eventuali dump di arresto anomalo (nessun file del gioco).'),
    'Save your changed settings before quitting?': (
        'Geänderte Einstellungen vor dem Beenden speichern?',
        'Enregistrer les paramètres modifiés avant de quitter ?',
        '¿Guardar los ajustes cambiados antes de salir?',
        'Salvare le impostazioni modificate prima di uscire?'),
    "The game hasn't been rebuilt for {version} yet, so this version's changes aren't in it, and its new settings may not work.\n\nPlay anyway? (Reinstall now to rebuild it.)": (
        'Das Spiel wurde noch nicht für {version} neu erstellt, daher fehlen die Änderungen dieser Version und neue Einstellungen funktionieren eventuell nicht.\n\nTrotzdem spielen? (Installiere jetzt neu, um es neu zu erstellen.)',
        "Le jeu n'a pas encore été recompilé pour la {version} : les changements de cette version n'y sont pas, et ses nouveaux paramètres risquent de ne pas fonctionner.\n\nJouer quand même ? (Réinstallez maintenant pour le recompiler.)",
        'El juego aún no se ha recompilado para la {version}, así que los cambios de esta versión no están y sus nuevos ajustes pueden no funcionar.\n\n¿Jugar de todos modos? (Reinstala ahora para recompilarlo.)',
        'Il gioco non è ancora stato ricompilato per la {version}, quindi le modifiche di questa versione mancano e le nuove impostazioni potrebbero non funzionare.\n\nGiocare comunque? (Reinstalla ora per ricompilarlo.)'),
    "Couldn't update the game's config files. Is the game already running?": (
        'Die Konfigurationsdateien des Spiels konnten nicht aktualisiert werden. Läuft das Spiel bereits?',
        'Impossible de mettre à jour les fichiers de configuration du jeu. Le jeu est-il déjà lancé ?',
        'No se pudieron actualizar los archivos de configuración del juego. ¿Ya está abierto el juego?',
        'Impossibile aggiornare i file di configurazione del gioco. Il gioco è già in esecuzione?'),
    "Couldn't apply the config settings ({error}).\n\nStart the game with its original config instead?": (
        'Die Konfigurationseinstellungen konnten nicht angewendet werden ({error}).\n\nDas Spiel stattdessen mit seiner ursprünglichen Konfiguration starten?',
        "Impossible d'appliquer les paramètres de configuration ({error}).\n\nLancer le jeu avec sa configuration standard à la place ?",
        'No se pudieron aplicar los ajustes de configuración ({error}).\n\n¿Iniciar el juego con su configuración estándar?',
        'Impossibile applicare le impostazioni di configurazione ({error}).\n\nAvviare il gioco con la configurazione standard?'),
    "Couldn't change the intro movies ({error}). Starting anyway.": (
        'Die Intro-Videos konnten nicht geändert werden ({error}). Starte trotzdem.',
        "Impossible de modifier les vidéos d'introduction ({error}). Lancement quand même.",
        'No se pudieron cambiar los vídeos de introducción ({error}). Se inicia de todos modos.',
        'Impossibile modificare i video introduttivi ({error}). Avvio comunque.'),
    "The native renderer isn't installed (this build's SDK wasn't made with it). Starting with Xenos instead.": (
        'Der native Renderer ist nicht installiert (das SDK dieses Builds enthält ihn nicht). Starte stattdessen mit Xenos.',
        "Le moteur de rendu natif n'est pas installé (le SDK de cette version ne l'inclut pas). Lancement avec Xenos à la place.",
        'El renderizador nativo no está instalado (el SDK de esta compilación no lo incluye). Se inicia con Xenos.',
        "Il renderer nativo non è installato (l'SDK di questa build non lo include). Avvio con Xenos."),
    "Couldn't start the game: {error}": (
        'Das Spiel konnte nicht gestartet werden: {error}',
        'Impossible de lancer le jeu : {error}',
        'No se pudo iniciar el juego: {error}',
        'Impossibile avviare il gioco: {error}'),
    "That folder doesn't contain default.xex.": (
        'Dieser Ordner enthält keine default.xex.',
        'Ce dossier ne contient pas default.xex.',
        'Esa carpeta no contiene default.xex.',
        'Quella cartella non contiene default.xex.'),
    'An install is still running. Quit anyway?\nRunning the launcher again will pick up where it left off.': (
        'Eine Installation läuft noch. Trotzdem beenden?\nWenn du den Launcher erneut startest, macht er dort weiter, wo er aufgehört hat.',
        "Une installation est encore en cours. Quitter quand même ?\nRelancer le lanceur reprendra là où il s'est arrêté.",
        'Todavía hay una instalación en curso. ¿Salir de todos modos?\nAl volver a abrir el lanzador, continuará donde se quedó.',
        "C'è ancora un'installazione in corso. Uscire comunque?\nRiaprendo il launcher, riprenderà da dove si era fermato."),
    'Already installed? Locate tbc.exe...': (
        'Bereits installiert? tbc.exe suchen...',
        'Déjà installé ? Localiser tbc.exe...',
        '¿Ya instalado? Localizar tbc.exe...',
        'Già installato? Individua tbc.exe...'),
    'Locate tbc.exe': (
        'tbc.exe suchen',
        'Localiser tbc.exe',
        'Localizar tbc.exe',
        'Individua tbc.exe'),
    'Programs': (
        'Programme',
        'Programmes',
        'Programas',
        'Programmi'),
    'Choose the extracted game folder (the one with default.xex)': (
        'Wähle den entpackten Spielordner (den mit default.xex)',
        'Choisissez le dossier du jeu extrait (celui avec default.xex)',
        'Elige la carpeta del juego extraída (la que tiene default.xex)',
        'Scegli la cartella del gioco estratta (quella con default.xex)'),
    'The Bourne Conspiracy - Install & Play': (
        'The Bourne Conspiracy - Installieren & Spielen',
        'The Bourne Conspiracy - Installer et jouer',
        'The Bourne Conspiracy - Instalar y jugar',
        'The Bourne Conspiracy - Installa e gioca'),
    'Your disc. One installer. Ready to play.': (
        'Deine Disc. Ein Installer. Bereit zum Spielen.',
        'Votre disque. Un installateur. Prêt à jouer.',
        'Tu disco. Un instalador. Listo para jugar.',
        'Il tuo disco. Un installer. Pronto per giocare.'),
    '1  Choose your game disc image': (
        '1  Wähle dein Disc-Abbild des Spiels',
        "1  Choisissez l'image disque du jeu",
        '1  Elige la imagen de disco del juego',
        "1  Scegli l'immagine disco del gioco"),
    'Choose ISO...': (
        'ISO wählen...',
        "Choisir l'ISO...",
        'Elegir ISO...',
        'Scegli ISO...'),
    '2  Install location': (
        '2  Installationsort',
        "2  Emplacement d'installation",
        '2  Ubicación de instalación',
        '2  Percorso di installazione'),
    'Change...': (
        'Ändern...',
        'Modifier...',
        'Cambiar...',
        'Cambia...'),
    'The installer reads your ISO and builds the game on this PC. First setup may download several GB and take a while. Windows may ask for administrator permission.': (
        'Der Installer liest deine ISO und erstellt das Spiel auf diesem PC. Die erste Einrichtung lädt eventuell mehrere GB herunter und dauert eine Weile. Windows fragt eventuell nach Administratorrechten.',
        "L'installateur lit votre ISO et compile le jeu sur ce PC. La première installation peut télécharger plusieurs Go et prendre un moment. Windows peut demander l'autorisation d'administrateur.",
        'El instalador lee tu ISO y compila el juego en este PC. La primera instalación puede descargar varios GB y tardar un rato. Windows puede pedir permiso de administrador.',
        "L'installer legge la tua ISO e compila il gioco su questo PC. La prima installazione può scaricare diversi GB e richiedere un po' di tempo. Windows potrebbe chiedere l'autorizzazione di amministratore."),
    'Allow required components to be downloaded and installed (Visual Studio Build Tools, ReXGlue SDK)': (
        'Herunterladen und Installieren benötigter Komponenten erlauben (Visual Studio Build Tools, ReXGlue SDK)',
        "Autoriser le téléchargement et l'installation des composants nécessaires (Visual Studio Build Tools, ReXGlue SDK)",
        'Permitir descargar e instalar los componentes necesarios (Visual Studio Build Tools, ReXGlue SDK)',
        "Consenti il download e l'installazione dei componenti necessari (Visual Studio Build Tools, ReXGlue SDK)"),
    'Choose your ISO, then click Install.': (
        'Wähle deine ISO und klicke dann auf Installieren.',
        'Choisissez votre ISO, puis cliquez sur Installer.',
        'Elige tu ISO y luego haz clic en Instalar.',
        'Scegli la tua ISO, poi fai clic su Installa.'),
    '+ Installation details': (
        '+ Installationsdetails',
        "+ Détails de l'installation",
        '+ Detalles de la instalación',
        "+ Dettagli dell'installazione"),
    '- Installation details': (
        '- Installationsdetails',
        "- Détails de l'installation",
        '- Detalles de la instalación',
        "- Dettagli dell'installazione"),
    'Install': (
        'Installieren',
        'Installer',
        'Instalar',
        'Installa'),
    'Installing...': (
        'Installiere...',
        'Installation...',
        'Instalando...',
        'Installazione...'),
    'Continue': (
        'Weiter',
        'Continuer',
        'Continuar',
        'Continua'),
    'Open log': (
        'Log öffnen',
        'Ouvrir le journal',
        'Abrir registro',
        'Apri il log'),
    'Choose your game disc image': (
        'Wähle dein Disc-Abbild des Spiels',
        "Choisissez l'image disque du jeu",
        'Elige la imagen de disco del juego',
        "Scegli l'immagine disco del gioco"),
    'Disc images': (
        'Disc-Abbilder',
        'Images disque',
        'Imágenes de disco',
        'Immagini disco'),
    'All files': (
        'Alle Dateien',
        'Tous les fichiers',
        'Todos los archivos',
        'Tutti i file'),
    'Choose install location': (
        'Installationsort wählen',
        "Choisir l'emplacement d'installation",
        'Elegir ubicación de instalación',
        'Scegli il percorso di installazione'),
    'Log': (
        'Log',
        'Journal',
        'Registro',
        'Log'),
    "There's no install log yet.": (
        'Es gibt noch kein Installations-Log.',
        "Il n'y a pas encore de journal d'installation.",
        'Todavía no hay registro de instalación.',
        "Non c'è ancora un log di installazione."),
    'Choose ISO': (
        'ISO wählen',
        "Choisir l'ISO",
        'Elegir ISO',
        'Scegli ISO'),
    "Choose your game's .iso file first.": (
        'Wähle zuerst die .iso-Datei deines Spiels.',
        "Choisissez d'abord le fichier .iso de votre jeu.",
        'Elige primero el archivo .iso de tu juego.',
        'Scegli prima il file .iso del gioco.'),
    'Install location': (
        'Installationsort',
        "Emplacement d'installation",
        'Ubicación de instalación',
        'Percorso di installazione'),
    'Please choose an install location without these characters: {characters}\n\nThe build tools treat them as special characters and the build fails.\nFor example: {folder}': (
        'Bitte wähle einen Installationsort ohne diese Zeichen: {characters}\n\nDie Build-Tools behandeln sie als Sonderzeichen und der Build schlägt fehl.\nZum Beispiel: {folder}',
        "Choisissez un emplacement d'installation sans ces caractères : {characters}\n\nLes outils de compilation les traitent comme des caractères spéciaux et la compilation échoue.\nPar exemple : {folder}",
        'Elige una ubicación de instalación sin estos caracteres: {characters}\n\nLas herramientas de compilación los tratan como caracteres especiales y la compilación falla.\nPor ejemplo: {folder}',
        'Scegli un percorso di installazione senza questi caratteri: {characters}\n\nGli strumenti di compilazione li trattano come caratteri speciali e la compilazione non riesce.\nAd esempio: {folder}'),
    'non-English letters': (
        'nicht-englische Buchstaben',
        'lettres non anglaises',
        'letras que no son del inglés',
        'lettere non inglesi'),
    'Installed! A desktop shortcut was created.': (
        'Installiert! Eine Desktop-Verknüpfung wurde erstellt.',
        'Installé ! Un raccourci a été créé sur le bureau.',
        '¡Instalado! Se ha creado un acceso directo en el escritorio.',
        'Installato! È stato creato un collegamento sul desktop.'),
    'Install stopped. See the message, or click "Open log".': (
        'Installation abgebrochen. Siehe die Meldung oder klicke auf "Log öffnen".',
        'Installation arrêtée. Lisez le message ou cliquez sur « Ouvrir le journal ».',
        'Instalación detenida. Lee el mensaje o haz clic en "Abrir registro".',
        'Installazione interrotta. Leggi il messaggio o fai clic su "Apri il log".'),
    'Install stopped': (
        'Installation abgebrochen',
        'Installation arrêtée',
        'Instalación detenida',
        'Installazione interrotta'),
    'Checking game files...': (
        'Prüfe Spieldateien...',
        'Vérification des fichiers du jeu...',
        'Comprobando los archivos del juego...',
        'Verifica dei file di gioco...'),
    'Reading your disc image...': (
        'Lese dein Disc-Abbild...',
        'Lecture de votre image disque...',
        'Leyendo tu imagen de disco...',
        "Lettura dell'immagine disco..."),
    'Extracting game files...': (
        'Entpacke Spieldateien...',
        'Extraction des fichiers du jeu...',
        'Extrayendo los archivos del juego...',
        'Estrazione dei file di gioco...'),
    'Extracting game files... {percent}%': (
        'Entpacke Spieldateien... {percent} %',
        'Extraction des fichiers du jeu... {percent} %',
        'Extrayendo los archivos del juego... {percent} %',
        'Estrazione dei file di gioco... {percent}%'),
    'Looking for C++ build tools...': (
        'Suche C++-Build-Tools...',
        'Recherche des outils de compilation C++...',
        'Buscando las herramientas de compilación de C++...',
        'Ricerca degli strumenti di compilazione C++...'),
    'Downloading Visual Studio Build Tools installer...': (
        'Lade den Installer der Visual Studio Build Tools herunter...',
        "Téléchargement du programme d'installation de Visual Studio Build Tools...",
        'Descargando el instalador de Visual Studio Build Tools...',
        'Download del programma di installazione di Visual Studio Build Tools...'),
    'Installing Visual Studio Build Tools (several GB, this can take 10-30 minutes)...': (
        'Installiere Visual Studio Build Tools (mehrere GB, kann 10-30 Minuten dauern)...',
        'Installation de Visual Studio Build Tools (plusieurs Go, cela peut prendre 10 à 30 minutes)...',
        'Instalando Visual Studio Build Tools (varios GB, puede tardar de 10 a 30 minutos)...',
        'Installazione di Visual Studio Build Tools (diversi GB, può richiedere 10-30 minuti)...'),
    'Unpacking the ReXGlue SDK...': (
        'Entpacke das ReXGlue SDK...',
        'Décompression du SDK ReXGlue...',
        'Descomprimiendo el SDK de ReXGlue...',
        "Estrazione dell'SDK ReXGlue..."),
    'Downloading ReXGlue SDK {version}...': (
        'Lade ReXGlue SDK {version} herunter...',
        'Téléchargement du SDK ReXGlue {version}...',
        'Descargando el SDK de ReXGlue {version}...',
        "Download dell'SDK ReXGlue {version}..."),
    'Preparing project files...': (
        'Bereite Projektdateien vor...',
        'Préparation des fichiers du projet...',
        'Preparando los archivos del proyecto...',
        'Preparazione dei file del progetto...'),
    "Recompiling the game code (a few minutes, the bar won't move much)...": (
        'Kompiliere den Spielcode neu (einige Minuten, der Balken bewegt sich kaum)...',
        'Recompilation du code du jeu (quelques minutes, la barre bougera peu)...',
        'Recompilando el código del juego (unos minutos, la barra apenas se moverá)...',
        'Ricompilazione del codice del gioco (qualche minuto, la barra si muoverà poco)...'),
    'Configuring the build...': (
        'Konfiguriere den Build...',
        'Configuration de la compilation...',
        'Configurando la compilación...',
        'Configurazione della compilazione...'),
    'Building the game (compiling: this takes a while)...': (
        'Erstelle das Spiel (Kompilieren, das dauert eine Weile)...',
        'Compilation du jeu (cela prend un moment)...',
        'Compilando el juego (esto tarda un rato)...',
        "Compilazione del gioco (richiede un po' di tempo)..."),
    'Building the game... {percent}%': (
        'Erstelle das Spiel... {percent} %',
        'Compilation du jeu... {percent} %',
        'Compilando el juego... {percent} %',
        'Compilazione del gioco... {percent}%'),
    "This doesn't look like an Xbox 360 disc image.\nChoose the .iso file you made from your game disc.": (
        'Das sieht nicht nach einem Xbox-360-Disc-Abbild aus.\nWähle die .iso-Datei, die du von deiner Spiel-Disc erstellt hast.',
        'Cela ne ressemble pas à une image disque Xbox 360.\nChoisissez le fichier .iso créé à partir de votre disque de jeu.',
        'Esto no parece una imagen de disco de Xbox 360.\nElige el archivo .iso que creaste a partir del disco del juego.',
        "Questa non sembra un'immagine disco Xbox 360.\nScegli il file .iso creato dal disco del gioco."),
    'The disc image ends early while reading {file}.\nIt may be incomplete or damaged.': (
        'Das Disc-Abbild endet vorzeitig beim Lesen von {file}.\nEs ist eventuell unvollständig oder beschädigt.',
        "L'image disque se termine prématurément lors de la lecture de {file}.\nElle est peut-être incomplète ou endommagée.",
        'La imagen de disco termina antes de tiempo al leer {file}.\nPuede estar incompleta o dañada.',
        "L'immagine disco termina prima del previsto durante la lettura di {file}.\nPotrebbe essere incompleta o danneggiata."),
    "default.xex on this disc isn't a valid Xbox 360 executable.": (
        'default.xex auf dieser Disc ist keine gültige Xbox-360-Programmdatei.',
        "default.xex sur ce disque n'est pas un exécutable Xbox 360 valide.",
        'default.xex en este disco no es un ejecutable de Xbox 360 válido.',
        'default.xex su questo disco non è un eseguibile Xbox 360 valido.'),
    "Couldn't read the title ID from default.xex.": (
        'Die Titel-ID konnte nicht aus default.xex gelesen werden.',
        "Impossible de lire l'ID du titre dans default.xex.",
        'No se pudo leer el ID del título de default.xex.',
        "Impossibile leggere l'ID del titolo da default.xex."),
    "Couldn't find the ReXGlue SDK {version} for Windows on GitHub.": (
        'ReXGlue SDK {version} für Windows wurde auf GitHub nicht gefunden.',
        'Impossible de trouver le SDK ReXGlue {version} pour Windows sur GitHub.',
        'No se encontró el SDK de ReXGlue {version} para Windows en GitHub.',
        "Impossibile trovare l'SDK ReXGlue {version} per Windows su GitHub."),
    'A build step failed. Click "Open log" for details.\n\nLast output:\n{output}': (
        'Ein Build-Schritt ist fehlgeschlagen. Klicke auf "Log öffnen" für Details.\n\nLetzte Ausgabe:\n{output}',
        'Une étape de compilation a échoué. Cliquez sur « Ouvrir le journal » pour les détails.\n\nDernière sortie :\n{output}',
        'Falló un paso de la compilación. Haz clic en "Abrir registro" para ver los detalles.\n\nÚltima salida:\n{output}',
        'Un passaggio della compilazione non è riuscito. Fai clic su "Apri il log" per i dettagli.\n\nUltimo output:\n{output}'),
    'Not enough free space. The install needs about {needed} GB, and the chosen drive has {free} GB free.': (
        'Nicht genug freier Speicher. Die Installation braucht etwa {needed} GB, auf dem gewählten Laufwerk sind {free} GB frei.',
        "Espace libre insuffisant. L'installation nécessite environ {needed} Go, et le lecteur choisi a {free} Go libres.",
        'No hay suficiente espacio libre. La instalación necesita unos {needed} GB y la unidad elegida tiene {free} GB libres.',
        "Spazio libero insufficiente. L'installazione richiede circa {needed} GB e l'unità scelta ha {free} GB liberi."),
    "Some game files couldn't be extracted from the disc image:\n{files}\nThe image may be incomplete or damaged.": (
        'Einige Spieldateien konnten nicht aus dem Disc-Abbild entpackt werden:\n{files}\nDas Abbild ist eventuell unvollständig oder beschädigt.',
        "Certains fichiers du jeu n'ont pas pu être extraits de l'image disque :\n{files}\nL'image est peut-être incomplète ou endommagée.",
        'No se pudieron extraer algunos archivos del juego de la imagen de disco:\n{files}\nLa imagen puede estar incompleta o dañada.',
        "Alcuni file di gioco non sono stati estratti dall'immagine disco:\n{files}\nL'immagine potrebbe essere incompleta o danneggiata."),
    'This disc image has no default.xex. Is it an Xbox 360 game disc?': (
        'Dieses Disc-Abbild enthält keine default.xex. Ist es eine Xbox-360-Spiel-Disc?',
        "Cette image disque ne contient pas default.xex. S'agit-il d'un disque de jeu Xbox 360 ?",
        'Esta imagen de disco no tiene default.xex. ¿Es un disco de juego de Xbox 360?',
        'Questa immagine disco non contiene default.xex. È un disco di gioco Xbox 360?'),
    'This disc image is a different game (title ID {id}).\nThis installer needs The Bourne Conspiracy (title ID 565507D4).': (
        'Dieses Disc-Abbild ist ein anderes Spiel (Titel-ID {id}).\nDieser Installer braucht The Bourne Conspiracy (Titel-ID 565507D4).',
        'Cette image disque est un autre jeu (ID du titre {id}).\nCet installateur nécessite The Bourne Conspiracy (ID du titre 565507D4).',
        'Esta imagen de disco es de otro juego (ID del título {id}).\nEste instalador necesita The Bourne Conspiracy (ID del título 565507D4).',
        'Questa immagine disco è di un altro gioco (ID titolo {id}).\nQuesto installer richiede The Bourne Conspiracy (ID titolo 565507D4).'),
    'The C++ build tools (Visual Studio Build Tools with Clang) aren\'t installed.\nTick "Allow required components to be downloaded and installed" and try again.': (
        'Die C++-Build-Tools (Visual Studio Build Tools mit Clang) sind nicht installiert.\nSetze den Haken bei "Herunterladen und Installieren benötigter Komponenten erlauben" und versuche es erneut.',
        "Les outils de compilation C++ (Visual Studio Build Tools avec Clang) ne sont pas installés.\nCochez « Autoriser le téléchargement et l'installation des composants nécessaires » et réessayez.",
        'Las herramientas de compilación de C++ (Visual Studio Build Tools con Clang) no están instaladas.\nMarca "Permitir descargar e instalar los componentes necesarios" y vuelve a intentarlo.',
        'Gli strumenti di compilazione C++ (Visual Studio Build Tools con Clang) non sono installati.\nSeleziona "Consenti il download e l\'installazione dei componenti necessari" e riprova.'),
    'Installing Visual Studio Build Tools failed or was cancelled (code {code}).': (
        'Die Installation der Visual Studio Build Tools ist fehlgeschlagen oder wurde abgebrochen (Code {code}).',
        "L'installation de Visual Studio Build Tools a échoué ou a été annulée (code {code}).",
        'La instalación de Visual Studio Build Tools falló o se canceló (código {code}).',
        "L'installazione di Visual Studio Build Tools non è riuscita o è stata annullata (codice {code})."),
    "Build Tools finished installing but couldn't be found. Restart your PC and run the installer again.": (
        'Die Build Tools wurden installiert, aber nicht gefunden. Starte deinen PC neu und führe den Installer erneut aus.',
        "Build Tools s'est installé mais reste introuvable. Redémarrez votre PC et relancez l'installateur.",
        'Build Tools se instaló pero no se encuentra. Reinicia el PC y vuelve a ejecutar el instalador.',
        "Build Tools è stato installato ma non viene trovato. Riavvia il PC ed esegui di nuovo l'installer."),
    "The bundled ReXGlue SDK doesn't have the expected layout.": (
        'Das mitgelieferte ReXGlue SDK hat nicht den erwarteten Aufbau.',
        "Le SDK ReXGlue fourni n'a pas la structure attendue.",
        'El SDK de ReXGlue incluido no tiene la estructura esperada.',
        "L'SDK ReXGlue incluso non ha la struttura prevista."),
    'The ReXGlue SDK needs to be downloaded.\nTick "Allow required components to be downloaded and installed" and try again.': (
        'Das ReXGlue SDK muss heruntergeladen werden.\nSetze den Haken bei "Herunterladen und Installieren benötigter Komponenten erlauben" und versuche es erneut.',
        "Le SDK ReXGlue doit être téléchargé.\nCochez « Autoriser le téléchargement et l'installation des composants nécessaires » et réessayez.",
        'Hay que descargar el SDK de ReXGlue.\nMarca "Permitir descargar e instalar los componentes necesarios" y vuelve a intentarlo.',
        'L\'SDK ReXGlue deve essere scaricato.\nSeleziona "Consenti il download e l\'installazione dei componenti necessari" e riprova.'),
    "The downloaded ReXGlue SDK doesn't have the expected layout.": (
        'Das heruntergeladene ReXGlue SDK hat nicht den erwarteten Aufbau.',
        "Le SDK ReXGlue téléchargé n'a pas la structure attendue.",
        'El SDK de ReXGlue descargado no tiene la estructura esperada.',
        "L'SDK ReXGlue scaricato non ha la struttura prevista."),
    'Installer is missing its project files (payload). Re-download the installer.': (
        'Dem Installer fehlen seine Projektdateien (Payload). Lade den Installer erneut herunter.',
        "Il manque à l'installateur ses fichiers de projet (payload). Retéléchargez l'installateur.",
        'Al instalador le faltan sus archivos de proyecto (payload). Vuelve a descargar el instalador.',
        "Mancano i file di progetto dell'installer (payload). Scarica di nuovo l'installer."),
    'The ReXGlue SDK is missing bin\\rexglue.exe.': (
        'Dem ReXGlue SDK fehlt bin\\rexglue.exe.',
        'Le SDK ReXGlue ne contient pas bin\\rexglue.exe.',
        'Al SDK de ReXGlue le falta bin\\rexglue.exe.',
        "Nell'SDK ReXGlue manca bin\\rexglue.exe."),
    'Code generation finished but produced no sources. Click "Open log" for details.': (
        'Die Codegenerierung ist fertig, hat aber keine Quellen erzeugt. Klicke auf "Log öffnen" für Details.',
        "La génération de code est terminée mais n'a produit aucune source. Cliquez sur « Ouvrir le journal » pour les détails.",
        'La generación de código terminó pero no produjo fuentes. Haz clic en "Abrir registro" para ver los detalles.',
        'La generazione del codice è terminata ma non ha prodotto sorgenti. Fai clic su "Apri il log" per i dettagli.'),
    'The build finished but tbc.exe wasn\'t produced. Click "Open log" for details.': (
        'Der Build ist fertig, aber tbc.exe wurde nicht erzeugt. Klicke auf "Log öffnen" für Details.',
        "La compilation est terminée mais tbc.exe n'a pas été produit. Cliquez sur « Ouvrir le journal » pour les détails.",
        'La compilación terminó pero no se generó tbc.exe. Haz clic en "Abrir registro" para ver los detalles.',
        'La compilazione è terminata ma tbc.exe non è stato prodotto. Fai clic su "Apri il log" per i dettagli.'),
    'Something unexpected went wrong: {error}\nClick "Open log" for details.': (
        'Etwas Unerwartetes ist schiefgelaufen: {error}\nKlicke auf "Log öffnen" für Details.',
        "Une erreur inattendue s'est produite : {error}\nCliquez sur « Ouvrir le journal » pour les détails.",
        'Algo inesperado salió mal: {error}\nHaz clic en "Abrir registro" para ver los detalles.',
        'Si è verificato un errore imprevisto: {error}\nFai clic su "Apri il log" per i dettagli.'),
    'Launcher language': (
        'Launcher-Sprache',
        'Langue du lanceur',
        'Idioma del lanzador',
        'Lingua del launcher'),
    'Same as game': (
        'Wie das Spiel',
        'Comme le jeu',
        'Igual que el juego',
        'Come il gioco'),
    'Translated by AI, not yet checked by native speakers.': (
        'Von KI übersetzt, noch nicht von Muttersprachlern geprüft.',
        'Traduit par IA, pas encore vérifié par des locuteurs natifs.',
        'Traducido por IA, aún no revisado por hablantes nativos.',
        "Tradotto dall'IA, non ancora verificato da madrelingua."),
    'Game language': (
        'Spielsprache',
        'Langue du jeu',
        'Idioma del juego',
        'Lingua del gioco'),
    'Aim assist': (
        'Zielhilfe',
        'Aide à la visée',
        'Asistencia de apuntado',
        'Mira assistita'),
    "Smoothing: how much of the game's camera easing stays with mouse look (lower is more responsive). Aiming sensitivity applies over the shoulder and when shooting from cover. Aim assist: the game's sticky aim, made for a controller; off by default with keyboard and mouse (for a controller used alongside too).": (
        'Glättung: wie viel der Kameraverzögerung des Spiels bei Maussteuerung bleibt (weniger reagiert direkter). Die Zielempfindlichkeit gilt beim Zielen über die Schulter und beim Schießen aus der Deckung. Zielhilfe: das klebrige Zielen des Spiels, für Controller gemacht; mit Tastatur und Maus standardmäßig aus (auch für einen zusätzlich genutzten Controller).',
        "Lissage : la part de l'amortissement de caméra du jeu conservée avec la souris (moins = plus réactif). La sensibilité de visée s'applique en visée par-dessus l'épaule et en tirant depuis un abri. Aide à la visée : la visée collante du jeu, conçue pour une manette ; désactivée par défaut avec clavier et souris (y compris pour une manette utilisée en même temps).",
        'Suavizado: cuánto del suavizado de cámara del juego se mantiene con el ratón (menos es más directo). La sensibilidad al apuntar se aplica al apuntar sobre el hombro y al disparar desde cobertura. Asistencia de apuntado: el apuntado pegajoso del juego, pensado para mando; desactivada por defecto con teclado y ratón (también para un mando usado a la vez).',
        "Smussamento: quanta parte dell'ammorbidimento della telecamera del gioco resta con il mouse (meno è più reattivo). La sensibilità di mira vale mirando sopra la spalla e sparando dalla copertura. Mira assistita: la mira 'appiccicosa' del gioco, pensata per il controller; disattivata di default con tastiera e mouse (anche per un controller usato insieme)."),
    "Above 60 is experimental: some scripted scenes can stall. For smoother motion, keep 60 and turn on your graphics driver's frame generation (NVIDIA Smooth Motion, AMD Fluid Motion Frames); see the README.": (
        'Über 60 ist experimentell: Manche geskripteten Szenen können hängen bleiben. Für flüssigere Bewegung bleib bei 60 und schalte die Frame-Generierung deines Grafiktreibers ein (NVIDIA Smooth Motion, AMD Fluid Motion Frames); siehe README.',
        "Au-delà de 60, c'est expérimental : certaines scènes scriptées peuvent se bloquer. Pour un mouvement plus fluide, restez à 60 et activez la génération d'images de votre pilote graphique (NVIDIA Smooth Motion, AMD Fluid Motion Frames) ; voir le README.",
        'Por encima de 60 es experimental: algunas escenas programadas pueden atascarse. Para un movimiento más fluido, deja 60 y activa la generación de fotogramas de tu controlador gráfico (NVIDIA Smooth Motion, AMD Fluid Motion Frames); consulta el README.',
        'Oltre 60 è sperimentale: alcune scene scriptate possono bloccarsi. Per un movimento più fluido, resta a 60 e attiva la generazione di fotogrammi del driver grafico (NVIDIA Smooth Motion, AMD Fluid Motion Frames); vedi il README.'),
    'config unchanged': (
        'Konfiguration unverändert',
        'configuration inchangée',
        'configuración sin cambios',
        'configurazione invariata'),
    'Takedown (when the adrenaline meter has a tier filled)': (
        'Takedown (wenn eine Stufe der Adrenalinanzeige gefüllt ist)',
        "Neutralisation (quand un niveau de la jauge d'adrénaline est rempli)",
        'Derribo (cuando un nivel del medidor de adrenalina está lleno)',
        "Atterramento (quando un livello dell'indicatore di adrenalina è pieno)"),
    "The installer reads your ISO and builds the game on this PC. If this PC doesn't have Microsoft's C++ build tools yet, it downloads and installs them first (Visual Studio Build Tools, several GB; Windows asks for administrator permission), so the first install can take a while.": (
        "Der Installer liest deine ISO und erstellt das Spiel auf diesem PC. Fehlen auf diesem PC noch Microsofts C++-Build-Tools, lädt er sie zuerst herunter und installiert sie (Visual Studio Build Tools, mehrere GB; Windows fragt nach Administratorrechten), daher kann die erste Installation eine Weile dauern.",
        "L'installateur lit votre ISO et compile le jeu sur ce PC. Si ce PC n'a pas encore les outils de compilation C++ de Microsoft, il les télécharge et les installe d'abord (Visual Studio Build Tools, plusieurs Go ; Windows demande l'autorisation d'administrateur), la première installation peut donc prendre un moment.",
        "El instalador lee tu ISO y compila el juego en este PC. Si este PC aún no tiene las herramientas de compilación de C++ de Microsoft, primero las descarga e instala (Visual Studio Build Tools, varios GB; Windows pide permiso de administrador), así que la primera instalación puede tardar un rato.",
        "L'installer legge la tua ISO e compila il gioco su questo PC. Se questo PC non ha ancora gli strumenti di compilazione C++ di Microsoft, prima li scarica e li installa (Visual Studio Build Tools, diversi GB; Windows chiede l'autorizzazione di amministratore), quindi la prima installazione può richiedere un po' di tempo."),
    'CMake wasn\'t found. Open the Visual Studio Installer, click Modify on your Visual Studio, tick "C++ CMake tools for Windows" and install, then try again.': (
        'CMake wurde nicht gefunden. Öffne den Visual Studio Installer, klicke bei deinem Visual Studio auf "Ändern", setze den Haken bei "C++-CMake-Tools für Windows", installiere und versuche es dann erneut.',
        'CMake est introuvable. Ouvrez Visual Studio Installer, cliquez sur Modifier pour votre Visual Studio, cochez « Outils CMake C++ pour Windows », installez, puis réessayez.',
        'No se encontró CMake. Abre el Instalador de Visual Studio, haz clic en Modificar en tu Visual Studio, marca "Herramientas de CMake de C++ para Windows", instala y vuelve a intentarlo.',
        'CMake non è stato trovato. Apri il Visual Studio Installer, fai clic su Modifica per il tuo Visual Studio, seleziona "Strumenti CMake C++ per Windows", installa e riprova.'),
    'Texture filtering': (
        'Texturfilterung',
        'Filtrage des textures',
        'Filtrado de texturas',
        'Filtro texture'),
    "Game's own": (
        'Wie im Spiel',
        'Celui du jeu',
        'El del juego',
        'Quello del gioco'),
    'Anisotropic 4x': (
        'Anisotrop 4x',
        'Anisotrope 4x',
        'Anisotrópico 4x',
        'Anisotropico 4x'),
    'Anisotropic 8x': (
        'Anisotrop 8x',
        'Anisotrope 8x',
        'Anisotrópico 8x',
        'Anisotropico 8x'),
    'Anisotropic 16x': (
        'Anisotrop 16x',
        'Anisotrope 16x',
        'Anisotrópico 16x',
        'Anisotropico 16x'),
    "Texture filtering is for the native renderer: it keeps floors, roads and walls sharp at an angle. The HUD and text keep the game's own filtering.": (
        'Die Texturfilterung gilt für den nativen Renderer: Sie hält Böden, Straßen und Wände auch im schrägen Blickwinkel scharf. HUD und Text behalten die Filterung des Spiels.',
        "Le filtrage des textures s'applique au moteur de rendu natif : il garde les sols, les routes et les murs nets vus de biais. Le HUD et le texte gardent le filtrage du jeu.",
        'El filtrado de texturas es para el renderizador nativo: mantiene nítidos los suelos, las carreteras y las paredes vistos en ángulo. El HUD y el texto conservan el filtrado del juego.',
        "Il filtro texture vale per il renderer nativo: mantiene nitidi pavimenti, strade e muri visti di sbieco. L'HUD e il testo mantengono il filtro del gioco."),
    'Second render thread': (
        'Zweiter Render-Thread',
        'Second thread de rendu',
        'Segundo hilo de renderizado',
        'Secondo thread di rendering'),
    'Faster in busy scenes. Turn it off if the picture flickers or objects go missing.': (
        'Schneller in aufwendigen Szenen. Schalte es aus, wenn das Bild flackert oder Objekte fehlen.',
        "Plus rapide dans les scènes chargées. Désactivez-le si l'image scintille ou si des objets disparaissent.",
        'Más rápido en escenas exigentes. Desactívalo si la imagen parpadea o faltan objetos.',
        "Più veloce nelle scene impegnative. Disattivalo se l'immagine sfarfalla o mancano oggetti."),
    'Adding the missing C++ parts to your Visual Studio (this can take 10-30 minutes)...': (
        'Die fehlenden C++-Teile werden zu deinem Visual Studio hinzugefügt (das kann 10–30 Minuten dauern)...',
        'Ajout des éléments C++ manquants à votre Visual Studio (cela peut prendre 10 à 30 minutes)...',
        'Añadiendo los componentes de C++ que faltan a tu Visual Studio (puede tardar entre 10 y 30 minutos)...',
        'Aggiunta delle parti C++ mancanti al tuo Visual Studio (può richiedere 10-30 minuti)...'),
    'Input device': (
        'Eingabegerät',
        "Périphérique d'entrée",
        'Dispositivo de entrada',
        'Dispositivo di input'),
    'Auto': (
        'Auto',
        'Auto',
        'Auto',
        'Auto'),
    'Xbox controller': (
        'Xbox-Controller',
        'Manette Xbox',
        'Mando de Xbox',
        'Controller Xbox'),
    'PlayStation controller': (
        'PlayStation-Controller',
        'Manette PlayStation',
        'Mando de PlayStation',
        'Controller PlayStation'),
    'Controller': (
        'Controller',
        'Manette',
        'Mando',
        'Controller'),
    'Auto plays with a controller, with Xbox or PlayStation buttons to match the one connected.': (
        'Auto spielt mit einem Controller, mit Xbox- oder PlayStation-Tasten passend zum angeschlossenen.',
        "Auto joue avec une manette, avec les boutons Xbox ou PlayStation de la manette branchée.",
        'Auto juega con un mando, con botones de Xbox o PlayStation según el mando conectado.',
        'Auto gioca con un controller, con i tasti Xbox o PlayStation del controller collegato.'),
    'Audio': (
        'Audio',
        'Audio',
        'Audio',
        'Audio'),
    'Audio buffer': (
        'Audiopuffer',
        'Tampon audio',
        'Búfer de audio',
        'Buffer audio'),
    'Normal': (
        'Normal',
        'Normal',
        'Normal',
        'Normale'),
    'Large': (
        'Groß',
        'Grand',
        'Grande',
        'Grande'),
    'Largest': (
        'Sehr groß',
        'Très grand',
        'Muy grande',
        'Molto grande'),
    'Raise if the sound crackles or cuts out: the game gets more time to prepare its sound. Each step adds a little delay (Normal about 40 ms, Large 85 ms, Largest 170 ms).': (
        'Erhöhen, wenn der Ton knackt oder aussetzt: Das Spiel hat dann mehr Zeit, seinen Ton vorzubereiten. Jede Stufe verzögert den Ton etwas (Normal etwa 40 ms, Groß 85 ms, Sehr groß 170 ms).',
        "À augmenter si le son grésille ou se coupe : le jeu a plus de temps pour préparer son son. Chaque cran ajoute un léger retard (Normal environ 40 ms, Grand 85 ms, Très grand 170 ms).",
        'Súbelo si el sonido chisporrotea o se corta: el juego tiene más tiempo para preparar su sonido. Cada paso añade un pequeño retraso (Normal unos 40 ms, Grande 85 ms, Muy grande 170 ms).',
        "Aumentalo se l'audio gracchia o si interrompe: il gioco ha più tempo per preparare l'audio. Ogni livello aggiunge un leggero ritardo (Normale circa 40 ms, Grande 85 ms, Molto grande 170 ms)."),
    'Render threads': (
        'Render-Threads',
        'Threads de rendu',
        'Hilos de renderizado',
        'Thread di rendering'),
    '1 (original)': (
        '1 (Standard)',
        '1 (standard)',
        '1 (estándar)',
        '1 (standard)'),
    '2 records the drawing on a second thread: faster in busy scenes. 3 also copies textures on a third thread, for fewer hitches when areas load. Go back to 1 if the picture flickers or objects go missing.': (
        '2 zeichnet die Befehle in einem zweiten Thread auf: schneller in vollen Szenen. 3 kopiert zusätzlich Texturen in einem dritten Thread, für weniger Ruckler beim Laden von Bereichen. Zurück auf 1, wenn das Bild flackert oder Objekte fehlen.',
        "2 enregistre le rendu sur un deuxième thread : plus rapide dans les scènes chargées. 3 copie aussi les textures sur un troisième thread, pour moins d'à-coups au chargement des zones. Revenez à 1 si l'image scintille ou si des objets disparaissent.",
        '2 graba el dibujado en un segundo hilo: más rápido en escenas cargadas. 3 también copia las texturas en un tercer hilo, para menos tirones al cargar zonas. Vuelve a 1 si la imagen parpadea o faltan objetos.',
        '2 registra il disegno su un secondo thread: più veloce nelle scene affollate. 3 copia anche le texture su un terzo thread, per meno scatti quando si caricano le zone. Torna a 1 se l\'immagine sfarfalla o mancano oggetti.'),
    "2 records the drawing on a second thread: faster in busy scenes. 3 also copies textures on a third thread, for fewer hitches when areas load. 4 also copies the game's changing data on a fourth. Auto picks {n} on this PC. Go back to 1 if the picture flickers or objects go missing.": (
        '2 zeichnet die Befehle in einem zweiten Thread auf: schneller in vollen Szenen. 3 kopiert zusätzlich Texturen in einem dritten Thread, für weniger Ruckler beim Laden von Bereichen. 4 kopiert außerdem die sich ändernden Daten des Spiels in einem vierten. Auto wählt auf diesem PC {n}. Zurück auf 1, wenn das Bild flackert oder Objekte fehlen.',
        "2 enregistre le rendu sur un deuxième thread : plus rapide dans les scènes chargées. 3 copie aussi les textures sur un troisième thread, pour moins d'à-coups au chargement des zones. 4 copie en plus les données changeantes du jeu sur un quatrième. Auto choisit {n} sur ce PC. Revenez à 1 si l'image scintille ou si des objets disparaissent.",
        '2 graba el dibujado en un segundo hilo: más rápido en escenas cargadas. 3 también copia las texturas en un tercer hilo, para menos tirones al cargar zonas. 4 copia además los datos cambiantes del juego en un cuarto. Automático elige {n} en este PC. Vuelve a 1 si la imagen parpadea o faltan objetos.',
        "2 registra il disegno su un secondo thread: più veloce nelle scene affollate. 3 copia anche le texture su un terzo thread, per meno scatti quando si caricano le zone. 4 copia inoltre i dati che cambiano del gioco su un quarto. Automatico sceglie {n} su questo PC. Torna a 1 se l'immagine sfarfalla o mancano oggetti."),
    '30 is the original. The game runs at normal speed at any rate, but some scripted moments may misbehave above 30. 90 and 120 are experimental: busy scenes can drop below them, and multiplayer stays at 60.': (
        '30 ist der Standardwert. Das Spiel läuft bei jeder Bildrate in normaler Geschwindigkeit, aber manche geskripteten Momente können über 30 Probleme machen. 90 und 120 sind experimentell: Volle Szenen können darunter fallen, und der Mehrspielermodus bleibt bei 60.',
        '30 est la valeur standard. Le jeu tourne à vitesse normale à toutes les cadences, mais certains moments scriptés peuvent mal se comporter au-delà de 30. 90 et 120 sont expérimentaux : les scènes chargées peuvent descendre en dessous, et le multijoueur reste à 60.',
        '30 es el valor estándar. El juego va a velocidad normal a cualquier tasa, pero algunos momentos guionizados pueden fallar por encima de 30. 90 y 120 son experimentales: las escenas cargadas pueden bajar de ahí, y el multijugador se queda en 60.',
        '30 è il valore standard. Il gioco va a velocità normale a qualsiasi frequenza, ma alcuni momenti scriptati possono comportarsi male sopra 30. 90 e 120 sono sperimentali: le scene affollate possono scendere sotto, e il multigiocatore resta a 60.'),
    'Controller map': (
        'Controller-Belegung',
        'Commandes de la manette',
        'Controles del mando',
        'Comandi del controller'),
    'Keyboard and mouse map': (
        'Tastatur- und Mausbelegung',
        'Commandes clavier et souris',
        'Controles de teclado y ratón',
        'Comandi tastiera e mouse'),
    "100 is the PC game's default speed.": (
        '100 ist die Standardgeschwindigkeit des PC-Spiels.',
        '100 est la vitesse par défaut du jeu PC.',
        '100 es la velocidad predeterminada del juego de PC.',
        '100 è la velocità predefinita del gioco PC.'),
    'Look': (
        'Umsehen',
        'Regarder',
        'Mirar',
        'Guardarsi intorno'),
    'Aim': (
        'Zielen',
        'Viser',
        'Apuntar',
        'Mirare'),
    'Throw grenade': (
        'Granate werfen',
        'Lancer une grenade',
        'Lanzar granada',
        'Lanciare granata'),
    'Switch weapon': (
        'Waffe wechseln',
        "Changer d'arme",
        'Cambiar de arma',
        'Cambiare arma'),
    'Take cover': (
        'In Deckung gehen',
        'Se mettre à couvert',
        'Cubrirse',
        'Mettersi al riparo'),
    'Crouch / stand': (
        'Ducken / aufstehen',
        "S'accroupir / se lever",
        'Agacharse / levantarse',
        'Accovacciarsi / alzarsi'),
    'Reload / use': (
        'Nachladen / benutzen',
        'Recharger / utiliser',
        'Recargar / usar',
        'Ricaricare / usare'),
    'Use': (
        'Benutzen',
        'Utiliser',
        'Usar',
        'Usare'),
    'Jump / climb': (
        'Springen / klettern',
        'Sauter / escalader',
        'Saltar / trepar',
        'Saltare / arrampicarsi'),
    'Walk': (
        'Gehen',
        'Marcher',
        'Caminar',
        'Camminare'),
    'Take down': (
        'Ausschalten',
        'Neutraliser',
        'Derribar',
        'Abbattere'),
    'Take down (then W A S D)': (
        'Ausschalten (dann W A S D)',
        'Neutraliser (puis W A S D)',
        'Derribar (luego W A S D)',
        'Abbattere (poi W A S D)'),
    'Fire mode': (
        'Feuermodus',
        'Mode de tir',
        'Modo de disparo',
        'Modalità di fuoco'),
    'Silencer': (
        'Schalldämpfer',
        'Silencieux',
        'Silenciador',
        'Silenziatore'),
    'Grenade type': (
        'Granatentyp',
        'Type de grenade',
        'Tipo de granada',
        'Tipo di granata'),
    'Phone': (
        'Telefon',
        'Téléphone',
        'Teléfono',
        'Telefono'),
    'Pause / back': (
        'Pause / zurück',
        'Pause / retour',
        'Pausa / atrás',
        'Pausa / indietro'),
    'Left stick': (
        'Linker Stick',
        'Stick gauche',
        'Stick izquierdo',
        'Levetta sinistra'),
    'Right stick': (
        'Rechter Stick',
        'Stick droit',
        'Stick derecho',
        'Levetta destra'),
    'Left stick click': (
        'Linken Stick drücken',
        'Clic stick gauche',
        'Pulsar stick izquierdo',
        'Pressione levetta sinistra'),
    'Right stick click': (
        'Rechten Stick drücken',
        'Clic stick droit',
        'Pulsar stick derecho',
        'Pressione levetta destra'),
    'D-pad up': (
        'Steuerkreuz oben',
        'Croix haut',
        'Cruceta arriba',
        'Croce direzionale su'),
    'D-pad down': (
        'Steuerkreuz unten',
        'Croix bas',
        'Cruceta abajo',
        'Croce direzionale giù'),
    'D-pad left / right': (
        'Steuerkreuz links / rechts',
        'Croix gauche / droite',
        'Cruceta izquierda / derecha',
        'Croce direzionale sinistra / destra'),
    'Touch pad': (
        'Touchpad',
        'Pavé tactile',
        'Panel táctil',
        'Touch pad'),
    'Left click': (
        'Linksklick',
        'Clic gauche',
        'Clic izquierdo',
        'Clic sinistro'),
    'Right click': (
        'Rechtsklick',
        'Clic droit',
        'Clic derecho',
        'Clic destro'),
    'Cross': (
        'Kreuz',
        'Croix',
        'Cruz',
        'Croce'),
    'Circle': (
        'Kreis',
        'Rond',
        'Círculo',
        'Cerchio'),
    'Square': (
        'Quadrat',
        'Carré',
        'Cuadrado',
        'Quadrato'),
    'Triangle': (
        'Dreieck',
        'Triangle',
        'Triángulo',
        'Triangolo'),
    'Move / Takedowns / Lockpicking': (
        'Bewegen / Ausschalten / Schlossknacken',
        'Se déplacer / Neutralisations / Crochetage',
        'Moverse / Derribos / Forzar cerraduras',
        'Muoversi / Abbattimenti / Scasso'),
    'Balancing': (
        'Balancieren',
        'Équilibre',
        'Mantener el equilibrio',
        'Equilibrio'),
    'Multiplayer': (
        'Mehrspieler',
        'Multijoueur',
        'Multijugador',
        'Multigiocatore'),
    'Gamertag': (
        'Gamertag',
        'Gamertag',
        'Gamertag',
        'Gamertag'),
    'Your name in System Link games: letters, digits and spaces, up to 15 characters. Every player in a game needs a different one.': (
        'Dein Name in System-Link-Spielen: Buchstaben, Ziffern und Leerzeichen, bis zu 15 Zeichen. Jeder Spieler in einem Spiel braucht einen anderen.',
        'Votre nom dans les parties en System Link : lettres, chiffres et espaces, 15 caractères au plus. Chaque joueur d\'une partie doit avoir un nom différent.',
        'Tu nombre en las partidas de System Link: letras, números y espacios, hasta 15 caracteres. Cada jugador de una partida necesita uno distinto.',
        'Il tuo nome nelle partite in System Link: lettere, cifre e spazi, fino a 15 caratteri. Ogni giocatore di una partita deve averne uno diverso.'),
    'Play multiplayer': (
        'Mehrspieler spielen',
        'Jouer en multijoueur',
        'Jugar multijugador',
        'Gioca in multigiocatore'),
    'System Link over your local network. Display and controller settings are shared with single player.': (
        'System Link über dein lokales Netzwerk. Anzeige- und Controller-Einstellungen gelten auch für den Einzelspieler.',
        'System Link sur votre réseau local. Les réglages d\'affichage et de manette sont communs avec le mode solo.',
        'System Link por tu red local. Los ajustes de pantalla y de mando son los mismos que en un jugador.',
        'System Link sulla tua rete locale. Le impostazioni di schermo e controller sono le stesse del giocatore singolo.'),
    "Multiplayer (qosmp.exe) isn't in this install yet.": (
        'Der Mehrspieler (qosmp.exe) ist in dieser Installation noch nicht enthalten.',
        'Le multijoueur (qosmp.exe) n\'est pas encore dans cette installation.',
        'El multijugador (qosmp.exe) aún no está en esta instalación.',
        'Il multigiocatore (qosmp.exe) non è ancora in questa installazione.'),
    'XUID': (
        'XUID',
        'XUID',
        'XUID',
        'XUID'),
    "Your profile's ID, made for this install. The game tells players apart by it.": (
        'Die ID deines Profils, für diese Installation erstellt. Das Spiel unterscheidet Spieler daran.',
        "L'identifiant de votre profil, créé pour cette installation. Le jeu distingue les joueurs grâce à lui.",
        'El identificador de tu perfil, creado para esta instalación. El juego distingue a los jugadores por él.',
        "L'ID del tuo profilo, creato per questa installazione. Il gioco distingue i giocatori in base a esso."),
    'Recompiling the multiplayer code...': (
        'Kompiliere den Mehrspieler-Code neu...',
        'Recompilation du code multijoueur...',
        'Recompilando el código multijugador...',
        'Ricompilazione del codice multigiocatore...'),
    'Building multiplayer... {percent}%': (
        'Erstelle den Mehrspieler... {percent} %',
        'Compilation du multijoueur... {percent} %',
        'Compilando el multijugador... {percent} %',
        'Compilazione del multigiocatore... {percent}%'),
    'Play SP': (
        'Einzelspieler',
        'Solo',
        'Un jugador',
        'Giocatore singolo'),
    'Play MP': (
        'Mehrspieler',
        'Multijoueur',
        'Multijugador',
        'Multigiocatore'),
    'Settings are saved with Save settings, or when you press Play SP or Play MP.': (
        'Einstellungen werden mit „Einstellungen speichern“ gespeichert oder wenn du „Einzelspieler“ oder „Mehrspieler“ drückst.',
        'Les réglages sont enregistrés avec Enregistrer les réglages, ou quand vous appuyez sur Solo ou Multijoueur.',
        'La configuración se guarda con Guardar configuración, o al pulsar Un jugador o Multijugador.',
        'Le impostazioni si salvano con Salva impostazioni, o premendo Giocatore singolo o Multigiocatore.'),
    'System Link over your local network: start it with Play MP. Display and controller settings are shared with single player.': (
        'System Link über dein lokales Netzwerk: starte es mit „Mehrspieler“. Anzeige- und Controller-Einstellungen gelten auch für den Einzelspieler.',
        'System Link sur votre réseau local : lancez-le avec Multijoueur. Les réglages d\'affichage et de manette sont communs avec le mode solo.',
        'System Link por tu red local: inícialo con Multijugador. Los ajustes de pantalla y de mando son los mismos que en un jugador.',
        'System Link sulla tua rete locale: avvialo con Multigiocatore. Le impostazioni di schermo e controller sono le stesse del giocatore singolo.'),
    "Multiplayer (qosmp.exe) isn't in this install yet. Reinstall the game (Game files) to build it.": (
        'Der Mehrspieler (qosmp.exe) ist in dieser Installation noch nicht enthalten. Installiere das Spiel neu (Spieldateien), um ihn zu erstellen.',
        'Le multijoueur (qosmp.exe) n\'est pas encore dans cette installation. Réinstallez le jeu (Fichiers du jeu) pour le construire.',
        'El multijugador (qosmp.exe) aún no está en esta instalación. Reinstala el juego (Archivos del juego) para crearlo.',
        'Il multigiocatore (qosmp.exe) non è ancora in questa installazione. Reinstalla il gioco (File di gioco) per crearlo.'),
    'SP shader cache': (
        'Shader-Cache (Einzelspieler)',
        'Cache des shaders (solo)',
        'Caché de sombreadores (un jugador)',
        'Cache degli shader (giocatore singolo)'),
    'MP shader cache': (
        'Shader-Cache (Mehrspieler)',
        'Cache des shaders (multijoueur)',
        'Caché de sombreadores (multijugador)',
        'Cache degli shader (multigiocatore)'),
    'Multiplayer keeps its own, built the same way at its first start.': (
        'Der Mehrspieler hat einen eigenen, der beim ersten Start genauso erstellt wird.',
        'Le multijoueur a le sien, construit de la même façon à son premier lancement.',
        'El multijugador tiene la suya, creada igual en su primer inicio.',
        'Il multigiocatore ha la sua, creata allo stesso modo al primo avvio.'),
    "Start multiplayer from MULTIPLAYER on the game's main menu; leaving it returns to single player. System Link over your local network. Display and controller settings are shared with single player.": (
        'Starte den Mehrspieler über MEHRSPIELER im Hauptmenü des Spiels; beim Verlassen kehrst du zum Einzelspieler zurück. System Link über dein lokales Netzwerk. Anzeige- und Controller-Einstellungen gelten auch für den Einzelspieler.',
        "Lancez le multijoueur avec MULTIJOUEUR dans le menu principal du jeu ; en le quittant, vous revenez au mode solo. System Link sur votre réseau local. Les réglages d'affichage et de manette sont communs avec le mode solo.",
        'Inicia el multijugador con MULTIJUGADOR en el menú principal del juego; al salir vuelves a un jugador. System Link por tu red local. Los ajustes de pantalla y de mando son los mismos que en un jugador.',
        'Avvia il multigiocatore da MULTIGIOCATORE nel menu principale del gioco; uscendo torni al giocatore singolo. System Link sulla tua rete locale. Le impostazioni di schermo e controller sono le stesse del giocatore singolo.'),
    'Downloadable content': (
        'Zusatzinhalte', 'Contenu téléchargeable', 'Contenido descargable', 'Contenuti scaricabili'),
    'No folder chosen': (
        'Kein Ordner gewählt', 'Aucun dossier choisi', 'Ninguna carpeta elegida', 'Nessuna cartella scelta'),
    'Choose folder...': (
        'Ordner wählen...', 'Choisir un dossier...', 'Elegir carpeta...', 'Scegli cartella...'),
    'Clear': ('Leeren', 'Effacer', 'Borrar', 'Cancella'),
    'Choose the folder with your DLC': (
        'Wähle den Ordner mit deinen Zusatzinhalten', 'Choisissez le dossier de votre contenu téléchargeable',
        'Elige la carpeta con tu contenido descargable', 'Scegli la cartella con i tuoi contenuti scaricabili'),
    "The folder with your DLC packages (the map pack's file, as copied from an Xbox 360 drive, or a whole Content folder). Multiplayer installs new ones when it starts (the first time takes a few seconds) and lists the maps with the others. Everyone in a game needs the same DLC to play its maps. Remove takes a pack out the next time multiplayer starts (your file in the folder is kept); Add back installs it again.": (
        'Der Ordner mit deinen Zusatzinhalten (die Datei des Kartenpakets, wie von einer Xbox-360-Festplatte kopiert, oder ein ganzer Content-Ordner). Der Mehrspieler installiert neue beim Start (beim ersten Mal dauert das einige Sekunden) und zeigt die Karten mit den anderen an. Alle Spieler einer Partie brauchen dieselben Zusatzinhalte, um ihre Karten zu spielen. Entfernen nimmt ein Paket beim nächsten Start des Mehrspielers heraus (deine Datei im Ordner bleibt); Wieder hinzufügen installiert es erneut.',
        "Le dossier de vos contenus téléchargeables (le fichier du pack de cartes, copié depuis un disque Xbox 360, ou tout un dossier Content). Le multijoueur installe les nouveaux à son lancement (quelques secondes la première fois) et affiche les cartes avec les autres. Tous les joueurs d'une partie ont besoin des mêmes contenus pour jouer sur leurs cartes. Retirer enlève un pack au prochain lancement du multijoueur (votre fichier dans le dossier est conservé) ; Rajouter le réinstalle.",
        'La carpeta con tus paquetes descargables (el archivo del paquete de mapas, copiado de un disco de Xbox 360, o una carpeta Content entera). El multijugador instala los nuevos al iniciarse (la primera vez tarda unos segundos) y muestra los mapas con los demás. Todos los jugadores de una partida necesitan el mismo contenido para jugar sus mapas. Quitar retira un paquete la próxima vez que se inicie el multijugador (tu archivo en la carpeta se conserva); Volver a añadir lo instala de nuevo.',
        "La cartella con i tuoi contenuti scaricabili (il file del pacchetto mappe, copiato da un disco Xbox 360, o un'intera cartella Content). Il multigiocatore installa quelli nuovi all'avvio (la prima volta richiede qualche secondo) e mostra le mappe insieme alle altre. Tutti i giocatori di una partita devono avere gli stessi contenuti per giocare le loro mappe. Rimuovi toglie un pacchetto al prossimo avvio del multigiocatore (il tuo file nella cartella resta); Aggiungi di nuovo lo reinstalla."),
    'No DLC found in this folder': (
        'Keine Zusatzinhalte in diesem Ordner gefunden', 'Aucun contenu téléchargeable dans ce dossier',
        'No hay contenido descargable en esta carpeta', 'Nessun contenuto scaricabile in questa cartella'),
    'Skip intro': ('Intro überspringen', "Passer l'intro", 'Saltar la intro', "Salta l'intro"),
    'Skips the Activision, Treyarch and MGM logo videos at start-up. The legal screen stays.': (
        'Überspringt beim Start die Logo-Videos von Activision, Treyarch und MGM. Der Rechtshinweis bleibt.',
        "Passe les vidéos des logos Activision, Treyarch et MGM au démarrage. L'écran des mentions légales reste.",
        'Omite los vídeos de los logotipos de Activision, Treyarch y MGM al iniciar. La pantalla legal se mantiene.',
        "Salta i video dei loghi Activision, Treyarch e MGM all'avvio. La schermata legale resta."),
    'Target Follow': ('Ziel folgen', 'Suivi de cible', 'Seguir objetivo', 'Segui bersaglio'),
    'Target Stick': ('Ziel haften', 'Cible collante', 'Fijar objetivo', 'Aggancio bersaglio'),
    'Target Snap': ('Ziel einrasten', 'Accroche de cible', 'Ajuste al objetivo', 'Scatto sul bersaglio'),
    "Follow: the view follows a target while you move. Stick: aiming slows down over an enemy. Snap: aiming down the sights turns to a nearby enemy. These set the game's own Options switches.": (
        'Folgen: die Ansicht folgt einem Ziel, während du dich bewegst. Haften: das Zielen wird über einem Gegner langsamer. Einrasten: beim Zielen über Kimme und Korn dreht sich die Ansicht zu einem nahen Gegner. Diese stellen die Schalter in den Optionen des Spiels ein.',
        "Suivi : la vue suit une cible pendant vos déplacements. Collante : la visée ralentit sur un ennemi. Accroche : viser avec la mire tourne la vue vers un ennemi proche. Ces réglages remplacent ceux des options du jeu.",
        'Seguir: la vista sigue a un objetivo mientras te mueves. Fijar: el apuntado se ralentiza sobre un enemigo. Ajuste: apuntar con la mira gira la vista hacia un enemigo cercano. Estos ajustan las opciones del propio juego.',
        "Segui: la visuale segue un bersaglio mentre ti muovi. Aggancio: la mira rallenta sopra un nemico. Scatto: mirare con il mirino gira la visuale verso un nemico vicino. Queste impostano le opzioni del gioco."),
    "Aiming down the sights turns to a nearby enemy. Target Follow and Target Stick work on the controller's stick, so they're off with a mouse.": (
        'Beim Zielen über Kimme und Korn dreht sich die Ansicht zu einem nahen Gegner. Ziel folgen und Ziel haften wirken auf den Stick des Controllers und sind mit der Maus aus.',
        "Viser avec la mire tourne la vue vers un ennemi proche. Le suivi et la cible collante agissent sur le stick de la manette : ils sont désactivés à la souris.",
        'Apuntar con la mira gira la vista hacia un enemigo cercano. Seguir y Fijar objetivo actúan sobre el stick del mando, así que con ratón están desactivados.',
        "Mirare con il mirino gira la visuale verso un nemico vicino. Segui e Aggancio bersaglio agiscono sulla levetta del controller, quindi con il mouse sono disattivati."),
    'Remove': ('Entfernen', 'Retirer', 'Quitar', 'Rimuovi'),
    'Add back': ('Wieder hinzufügen', 'Rajouter', 'Volver a añadir', 'Aggiungi di nuovo'),
    '{name} (removed)': ('{name} (entfernt)', '{name} (retiré)', '{name} (quitado)', '{name} (rimosso)'),
    'Found: {names}': ('Gefunden: {names}', 'Trouvé : {names}', 'Encontrado: {names}', 'Trovato: {names}'),
    'Black bars in in-game cutscenes': (
        'Schwarze Balken in Zwischensequenzen im Spiel', 'Bandes noires dans les cinématiques en jeu',
        'Franjas negras en las escenas del juego', 'Bande nere nelle scene di gioco'),
    'Off: in-game cutscenes stay full screen. Video cutscenes keep their own bars.': (
        'Aus: Zwischensequenzen im Spiel bleiben im Vollbild. Video-Zwischensequenzen behalten ihre eigenen Balken.',
        'Désactivé : les cinématiques en jeu restent en plein écran. Les cinématiques vidéo gardent leurs bandes.',
        'Desactivado: las escenas del juego siguen a pantalla completa. Los vídeos conservan sus propias franjas.',
        'Disattivato: le scene di gioco restano a schermo intero. I video mantengono le proprie bande.'),
    'Enabled': ('Aktiviert', 'Activé', 'Activado', 'Attivato'),
    'Disabled': ('Deaktiviert', 'Désactivé', 'Desactivado', 'Disattivato'),
    'Detail distance': ('Detailentfernung', 'Distance des détails', 'Distancia de detalle', 'Distanza dei dettagli'),
    'Original': ('Standard', 'Standard', 'Estándar', 'Standard'),
    'Far (2x)': ('Weit (2x)', 'Loin (2x)', 'Lejos (2x)', 'Lontano (2x)'),
    'Very far (4x)': ('Sehr weit (4x)', 'Très loin (4x)', 'Muy lejos (4x)', 'Molto lontano (4x)'),
    'Maximum (always detailed)': ('Maximum (immer detailliert)', 'Maximum (toujours détaillé)',
                                  'Máximo (siempre detallado)', 'Massimo (sempre dettagliato)'),
    'How far away people, plants and objects keep their full detail, so less pops in. Further costs frame rate in big, busy areas; Max the most.': (
        'Wie weit entfernt Personen, Pflanzen und Objekte ihre volle Detailstufe behalten, damit weniger auftaucht. '
        'Weiter kostet Bildrate in großen, belebten Bereichen; Max am meisten.',
        'Jusqu\'à quelle distance personnages, plantes et objets gardent tous leurs détails, pour moins d\'apparitions. '
        'Plus loin coûte des images par seconde dans les grandes zones chargées ; Max le plus.',
        'Hasta qué distancia personas, plantas y objetos mantienen todo su detalle, para que aparezcan menos de golpe. '
        'Más lejos cuesta fotogramas en zonas grandes y concurridas; Máximo, el que más.',
        'Fino a che distanza persone, piante e oggetti mantengono tutti i dettagli, così compaiono meno di colpo. '
        'Più lontano costa frame rate nelle aree grandi e affollate; Massimo più di tutti.'),
    'Sun shadow range': ('Reichweite der Sonnenschatten', 'Portée des ombres du soleil', 'Alcance de las sombras del sol',
                         'Portata delle ombre del sole'),
    'Longer (2x)': ('Weiter (2x)', 'Plus loin (2x)', 'Más lejos (2x)', 'Più lontano (2x)'),
    'Longest (4x)': ('Am weitesten (4x)', 'Le plus loin (4x)', 'Lo más lejos (4x)', 'Il più lontano (4x)'),
    'How far from you outdoor shadows are drawn. Further makes them softer unless the render resolution is raised: 2x looks as sharp as the original with 1440p; 4x stays a little softer even with 2160p.': (
        'Wie weit entfernt Schatten im Freien gezeichnet werden. Weiter macht sie weicher, außer die Renderauflösung wird erhöht: 2x sieht mit 1440p so scharf aus wie der Standard; 4x bleibt selbst mit 2160p etwas weicher.',
        "Jusqu'à quelle distance les ombres extérieures sont dessinées. Plus loin les rend plus douces, sauf si la résolution de rendu est augmentée : 2x est aussi net que le standard en 1440p ; 4x reste un peu plus doux même en 2160p.",
        'Hasta qué distancia se dibujan las sombras en exteriores. Más lejos las suaviza, salvo que se suba la resolución de renderizado: 2x se ve tan nítido como el estándar con 1440p; 4x sigue algo más suave incluso con 2160p.',
        "Fino a che distanza vengono disegnate le ombre all'aperto. Più lontano le rende più morbide, a meno che la risoluzione di rendering non venga alzata: 2x è nitido come lo standard con 1440p; 4x resta un po' più morbido anche con 2160p."),
    'Install location': ('Installationsort', "Emplacement d'installation", 'Ubicación de la instalación',
                         'Percorso di installazione'),
    'If the game crashes or misbehaves: the logs show what happened, and a crash report gathers them into one file to send with a bug report.': (
        'Wenn das Spiel abstürzt oder Fehler macht: Die Protokolle zeigen, was passiert ist, und ein Absturzbericht '
        'fasst sie in einer Datei zusammen, die du einer Fehlermeldung beilegen kannst.',
        "Si le jeu plante ou se comporte mal : les journaux montrent ce qui s'est passé, et un rapport de plantage "
        'les rassemble dans un seul fichier à joindre à un signalement de bug.',
        'Si el juego se cuelga o falla: los registros muestran qué pasó, y un informe de fallo los reúne en un solo '
        'archivo para enviar con un informe de error.',
        'Se il gioco si blocca o non funziona bene: i log mostrano cosa è successo, e un rapporto di crash li riunisce '
        'in un unico file da allegare a una segnalazione di bug.'),
    'DLC folder': ('DLC-Ordner', 'Dossier des DLC', 'Carpeta de DLC', 'Cartella DLC'),
    # Multiplayer: host addresses (27 Nov).
    'Host addresses (optional)': ('Host-Adressen (optional)', "Adresses d'hôte (facultatif)",
                                  'Direcciones del anfitrión (opcional)', "Indirizzi dell'host (facoltativo)"),
    'Only for System Link over a VPN that drops LAN broadcasts (such as Tailscale) or a network that blocks them (guest Wi-Fi, client isolation): the host\'s IP address, or several separated by commas, so the game appears in your list. Not needed on one PC, a normal home network or ZeroTier.': (
        'Nur für System Link über ein VPN, das LAN-Broadcasts verwirft (etwa Tailscale), oder ein Netz, das sie '
        'blockiert (Gast-WLAN, Client-Isolierung): die IP-Adresse des Hosts, oder mehrere durch Kommas getrennt, damit '
        'das Spiel in deiner Liste erscheint. Nicht nötig auf einem PC, in einem normalen Heimnetz oder mit ZeroTier.',
        "Uniquement pour System Link via un VPN qui bloque les diffusions LAN (comme Tailscale) ou un réseau qui les "
        "bloque (Wi-Fi invité, isolation des clients) : l'adresse IP de l'hôte, ou plusieurs séparées par des "
        "virgules, pour que la partie apparaisse dans ta liste. Inutile sur un seul PC, un réseau domestique "
        'normal ou ZeroTier.',
        'Solo para System Link a través de una VPN que descarta las difusiones LAN (como Tailscale) o una red que las '
        'bloquea (Wi-Fi de invitados, aislamiento de clientes): la dirección IP del anfitrión, o varias separadas por '
        'comas, para que la partida aparezca en tu lista. No hace falta en un solo PC, una red doméstica normal ni '
        'con ZeroTier.',
        "Solo per System Link tramite una VPN che scarta i broadcast LAN (come Tailscale) o una rete che li blocca "
        "(Wi-Fi ospiti, isolamento dei client): l'indirizzo IP dell'host, o più indirizzi separati da virgole, così "
        'la partita compare nella tua lista. Non serve su un solo PC, in una normale rete domestica o con ZeroTier.'),
    # Credits tab (27 Nov).
    'Credits': ('Mitwirkende', 'Crédits', 'Créditos', 'Riconoscimenti'),
    'Website': ('Website', 'Site web', 'Sitio web', 'Sito web'),
    'Launcher': ('Launcher', 'Lanceur', 'Lanzador', 'Launcher'),
    'The recompiler and runtime that turn the Xbox 360 game into a PC program, built from the Xenia emulator.': (
        'Der Recompiler und die Laufzeitumgebung, die das Xbox-360-Spiel zu einem PC-Programm machen, entstanden aus '
        'dem Xenia-Emulator.',
        "Le recompilateur et l'environnement d'exécution qui font du jeu Xbox 360 un programme PC, issus de "
        "l'émulateur Xenia.",
        'El recompilador y el entorno de ejecución que convierten el juego de Xbox 360 en un programa de PC, '
        'derivados del emulador Xenia.',
        "Il ricompilatore e il runtime che trasformano il gioco Xbox 360 in un programma per PC, derivati "
        "dall'emulatore Xenia."),
    'The native Vulkan renderer and SDK performance patches. BSD 3-Clause licence.': (
        'Der native Vulkan-Renderer und Leistungs-Patches für das SDK. BSD-3-Clause-Lizenz.',
        'Le moteur de rendu Vulkan natif et des correctifs de performances du SDK. Licence BSD 3-Clause.',
        'El renderizador Vulkan nativo y parches de rendimiento del SDK. Licencia BSD 3-Clause.',
        'Il renderer Vulkan nativo e patch di prestazioni per lo SDK. Licenza BSD 3-Clause.'),
    "The Xbox 360 emulator the SDK's runtime comes from. Xenia Canary's game patch notes (by Sowa_95) pointed to the frame limiter.": (
        'Der Xbox-360-Emulator, aus dem die Laufzeitumgebung des SDK stammt. Die Spiel-Patch-Notizen von Xenia '
        'Canary (von Sowa_95) führten zum Bildratenbegrenzer.',
        "L'émulateur Xbox 360 dont vient l'environnement d'exécution du SDK. Les notes de correctifs de Xenia "
        'Canary (par Sowa_95) ont mené au limiteur d\'images.',
        'El emulador de Xbox 360 del que procede el entorno de ejecución del SDK. Las notas de parches de Xenia '
        'Canary (de Sowa_95) señalaron el limitador de fotogramas.',
        "L'emulatore Xbox 360 da cui deriva il runtime dello SDK. Le note delle patch di Xenia Canary (di Sowa_95) "
        'hanno indicato il limitatore di frame.'),
    'FSR 1 upscaling and CAS sharpening.': (
        'FSR-1-Hochskalierung und CAS-Schärfung.',
        'Mise à l\'échelle FSR 1 et netteté CAS.',
        'Escalado FSR 1 y nitidez CAS.',
        'Upscaling FSR 1 e nitidezza CAS.'),
    "Decompression for the game's files. MIT licence.": (
        'Dekomprimierung für die Spieldateien. MIT-Lizenz.',
        'Décompression des fichiers du jeu. Licence MIT.',
        'Descompresión de los archivos del juego. Licencia MIT.',
        'Decompressione dei file del gioco. Licenza MIT.'),
    "Adapted from this author's Eat Lead and The Bourne Conspiracy ports.": (
        'Übernommen aus den Portierungen Eat Lead und The Bourne Conspiracy desselben Autors.',
        'Adapté des portages Eat Lead et The Bourne Conspiracy du même auteur.',
        'Adaptado de los ports Eat Lead y The Bourne Conspiracy del mismo autor.',
        'Adattato dai port Eat Lead e The Bourne Conspiracy dello stesso autore.'),
    'Wanted: Weapons of Fate is a trademark of its owners. This project is not affiliated with or endorsed by Activision, Treyarch, MGM, Danjaq or Microsoft.': (
        '007: Ein Quantum Trost ist eine Marke ihrer Inhaber. Dieses Projekt steht in keiner Verbindung zu '
        'Activision, Treyarch, MGM, Danjaq oder Microsoft und wird von ihnen nicht unterstützt.',
        "007 : Wanted: Weapons of Fate est une marque de ses propriétaires. Ce projet n'est ni affilié à Activision, "
        'Treyarch, MGM, Danjaq ou Microsoft, ni approuvé par eux.',
        'Wanted: Weapons of Fate es una marca de sus propietarios. Este proyecto no está afiliado a Activision, '
        'Treyarch, MGM, Danjaq ni Microsoft, ni cuenta con su respaldo.',
        'Wanted: Weapons of Fate è un marchio dei rispettivi proprietari. Questo progetto non è affiliato né '
        'approvato da Activision, Treyarch, MGM, Danjaq o Microsoft.'),
    # Toggle button group labels (27 Nov).
    'Detailed': ('Detailliert', 'Détaillé', 'Detallado', 'Dettagliato'),
    'Bilinear': ('Bilinear', 'Bilinéaire', 'Bilineal', 'Bilineare'),
    'Max': ('Max', 'Max', 'Máx.', 'Max'),
    'Hit markers': ('Treffermarkierungen', 'Marqueurs de touche', 'Marcadores de impacto', 'Indicatori di colpo'),
    'The mark at the crosshair when a shot hits an enemy. In multiplayer its sound still plays.': (
        'Die Markierung am Fadenkreuz, wenn ein Schuss einen Gegner trifft. Im Mehrspieler bleibt der Ton.',
        'La marque au réticule quand un tir touche un ennemi. En multijoueur, son bruit reste.',
        'La marca en la mira cuando un disparo alcanza a un enemigo. En multijugador su sonido se mantiene.',
        'Il segno sul mirino quando un colpo va a segno. In multigiocatore il suono resta.'),
    'The blur on distant or close things in cutscenes and when aiming. Off: everything stays sharp.': (
        'Die Unschärfe ferner oder naher Dinge in Zwischensequenzen und beim Zielen. Aus: alles bleibt scharf.',
        'Le flou des objets lointains ou proches dans les cinématiques et en visant. Désactivé : tout reste net.',
        'El desenfoque de lo lejano o cercano en las escenas y al apuntar. Desactivado: todo se ve nítido.',
        'La sfocatura degli oggetti lontani o vicini nelle scene e mirando. Disattivata: tutto resta nitido.'),
    'On': (
        'An',
        'Activé',
        'Activado',
        'Attivato'),
    'Original: the game blurs the view during takedowns. Off: never. On: always.': (
        'Standard: Das Spiel verwischt das Bild bei Takedowns. Aus: nie. An: immer.',
        'Standard : le jeu floute la vue pendant les éliminations. Désactivé : jamais. Activé : toujours.',
        'Estándar: el juego desenfoca la vista en los derribos. Desactivado: nunca. Activado: siempre.',
        'Standard: il gioco sfoca la visuale durante le eliminazioni. Disattivato: mai. Attivato: sempre.'),
    'Damage blur': (
        'Schadensunschärfe',
        'Flou de dégâts',
        'Desenfoque por daño',
        'Sfocatura da danno'),
    'The blur over the screen when Bond is hurt. Single player only.': (
        'Die Unschärfe über dem Bild, wenn Bond verletzt ist. Nur im Einzelspielermodus.',
        "Le flou sur l'écran quand Bond est blessé. Solo uniquement.",
        'El desenfoque de la pantalla cuando Bond está herido. Solo en un jugador.',
        "La sfocatura sullo schermo quando Bond è ferito. Solo giocatore singolo."),
    'The glow around lights and bright surfaces. Off: no glow; light rays stay.': (
        'Das Leuchten um Lichter und helle Flächen. Aus: kein Leuchten; Lichtstrahlen bleiben.',
        'La lueur autour des lumières et des surfaces claires. Désactivé : pas de lueur ; les rayons de lumière restent.',
        'El resplandor alrededor de luces y superficies brillantes. Desactivado: sin resplandor; los rayos de luz se mantienen.',
        'Il bagliore intorno a luci e superfici chiare. Disattivato: nessun bagliore; i raggi di luce restano.'),
    # Saves: the mission and difficulty from a save's header. Level and difficulty names are the game's own
    # (its Live presence and achievement strings).
    'Mission': (
        'Mission',
        'Mission',
        'Misión',
        'Missione'),
    'Difficulty': (
        'Schwierigkeit',
        'Difficulté',
        'Dificultad',
        'Difficoltà'),
    'Last save: {mission}': (
        'Letzter Spielstand: {mission}',
        'Dernière sauvegarde : {mission}',
        'Última partida guardada: {mission}',
        'Ultimo salvataggio: {mission}'),
    'New Recruit': (
        'Neuer Rekrut',
        'Recrue',
        'Nuevo recluta',
        'Nuova recluta'),
    'Field Operative': (
        'Feldagent',
        'Agent de terrain',
        'Agente de campo',
        'Agente sul campo'),
    'Agent': (
        'Agent',
        'Agent',
        'Agente',
        'Agente'),
    "White's Estate": (
        'Whites Anwesen',
        'Demeure de White',
        'Finca de White',
        'Tenuta di White'),
    'Siena': (
        'Siena',
        'Sienne',
        'Siena',
        'Siena'),
    'Siena Rooftops': (
        'Dächer von Siena',
        'Toits de Sienne',
        'Tejados de Siena',
        'Tetti di Siena'),
    'Opera House': (
        'Opernhaus',
        'Opéra',
        'Casa de la Ópera',
        "Teatro dell'opera"),
    'Sink Hole': (
        'Senke',
        'Gouffre',
        'Hundimiento',
        'Scavo'),
    'Shanty Town': (
        'Elendsviertel',
        'Bidonville',
        'Poblado chabolista',
        'Baraccopoli'),
    'Construction Site': (
        'Baustelle',
        'Chantier de construction',
        'Obras',
        'Cantiere edile'),
    'Science Center Exterior': (
        'Science Center, außen',
        'Extérieur Musée des Sciences',
        'Exterior del centro de ciencias',
        'Centro scientifico (esterno)'),
    'Science Center Interior': (
        'Science Center, innen',
        'Intérieur Musée des Sciences',
        'Interior del centro de ciencias',
        'Centro scientifico (interno)'),
    'Airport': (
        'Flughafen',
        'Aéroport',
        'Aeropuerto',
        'Aeroporto'),
    'Montenegro Train': (
        'Montenegro-Zug',
        'Train du Monténégro',
        'Tren de Montenegro',
        'Treno - Montenegro'),
    'Casino Royale': (
        'Casino Royale',
        'Casino Royale',
        'Casino Royale',
        'Casino Royale'),
    'Casino Poison': (
        'Casino Poison',
        'Empoisonnement',
        'Casino Poison',
        'Casino Poison'),
    'Barge': (
        'Boot',
        'Barge',
        'Barcaza',
        'Chiatta'),
    'Venice': (
        'Venedig',
        'Venise',
        'Venecia',
        'Venezia'),
    'Eco Hotel': (
        'Eco Hotel',
        'Eco Hotel',
        'Hotel Eco',
        'Eco-albergo'),
    'Haines Estate': (
        'Haines Anwesen',
        'Demeure de Haines',
        'Finca de Haines',
        'Tenuta di Haines'),
    # Multiplayer on its own (29 Nov).
    "Play MP starts multiplayer on its own; leaving it closes the game. MULTIPLAYER on the game's main menu works too: leaving it then returns to single player. System Link over your local network. Display and controller settings are shared with single player.": (
        '„Mehrspieler“ startet den Mehrspielermodus allein; beim Verlassen schließt sich das Spiel. MULTIPLAYER im Hauptmenü des Spiels geht auch: beim Verlassen kehrst du dann zum Einzelspieler zurück. System Link über dein lokales Netzwerk. Anzeige- und Controller-Einstellungen gelten auch für den Einzelspieler.',
        "« Multijoueur » lance le multijoueur seul ; le quitter ferme le jeu. MULTIJOUEUR dans le menu principal du jeu fonctionne aussi : le quitter ramène alors au mode solo. System Link sur votre réseau local. Les réglages d'affichage et de manette sont partagés avec le mode solo.",
        '«Multijugador» inicia el multijugador por sí solo; al salir se cierra el juego. MULTIJUGADOR en el menú principal del juego también funciona: al salir vuelves al modo un jugador. System Link en tu red local. Los ajustes de pantalla y mando se comparten con el modo un jugador.',
        '«Multigiocatore» avvia il multigiocatore da solo; uscendo il gioco si chiude. MULTIGIOCATORE nel menu principale del gioco funziona comunque: uscendo si torna al giocatore singolo. System Link sulla rete locale. Le impostazioni di schermo e controller sono condivise con il giocatore singolo.'),
    # Strings that had no translation (user, 29 Nov: the shader cache buttons; the rest found by a scan).
    'Clear and rebuild': (
        'Leeren und neu erstellen',
        'Vider et reconstruire',
        'Vaciar y reconstruir',
        'Svuota e ricrea'),
    '65 is the original.': (
        '65 ist der Standardwert.',
        '65 est la valeur standard.',
        '65 es el valor estándar.',
        '65 è il valore standard.'),
    'Already installed? Locate wwof.exe...': (
        'Schon installiert? wwof.exe suchen...',
        'Déjà installé ? Localiser wwof.exe...',
        '¿Ya instalado? Buscar wwof.exe...',
        'Già installato? Trova wwof.exe...'),
    'Black and white stay as they are.': (
        'Schwarz und Weiß bleiben, wie sie sind.',
        'Le noir et le blanc restent tels quels.',
        'El negro y el blanco no cambian.',
        'Il nero e il bianco restano invariati.'),
    'Controller vibration': (
        'Controller-Vibration',
        'Vibration de la manette',
        'Vibración del mando',
        'Vibrazione del controller'),
    "Couldn't delete {folder}: {error}\nIs the game still running?": (
        '{folder} konnte nicht gelöscht werden: {error}\nLäuft das Spiel noch?',
        'Impossible de supprimer {folder} : {error}\nLe jeu est-il encore lancé ?',
        'No se pudo eliminar {folder}: {error}\n¿Sigue abierto el juego?',
        'Impossibile eliminare {folder}: {error}\nIl gioco è ancora in esecuzione?'),
    'Delete the shader cache? The next start builds it again (a few seconds longer).': (
        'Shader-Cache löschen? Der nächste Start erstellt ihn neu (ein paar Sekunden länger).',
        'Supprimer le cache des shaders ? Le prochain démarrage le reconstruit (quelques secondes de plus).',
        '¿Eliminar la caché de shaders? El próximo inicio la vuelve a crear (unos segundos más).',
        'Eliminare la cache degli shader? Il prossimo avvio la ricrea (qualche secondo in più).'),
    'Game started.': (
        'Spiel gestartet.',
        'Jeu lancé.',
        'Juego iniciado.',
        'Gioco avviato.'),
    'How the picture is scaled to your screen. FSR 1 upscales with sharper edges than bilinear: best with a render resolution below the output (e.g. 1440p on a 4K screen).': (
        'Wie das Bild auf deinen Bildschirm skaliert wird. FSR 1 skaliert mit schärferen Kanten als bilinear: am besten mit einer Renderauflösung unter der Ausgabe (z. B. 1440p auf einem 4K-Bildschirm).',
        "Comment l'image est mise à l'échelle de votre écran. FSR 1 agrandit avec des contours plus nets que le bilinéaire : idéal avec une résolution de rendu inférieure à la sortie (par ex. 1440p sur un écran 4K).",
        'Cómo se escala la imagen a tu pantalla. FSR 1 escala con bordes más nítidos que el bilineal: mejor con una resolución de renderizado inferior a la de salida (p. ej., 1440p en una pantalla 4K).',
        "Come l'immagine viene adattata allo schermo. FSR 1 ingrandisce con bordi più nitidi del bilineare: ideale con una risoluzione di rendering inferiore a quella di uscita (es. 1440p su uno schermo 4K)."),
    'Invert mouse up/down': (
        'Maus oben/unten umkehren',
        'Inverser la souris haut/bas',
        'Invertir ratón arriba/abajo',
        'Inverti mouse su/giù'),
    "Keeps floors and walls sharp at an angle. The HUD and text keep the game's own filtering.": (
        'Hält Böden und Wände auch schräg scharf. HUD und Text behalten die Filterung des Spiels.',
        'Garde les sols et les murs nets vus en biais. Le HUD et le texte gardent le filtrage du jeu.',
        'Mantiene nítidos suelos y paredes en ángulo. El HUD y el texto conservan el filtrado del juego.',
        'Mantiene nitidi pavimenti e pareti visti di sbieco. HUD e testo mantengono il filtro del gioco.'),
    'Locate wwof.exe': (
        'wwof.exe suchen',
        'Localiser wwof.exe',
        'Buscar wwof.exe',
        'Trova wwof.exe'),
    'Off can smooth heavy scenes at 60 FPS, with some tearing.': (
        'Aus kann schwere Szenen bei 60 FPS flüssiger machen, mit etwas Tearing.',
        "Désactivé peut fluidifier les scènes chargées à 60 FPS, avec un peu de déchirement d'image.",
        'Desactivado puede suavizar escenas exigentes a 60 FPS, con algo de tearing.',
        "Disattivato può rendere più fluide le scene pesanti a 60 FPS, con un po' di tearing."),
    "On top of the game's own; raise it if the camera or Bond drifts on his own. 0: the game's alone.": (
        'Zusätzlich zu der des Spiels; erhöhen, wenn Kamera oder Bond von selbst driften. 0: nur die des Spiels.',
        'En plus de celle du jeu ; augmentez-la si la caméra ou Bond dérive tout seul. 0 : celle du jeu seule.',
        'Además de la del juego; súbela si la cámara o Bond se desplazan solos. 0: solo la del juego.',
        'In aggiunta a quella del gioco; aumentala se la telecamera o Bond si muovono da soli. 0: solo quella del gioco.'),
    'Save settings': (
        'Einstellungen speichern',
        'Enregistrer les réglages',
        'Guardar ajustes',
        'Salva impostazioni'),
    "Shader cache cleared: it's built again at the next start.": (
        'Shader-Cache geleert: Er wird beim nächsten Start neu erstellt.',
        'Cache des shaders vidé : il sera reconstruit au prochain démarrage.',
        'Caché de shaders vaciada: se vuelve a crear en el próximo inicio.',
        'Cache degli shader svuotata: verrà ricreata al prossimo avvio.'),
    'The game draws at 720p; the render resolution is what the native renderer draws it at. Output resolution is the size of the picture on your screen.': (
        'Das Spiel zeichnet in 720p; die Renderauflösung ist die, in der der native Renderer es zeichnet. Die Ausgabeauflösung ist die Größe des Bildes auf deinem Bildschirm.',
        "Le jeu dessine en 720p ; la résolution de rendu est celle utilisée par le moteur de rendu natif. La résolution de sortie est la taille de l'image à l'écran.",
        'El juego dibuja a 720p; la resolución de renderizado es la que usa el renderizador nativo. La resolución de salida es el tamaño de la imagen en tu pantalla.',
        "Il gioco disegna a 720p; la risoluzione di rendering è quella usata dal renderer nativo. La risoluzione di uscita è la dimensione dell'immagine sullo schermo."),
    "The game's voices, subtitles and text. The achievement names follow it too.": (
        'Stimmen, Untertitel und Texte des Spiels. Die Erfolgsnamen folgen ihr auch.',
        'Les voix, sous-titres et textes du jeu. Les noms des succès suivent aussi.',
        'Las voces, subtítulos y textos del juego. Los nombres de los logros también.',
        'Voci, sottotitoli e testi del gioco. Anche i nomi degli obiettivi la seguono.'),
    "The native renderer (rexgpu-native) isn't next to wwof.exe. Reinstall to rebuild the game.": (
        'Der native Renderer (rexgpu-native) liegt nicht neben wwof.exe. Neu installieren, um das Spiel neu zu erstellen.',
        "Le moteur de rendu natif (rexgpu-native) n'est pas à côté de wwof.exe. Réinstallez pour reconstruire le jeu.",
        'El renderizador nativo (rexgpu-native) no está junto a wwof.exe. Reinstala para reconstruir el juego.',
        'Il renderer nativo (rexgpu-native) non è accanto a wwof.exe. Reinstalla per ricreare il gioco.'),
    "The shader cache is already empty: it's built at the next start.": (
        'Der Shader-Cache ist bereits leer: Er wird beim nächsten Start erstellt.',
        'Le cache des shaders est déjà vide : il sera créé au prochain démarrage.',
        'La caché de shaders ya está vacía: se crea en el próximo inicio.',
        'La cache degli shader è già vuota: verrà creata al prossimo avvio.'),
    "The shaders are built from the game's files at the first start, so levels don't pop in on their first visit. Clearing makes the next start build them again (a few seconds longer).": (
        'Die Shader werden beim ersten Start aus den Spieldateien erstellt, damit Level beim ersten Besuch nicht nachladen. Leeren lässt den nächsten Start sie neu erstellen (ein paar Sekunden länger).',
        "Les shaders sont créés à partir des fichiers du jeu au premier démarrage, pour que les niveaux ne s'affichent pas par à-coups à la première visite. Vider oblige le prochain démarrage à les recréer (quelques secondes de plus).",
        'Los shaders se crean a partir de los archivos del juego en el primer inicio, para que los niveles no aparezcan a trozos en la primera visita. Vaciar hace que el próximo inicio los vuelva a crear (unos segundos más).',
        'Gli shader vengono creati dai file del gioco al primo avvio, così i livelli non compaiono a scatti alla prima visita. Svuotare li fa ricreare al prossimo avvio (qualche secondo in più).'),
    'Upscaling': (
        'Hochskalierung',
        "Mise à l'échelle",
        'Escalado',
        'Upscaling'),
    'V-sync': (
        'V-Sync',
        'V-sync',
        'V-sync',
        'V-sync'),
    'The build finished but wwof.exe wasn\'t produced. Click "Open log" for details.': (
        'Der Build ist fertig, aber wwof.exe wurde nicht erstellt. Klicke auf „Log öffnen“ für Details.',
        "La compilation est terminée mais wwof.exe n'a pas été créé. Cliquez sur « Ouvrir le journal » pour les détails.",
        'La compilación terminó pero no se creó wwof.exe. Haz clic en «Abrir registro» para ver los detalles.',
        'La compilazione è terminata ma wwof.exe non è stato creato. Fai clic su «Apri il log» per i dettagli.'),
    'This disc image is a different game (title ID {id}).\nThis installer needs Wanted: Weapons of Fate (title ID 575207DA).': (
        'Dieses Disc-Image ist ein anderes Spiel (Titel-ID {id}).\nDieser Installer braucht 007: Ein Quantum Trost (Titel-ID 575207DA).',
        'Cette image disque est un autre jeu (ID de titre {id}).\nCet installateur a besoin de 007 : Wanted: Weapons of Fate (ID de titre 575207DA).',
        'Esta imagen de disco es otro juego (ID de título {id}).\nEste instalador necesita Wanted: Weapons of Fate (ID de título 575207DA).',
        'Questa immagine disco è un altro gioco (ID titolo {id}).\nQuesto installer richiede Wanted: Weapons of Fate (ID titolo 575207DA).'),
    # The Linux installer (29 Nov).
    'CMake {version} or newer': (
        'CMake {version} oder neuer',
        'CMake {version} ou plus récent',
        'CMake {version} o posterior',
        'CMake {version} o successivo'),
    'Clang {version} or newer': (
        'Clang {version} oder neuer',
        'Clang {version} ou plus récent',
        'Clang {version} o posterior',
        'Clang {version} o successivo'),
    'Some build tools are missing: {missing}.\n\nInstall them, for example with:\n{command}\n\nthen click Install again.': (
        'Einige Build-Werkzeuge fehlen: {missing}.\n\nInstalliere sie, zum Beispiel mit:\n{command}\n\nund klicke dann erneut auf Installieren.',
        'Des outils de compilation manquent : {missing}.\n\nInstallez-les, par exemple avec :\n{command}\n\npuis cliquez à nouveau sur Installer.',
        'Faltan algunas herramientas de compilación: {missing}.\n\nInstálalas, por ejemplo con:\n{command}\n\ny vuelve a hacer clic en Instalar.',
        'Mancano alcuni strumenti di compilazione: {missing}.\n\nInstallali, ad esempio con:\n{command}\n\npoi fai di nuovo clic su Installa.'),
    'The ReXGlue SDK is missing bin/rexglue.': (
        'Im ReXGlue-SDK fehlt bin/rexglue.',
        'Il manque bin/rexglue dans le SDK ReXGlue.',
        'Al SDK de ReXGlue le falta bin/rexglue.',
        'Nel SDK ReXGlue manca bin/rexglue.'),
    'The build finished but the game program (qos) wasn\'t produced. Click "Open log" for details.': (
        'Der Build ist fertig, aber das Spielprogramm (qos) wurde nicht erstellt. Klicke auf „Log öffnen“ für Details.',
        "La compilation est terminée mais le programme du jeu (qos) n'a pas été créé. Cliquez sur « Ouvrir le journal » pour les détails.",
        'La compilación terminó pero no se creó el programa del juego (qos). Haz clic en «Abrir registro» para ver los detalles.',
        'La compilazione è terminata ma il programma del gioco (qos) non è stato creato. Fai clic su «Apri il log» per i dettagli.'),
    'The installer reads your ISO and builds the game on this PC. It needs Clang, CMake, Ninja and a few development libraries: if any are missing, it tells you which packages to install.': (
        'Der Installer liest deine ISO und erstellt das Spiel auf diesem PC. Er braucht Clang, CMake, Ninja und einige Entwicklungsbibliotheken: Fehlt etwas, sagt er dir, welche Pakete du installieren musst.',
        "L'installateur lit votre ISO et compile le jeu sur ce PC. Il a besoin de Clang, CMake, Ninja et de quelques bibliothèques de développement : s'il en manque, il vous indique les paquets à installer.",
        'El instalador lee tu ISO y compila el juego en este PC. Necesita Clang, CMake, Ninja y algunas bibliotecas de desarrollo: si falta alguna, te dice qué paquetes instalar.',
        "L'installer legge la tua ISO e compila il gioco su questo PC. Servono Clang, CMake, Ninja e alcune librerie di sviluppo: se ne manca qualcuna, ti dice quali pacchetti installare."),
    'a C++ library with C++23 <format> (libstdc++ 13 or newer: e.g. the g++-13 or libstdc++-13-dev package)': (
        'eine C++-Bibliothek mit C++23-<format> (libstdc++ 13 oder neuer: z. B. das Paket g++-13 oder libstdc++-13-dev)',
        'une bibliothèque C++ avec <format> de C++23 (libstdc++ 13 ou plus récent : par ex. le paquet g++-13 ou libstdc++-13-dev)',
        'una biblioteca de C++ con <format> de C++23 (libstdc++ 13 o posterior: p. ej., el paquete g++-13 o libstdc++-13-dev)',
        'una libreria C++ con <format> di C++23 (libstdc++ 13 o successiva: ad es. il pacchetto g++-13 o libstdc++-13-dev)'),
    'the {module} development files': (
        'die Entwicklungsdateien von {module}',
        'les fichiers de développement de {module}',
        'los archivos de desarrollo de {module}',
        'i file di sviluppo di {module}'),
    # Cheats (30 Nov).
    'Cheats': (
        'Cheats',
        'Codes de triche',
        'Trucos',
        'Trucchi'),
    'No death': (
        'Kein Tod',
        'Pas de mort',
        'Sin muerte',
        'Niente morte'),
    'God mode': (
        'Gottmodus',
        'Mode Dieu',
        'Modo dios',
        'Modalità Dio'),
    'Infinite ammo': (
        'Unendliche Munition',
        'Munitions infinies',
        'Munición infinita',
        'Munizioni infinite'),
    'Enemies ignore you': (
        'Gegner ignorieren dich',
        'Les ennemis vous ignorent',
        'Los enemigos te ignoran',
        'I nemici ti ignorano'),
    "Single player only. While any cheat is on, achievements can't be earned.": (
        'Nur Einzelspieler. Solange ein Cheat an ist, gibt es keine Erfolge.',
        "Solo uniquement. Tant qu'un code est actif, aucun succès ne peut être obtenu.",
        'Solo un jugador. Mientras haya un truco activo, no se pueden conseguir logros.',
        'Solo giocatore singolo. Finché un trucco è attivo, non si possono ottenere obiettivi.'),
    "Bond still takes damage and the screen still shows it, but his health never runs out.": (
        'Bond nimmt weiter Schaden und der Bildschirm zeigt ihn, aber seine Gesundheit geht nie ganz aus.',
        "Bond subit toujours des dégâts et l'écran les montre, mais sa santé ne s'épuise jamais.",
        'Bond sigue recibiendo daño y la pantalla lo muestra, pero su salud nunca se agota.',
        'Bond subisce ancora danni e lo schermo li mostra, ma la sua salute non si esaurisce mai.'),
    "Bond takes no damage at all, from anything.": (
        'Bond nimmt überhaupt keinen Schaden, durch nichts.',
        'Bond ne subit aucun dégât, quelle que soit la source.',
        'Bond no recibe ningún daño, venga de donde venga.',
        'Bond non subisce alcun danno, da nessuna fonte.'),
    "Firing never uses up ammo, so there's no need to pick any up.": (
        'Schießen verbraucht keine Munition, Aufsammeln ist also nicht nötig.',
        "Tirer ne consomme jamais de munitions : inutile d'en ramasser.",
        'Disparar nunca gasta munición, así que no hace falta recoger más.',
        'Sparare non consuma mai munizioni, quindi non serve raccoglierne.'),
    "Enemies don't see or attack Bond. Scripted moments can still make them react.": (
        'Gegner sehen und greifen Bond nicht an. Geskriptete Momente können sie trotzdem reagieren lassen.',
        "Les ennemis ne voient pas Bond et ne l'attaquent pas. Les moments scriptés peuvent quand même les faire réagir.",
        'Los enemigos no ven ni atacan a Bond. Los momentos guionizados aún pueden hacerlos reaccionar.',
        'I nemici non vedono né attaccano Bond. I momenti scriptati possono comunque farli reagire.'),
    'Hotkeys': (
        'Tastenkürzel',
        'Raccourcis',
        'Atajos',
        'Tasti rapidi'),
    'These switches make a hotkey work in game; the hotkey turns the cheat on and off while you play.': (
        'Diese Schalter aktivieren ein Tastenkürzel im Spiel; damit schaltest du den Cheat beim Spielen ein und aus.',
        'Ces interrupteurs activent un raccourci en jeu ; il active et désactive le code pendant la partie.',
        'Estos interruptores activan un atajo en el juego; con él activas y desactivas el truco mientras juegas.',
        'Questi interruttori attivano un tasto rapido in gioco; con esso attivi e disattivi il trucco mentre giochi.'),
    'No-clip': (
        'No-Clip',
        'No-clip',
        'Atravesar paredes',
        'No-clip'),
    'Fly anywhere, through walls and floors. Press F5, or click both sticks together, to turn it on and off.': (
        'Überallhin fliegen, durch Wände und Böden. F5 drücken oder beide Sticks zusammen klicken, um es ein- und auszuschalten.',
        "Volez partout, à travers murs et sols. Appuyez sur F5, ou cliquez les deux sticks ensemble, pour l'activer et le désactiver.",
        'Vuela a cualquier parte, a través de paredes y suelos. Pulsa F5, o haz clic con los dos sticks a la vez, para activarlo y desactivarlo.',
        'Vola ovunque, attraverso muri e pavimenti. Premi F5, o clicca insieme entrambi gli stick, per attivarlo e disattivarlo.'),
    'Slow motion': (
        'Zeitlupe',
        'Ralenti',
        'Cámara lenta',
        'Rallentatore'),
    'Press F6, or right on the D-pad, to slow the game down and back. While this is on, right on the D-pad no longer changes the grenade type (left still does).': (
        'F6 oder rechts auf dem Steuerkreuz drücken, um das Spiel zu verlangsamen und zurück. Solange dies an ist, wechselt rechts auf dem Steuerkreuz nicht mehr die Granatenart (links schon).',
        "Appuyez sur F6, ou à droite sur la croix, pour ralentir le jeu puis revenir. Tant que c'est activé, droite sur la croix ne change plus le type de grenade (gauche, si).",
        'Pulsa F6, o derecha en la cruceta, para ralentizar el juego y volver. Mientras esté activado, derecha en la cruceta ya no cambia el tipo de granada (izquierda sí).',
        'Premi F6, o destra sulla croce direzionale, per rallentare il gioco e tornare. Finché è attivo, destra sulla croce non cambia più il tipo di granata (sinistra sì).'),
    'Slow motion speed': (
        'Zeitlupen-Tempo',
        'Vitesse du ralenti',
        'Velocidad de cámara lenta',
        'Velocità del rallentatore'),
    "Couldn't write the game's settings file, {name} ({error}). Is the game already running?": (
        'Die Einstellungsdatei des Spiels, {name}, konnte nicht geschrieben werden ({error}). Läuft das Spiel bereits?',
        "Impossible d'écrire le fichier de réglages du jeu, {name} ({error}). Le jeu est-il déjà lancé ?",
        'No se pudo escribir el archivo de ajustes del juego, {name} ({error}). ¿Ya está abierto el juego?',
        'Impossibile scrivere il file delle impostazioni del gioco, {name} ({error}). Il gioco è già in esecuzione?'),
    "Kept from the game's settings file: {names}": (
        'Aus der Einstellungsdatei des Spiels übernommen: {names}',
        'Conservé du fichier de réglages du jeu : {names}',
        'Conservado del archivo de ajustes del juego: {names}',
        'Mantenuto dal file delle impostazioni del gioco: {names}'),
    "wwof.exe isn't the game this install built: it's {found}, the install is {expected}. It may have been copied from another install. Reinstall to rebuild it.": (
        'wwof.exe ist nicht das Spiel, das diese Installation erstellt hat: Es ist {found}, die Installation ist {expected}. Es wurde vielleicht aus einer anderen Installation kopiert. Installiere neu, um es neu zu erstellen.',
        "wwof.exe n'est pas le jeu compilé par cette installation : c'est {found}, l'installation est {expected}. Il a peut-être été copié depuis une autre installation. Réinstallez pour le recompiler.",
        'wwof.exe no es el juego que compiló esta instalación: es {found} y la instalación es {expected}. Puede que se haya copiado de otra instalación. Reinstala para volver a compilarlo.',
        "wwof.exe non è il gioco compilato da questa installazione: è {found}, l'installazione è {expected}. Potrebbe essere stato copiato da un'altra installazione. Reinstalla per ricompilarlo."),
    'an older build': (
        'ein älterer Build',
        'une version plus ancienne',
        'una versión anterior',
        'una versione precedente'),
    "Use the launcher's settings": (
        'Einstellungen des Launchers verwenden',
        'Utiliser les réglages du lanceur',
        'Usar los ajustes del lanzador',
        'Usa le impostazioni del launcher'),
    "Set in wwof.toml, which the game uses: {values}. Click this setting to use the launcher's value again.": (
        'In wwof.toml gesetzt, das Spiel verwendet: {values}. Klicke auf diese Einstellung, um wieder den Wert des Launchers zu verwenden.',
        'Défini dans wwof.toml, que le jeu utilise : {values}. Cliquez sur ce réglage pour utiliser à nouveau la valeur du lanceur.',
        'Definido en wwof.toml, que es lo que usa el juego: {values}. Haz clic en este ajuste para volver a usar el valor del lanzador.',
        'Impostato in wwof.toml, che il gioco usa: {values}. Fai clic su questa impostazione per usare di nuovo il valore del launcher.'),
    "wwof.exe isn't the game this install built, so settings and fixes may not match.\n\nPlay anyway? (Reinstall now to rebuild it.)": (
        'wwof.exe ist nicht das Spiel, das diese Installation erstellt hat, daher passen Einstellungen und Korrekturen eventuell nicht.\n\nTrotzdem spielen? (Jetzt neu installieren, um es neu zu erstellen.)',
        "wwof.exe n'est pas le jeu compilé par cette installation, les réglages et correctifs peuvent donc ne pas correspondre.\n\nJouer quand même ? (Réinstallez maintenant pour le recompiler.)",
        'wwof.exe no es el juego que compiló esta instalación, así que los ajustes y correcciones pueden no coincidir.\n\n¿Jugar de todos modos? (Reinstala ahora para volver a compilarlo.)',
        'wwof.exe non è il gioco compilato da questa installazione, quindi impostazioni e correzioni potrebbero non corrispondere.\n\nGiocare comunque? (Reinstalla ora per ricompilarlo.)'),
    'This location is inside another install or build folder:\n{outer}\n\nThe game would be built in a folder deep inside it, easy to mix up with the one already there. Install into a new, empty folder instead, for example {folder}.\n\nInstall here anyway?': (
        'Dieser Ort liegt in einem anderen Installations- oder Build-Ordner:\n{outer}\n\nDas Spiel würde in einem Ordner tief darin erstellt und leicht mit dem schon vorhandenen verwechselt. Installiere stattdessen in einen neuen, leeren Ordner, zum Beispiel {folder}.\n\nTrotzdem hier installieren?',
        "Cet emplacement se trouve dans un autre dossier d'installation ou de compilation :\n{outer}\n\nLe jeu serait compilé dans un dossier très profond à l'intérieur, facile à confondre avec celui déjà présent. Installez plutôt dans un nouveau dossier vide, par exemple {folder}.\n\nInstaller ici quand même ?",
        'Esta ubicación está dentro de otra carpeta de instalación o de compilación:\n{outer}\n\nEl juego se compilaría en una carpeta muy dentro de ella, fácil de confundir con la que ya hay. Instala en una carpeta nueva y vacía, por ejemplo {folder}.\n\n¿Instalar aquí de todos modos?',
        "Questa posizione è dentro un'altra cartella di installazione o di compilazione:\n{outer}\n\nIl gioco verrebbe compilato in una cartella molto annidata al suo interno, facile da confondere con quella già presente. Installa invece in una cartella nuova e vuota, ad esempio {folder}.\n\nInstallare qui comunque?"),
    "This location's path is long ({length} characters). The build makes folders deep inside it, and paths that long can make it fail. A shorter location is safer, for example {folder}.\n\nInstall here anyway?": (
        'Der Pfad dieses Orts ist lang ({length} Zeichen). Der Build legt tief darin Ordner an, und so lange Pfade können ihn scheitern lassen. Ein kürzerer Ort ist sicherer, zum Beispiel {folder}.\n\nTrotzdem hier installieren?',
        "Le chemin de cet emplacement est long ({length} caractères). La compilation crée des dossiers très profonds à l'intérieur, et des chemins aussi longs peuvent la faire échouer. Un emplacement plus court est plus sûr, par exemple {folder}.\n\nInstaller ici quand même ?",
        'La ruta de esta ubicación es larga ({length} caracteres). La compilación crea carpetas muy dentro de ella, y rutas tan largas pueden hacer que falle. Una ubicación más corta es más segura, por ejemplo {folder}.\n\n¿Instalar aquí de todos modos?',
        'Il percorso di questa posizione è lungo ({length} caratteri). La compilazione crea cartelle molto annidate al suo interno e percorsi così lunghi possono farla fallire. Una posizione più corta è più sicura, ad esempio {folder}.\n\nInstallare qui comunque?'),
    'Game settings file (wwof.toml)': (
        'Einstellungsdatei des Spiels (wwof.toml)',
        'Fichier de réglages du jeu (wwof.toml)',
        'Archivo de ajustes del juego (wwof.toml)',
        'File delle impostazioni del gioco (wwof.toml)'),
    "A setting changed in wwof.toml or in the game's debug menu is kept until you change it here; the setting shows a note while it is. This puts all of the launcher's settings back into it (and qosmp.toml) at the next Play.": (
        'Eine in wwof.toml oder im Debug-Menü des Spiels geänderte Einstellung bleibt erhalten, bis du sie hier änderst; solange zeigt die Einstellung einen Hinweis. Dies schreibt beim nächsten Spielen wieder alle Einstellungen des Launchers hinein (und in qosmp.toml).',
        "Un réglage modifié dans wwof.toml ou dans le menu de débogage du jeu est conservé jusqu'à ce que vous le changiez ici ; le réglage affiche alors une note. Ceci y remet tous les réglages du lanceur (et dans qosmp.toml) au prochain lancement.",
        'Un ajuste cambiado en wwof.toml o en el menú de depuración del juego se mantiene hasta que lo cambies aquí; mientras tanto, el ajuste muestra una nota. Esto vuelve a poner todos los ajustes del lanzador en él (y en qosmp.toml) la próxima vez que juegues.',
        "Un'impostazione modificata in wwof.toml o nel menu di debug del gioco resta finché non la cambi qui; nel frattempo l'impostazione mostra una nota. Questo vi rimette tutte le impostazioni del launcher (e in qosmp.toml) alla prossima partita."),
    "At the next Play, all of the launcher's settings go into wwof.toml and qosmp.toml, replacing settings changed there or in the game's debug menu.": (
        'Beim nächsten Spielen kommen alle Einstellungen des Launchers in wwof.toml und qosmp.toml und ersetzen dort oder im Debug-Menü des Spiels geänderte Einstellungen.',
        'Au prochain lancement, tous les réglages du lanceur iront dans wwof.toml et qosmp.toml, remplaçant ceux modifiés là ou dans le menu de débogage du jeu.',
        'La próxima vez que juegues, todos los ajustes del lanzador irán a wwof.toml y qosmp.toml y sustituirán los cambiados allí o en el menú de depuración del juego.',
        'Alla prossima partita tutte le impostazioni del launcher andranno in wwof.toml e qosmp.toml, sostituendo quelle modificate lì o nel menu di debug del gioco.'),
    "{count} at the game's defaults (left out of the game's settings file).": (
        '{count} auf den Standardwerten des Spiels (nicht in der Einstellungsdatei des Spiels).',
        '{count} aux valeurs par défaut du jeu (absents du fichier de réglages du jeu).',
        '{count} con los valores predeterminados del juego (no están en el archivo de ajustes del juego).',
        '{count} ai valori predefiniti del gioco (assenti dal file delle impostazioni del gioco).'),
    'Detailed logs': (
        'Ausführliche Logs',
        'Journaux détaillés',
        'Registros detallados',
        'Log dettagliati'),
    "The renderer's status lines every 10 seconds instead of every minute. Turn on when a developer asks for logs. Each start begins a new log; the one before is kept as game.previous.log.": (
        'Die Statuszeilen des Renderers alle 10 Sekunden statt jede Minute. Einschalten, wenn ein Entwickler um Logs bittet. Jeder Start beginnt ein neues Log; das vorherige bleibt als game.previous.log erhalten.',
        "Les lignes d'état du moteur de rendu toutes les 10 secondes au lieu de chaque minute. À activer quand un développeur demande des journaux. Chaque lancement commence un nouveau journal ; le précédent est conservé sous game.previous.log.",
        'Las líneas de estado del renderizador cada 10 segundos en lugar de cada minuto. Actívalo cuando un desarrollador pida registros. Cada inicio empieza un registro nuevo; el anterior se guarda como game.previous.log.',
        "Le righe di stato del renderer ogni 10 secondi invece che ogni minuto. Attivalo quando uno sviluppatore chiede i log. Ogni avvio inizia un nuovo log; quello precedente resta come game.previous.log."),
    '1  Choose your game disc image (or an extracted game folder)': (
        '1  Wähle dein Disc-Abbild des Spiels (oder einen entpackten Spielordner)',
        "1  Choisissez l'image disque du jeu (ou un dossier du jeu déjà extrait)",
        '1  Elige la imagen de disco del juego (o una carpeta del juego ya extraída)',
        "1  Scegli l'immagine disco del gioco (o una cartella del gioco già estratta)"),
    'Folder...': (
        'Ordner...',
        'Dossier...',
        'Carpeta...',
        'Cartella...'),
    'Choose the folder you extracted the game into (it has default.xex)': (
        'Wähle den Ordner, in den du das Spiel entpackt hast (er enthält default.xex)',
        'Choisissez le dossier dans lequel vous avez extrait le jeu (il contient default.xex)',
        'Elige la carpeta en la que extrajiste el juego (contiene default.xex)',
        'Scegli la cartella in cui hai estratto il gioco (contiene default.xex)'),
    'This folder has no default.xex. Choose the folder you extracted the game disc into (it has default.xex and the english folder), or your .iso file.': (
        'Dieser Ordner enthält keine default.xex. Wähle den Ordner, in den du die Spiel-Disc entpackt hast (er enthält default.xex und den Ordner english), oder deine .iso-Datei.',
        "Ce dossier ne contient pas de default.xex. Choisissez le dossier dans lequel vous avez extrait le disque du jeu (il contient default.xex et le dossier english), ou votre fichier .iso.",
        'Esta carpeta no tiene default.xex. Elige la carpeta en la que extrajiste el disco del juego (contiene default.xex y la carpeta english) o tu archivo .iso.',
        'Questa cartella non contiene default.xex. Scegli la cartella in cui hai estratto il disco del gioco (contiene default.xex e la cartella english) o il tuo file .iso.'),
    "Choose your game's .iso file (or extracted game folder) first.": (
        'Wähle zuerst die .iso-Datei deines Spiels (oder den entpackten Spielordner).',
        "Choisissez d'abord le fichier .iso de votre jeu (ou le dossier du jeu extrait).",
        'Elige primero el archivo .iso de tu juego (o la carpeta del juego extraída).',
        'Scegli prima il file .iso del gioco (o la cartella del gioco estratta).'),
    'Choose your ISO (or game folder), then click Install.': (
        'Wähle deine ISO (oder deinen Spielordner) und klicke dann auf Installieren.',
        'Choisissez votre ISO (ou le dossier du jeu), puis cliquez sur Installer.',
        'Elige tu ISO (o la carpeta del juego) y luego haz clic en Instalar.',
        'Scegli la tua ISO (o la cartella del gioco), poi fai clic su Installa.'),
    'Copying game files...': (
        'Kopiere Spieldateien...',
        'Copie des fichiers du jeu...',
        'Copiando los archivos del juego...',
        'Copia dei file di gioco...'),
    'Copying game files... {percent}%': (
        'Kopiere Spieldateien... {percent} %',
        'Copie des fichiers du jeu... {percent} %',
        'Copiando los archivos del juego... {percent} %',
        'Copia dei file di gioco... {percent}%'),
    "Couldn't copy {file} from the game folder.": (
        '{file} konnte nicht aus dem Spielordner kopiert werden.',
        'Impossible de copier {file} depuis le dossier du jeu.',
        'No se pudo copiar {file} desde la carpeta del juego.',
        'Impossibile copiare {file} dalla cartella del gioco.'),
    "The chosen game folder is the install's own game folder, and it's incomplete. Choose your disc image or another copy of the game.": (
        'Der gewählte Spielordner ist der Spielordner dieser Installation, und er ist unvollständig. Wähle dein Disc-Abbild oder eine andere Kopie des Spiels.',
        "Le dossier choisi est le dossier du jeu de cette installation, et il est incomplet. Choisissez votre image disque ou une autre copie du jeu.",
        'La carpeta elegida es la carpeta del juego de esta instalación y está incompleta. Elige tu imagen de disco u otra copia del juego.',
        "La cartella scelta è la cartella di gioco di questa installazione ed è incompleta. Scegli l'immagine disco o un'altra copia del gioco."),
    "Pick a speed to turn it on. Press F6, or right on the D-pad, to slow the game down to it and back. While it's on, right on the D-pad no longer changes the grenade type (left still does).": (
        'Wähle ein Tempo, um sie einzuschalten. F6 oder rechts auf dem Steuerkreuz drücken, um das Spiel darauf zu verlangsamen und zurück. Solange sie an ist, wechselt rechts auf dem Steuerkreuz nicht mehr die Granatenart (links schon).',
        "Choisissez une vitesse pour l'activer. Appuyez sur F6, ou à droite sur la croix, pour ralentir le jeu à cette vitesse puis revenir. Tant que c'est activé, droite sur la croix ne change plus le type de grenade (gauche, si).",
        'Elige una velocidad para activarla. Pulsa F6, o derecha en la cruceta, para ralentizar el juego a esa velocidad y volver. Mientras esté activada, derecha en la cruceta ya no cambia el tipo de granada (izquierda sí).',
        'Scegli una velocità per attivarlo. Premi F6, o destra sulla croce direzionale, per rallentare il gioco a quella velocità e tornare. Finché è attivo, destra sulla croce non cambia più il tipo di granata (sinistra sì).'),
    'Disc: {edition} (media ID {id})': (
        'Disc: {edition} (Medien-ID {id})',
        'Disque : {edition} (ID de média {id})',
        'Disco: {edition} (ID de medio {id})',
        'Disco: {edition} (ID supporto {id})',
    ),
    'Region-free English disc': (
        'Regionsfreie englische Disc',
        'Disque anglais sans zone',
        'Disco en inglés sin región',
        'Disco inglese senza regione',
    ),
    'Italian disc': (
        'Italienische Disc',
        'Disque italien',
        'Disco italiano',
        'Disco italiano',
    ),
    'German disc': (
        'Deutsche Disc',
        'Disque allemand',
        'Disco alemán',
        'Disco tedesco',
    ),
    'Spanish disc': (
        'Spanische Disc',
        'Disque espagnol',
        'Disco español',
        'Disco spagnolo',
    ),
    'Japanese disc': (
        'Japanische Disc',
        'Disque japonais',
        'Disco japonés',
        'Disco giapponese',
    ),
    'Your disc has the game in {language} only.': (
        'Auf deiner Disc ist das Spiel nur auf {language}.',
        "Votre disque ne contient le jeu qu'en {language}.",
        'Tu disco solo tiene el juego en {language}.',
        'Il tuo disco contiene il gioco solo in {language}.',
    ),
    'Japanese': (
        'Japanisch',
        'Japonais',
        'Japonés',
        'Giapponese',
    ),
    'This folder has no default.xex. Choose the folder you extracted the game disc into (it has default.xex), or your .iso file.': (
        'Dieser Ordner enthält keine default.xex. Wähle den Ordner, in den du die Spiel-Disc entpackt hast (er enthält default.xex), oder deine .iso-Datei.',
        'Ce dossier ne contient pas de default.xex. Choisissez le dossier dans lequel vous avez extrait le disque du jeu (il contient default.xex), ou votre fichier .iso.',
        'Esta carpeta no tiene default.xex. Elige la carpeta en la que extrajiste el disco del juego (tiene default.xex) o tu archivo .iso.',
        'Questa cartella non contiene default.xex. Scegli la cartella in cui hai estratto il disco del gioco (contiene default.xex) oppure il tuo file .iso.',
    ),
    'The game and the launcher will be in the language you pick here.': (
        'Das Spiel und der Launcher sind in der Sprache, die du hier wählst.',
        'Le jeu et le lanceur seront dans la langue que vous choisissez ici.',
        'El juego y el lanzador estarán en el idioma que elijas aquí.',
        'Il gioco e il launcher saranno nella lingua che scegli qui.',
    ),
    "This disc isn't supported yet (media ID {id}). The port's fixes are made for each disc's exact game files, so it can't install this one. Send us its media ID and the names of its language folders so it can be added.": (
        'Diese Disc wird noch nicht unterstützt (Medien-ID {id}). Die Korrekturen der Portierung sind für die genauen Spieldateien jeder Disc gemacht, daher kann sie nicht installiert werden. Schick uns ihre Medien-ID und die Namen ihrer Sprachordner, damit sie hinzugefügt werden kann.',
        "Ce disque n'est pas encore pris en charge (ID de média {id}). Les correctifs du portage sont faits pour les fichiers exacts de chaque disque, il ne peut donc pas être installé. Envoyez-nous son ID de média et les noms de ses dossiers de langue pour qu'il puisse être ajouté.",
        'Este disco aún no es compatible (ID de medio {id}). Las correcciones del port están hechas para los archivos exactos de cada disco, así que no se puede instalar. Envíanos su ID de medio y los nombres de sus carpetas de idioma para poder añadirlo.',
        'Questo disco non è ancora supportato (ID supporto {id}). Le correzioni del port sono fatte per i file esatti di ogni disco, quindi non può essere installato. Inviaci il suo ID supporto e i nomi delle sue cartelle della lingua, così potrà essere aggiunto.',
    ),
    'Game disc': (
        'Spiel-Disc',
        'Disque du jeu',
        'Disco del juego',
        'Disco del gioco',
    ),
    'Disc image (.iso)': (
        'Disc-Image (.iso)',
        'Image disque (.iso)',
        'Imagen de disco (.iso)',
        'Immagine disco (.iso)',
    ),
    'Extracted folder': (
        'Entpackter Ordner',
        'Dossier extrait',
        'Carpeta extraída',
        'Cartella estratta',
    ),
    'Choose your game disc image or folder': (
        'Wähle das Disc-Image oder den Ordner deines Spiels',
        "Choisissez l'image disque ou le dossier du jeu",
        'Elige la imagen de disco o la carpeta del juego',
        "Scegli l'immagine disco o la cartella del gioco",
    ),
    'Is your game a disc image or a folder you extracted it into?': (
        'Ist dein Spiel ein Disc-Image oder ein Ordner, in den du es entpackt hast?',
        "Votre jeu est-il une image disque ou un dossier dans lequel vous l'avez extrait ?",
        '¿Tu juego es una imagen de disco o una carpeta en la que lo extrajiste?',
        "Il tuo gioco è un'immagine disco o una cartella in cui l'hai estratto?",
    ),
    'No disc chosen yet': (
        'Noch keine Disc gewählt',
        'Aucun disque choisi',
        'Aún no has elegido un disco',
        'Nessun disco scelto',
    ),
    'Ready: click Install.': (
        'Bereit: Klicke auf Installieren.',
        'Prêt : cliquez sur Installer.',
        'Listo: haz clic en Instalar.',
        'Pronto: fai clic su Installa.',
    ),
    "The path has characters the build tools can't handle: {characters}": (
        'Der Pfad enthält Zeichen, mit denen die Build-Tools nicht umgehen können: {characters}',
        'Le chemin contient des caractères que les outils de compilation ne gèrent pas : {characters}',
        'La ruta tiene caracteres que las herramientas de compilación no admiten: {characters}',
        'Il percorso contiene caratteri che gli strumenti di compilazione non gestiscono: {characters}',
    ),
    'Type a full path, for example {example}': (
        'Gib einen vollständigen Pfad ein, zum Beispiel {example}',
        'Saisissez un chemin complet, par exemple {example}',
        'Escribe una ruta completa, por ejemplo {example}',
        'Inserisci un percorso completo, ad esempio {example}',
    ),
    'Game language: {language}': (
        'Spielsprache: {language}',
        'Langue du jeu : {language}',
        'Idioma del juego: {language}',
        'Lingua del gioco: {language}',
    ),
    'Restore saves...': (
        'Spielstände wiederherstellen...',
        'Restaurer les sauvegardes...',
        'Restaurar partidas...',
        'Ripristina salvataggi...',
    ),
    'Restore saves': (
        'Spielstände wiederherstellen',
        'Restaurer les sauvegardes',
        'Restaurar partidas',
        'Ripristina salvataggi',
    ),
    'Choose a saves backup': (
        'Spielstand-Sicherung wählen',
        'Choisir une sauvegarde de vos parties',
        'Elegir una copia de seguridad de partidas',
        'Scegli un backup dei salvataggi',
    ),
    'Saves backups': (
        'Spielstand-Sicherungen',
        'Sauvegardes des parties',
        'Copias de seguridad de partidas',
        'Backup dei salvataggi',
    ),
    "Close the game first: it's still running.": (
        'Beende zuerst das Spiel: Es läuft noch.',
        "Fermez d'abord le jeu : il est encore en cours.",
        'Cierra primero el juego: sigue abierto.',
        'Chiudi prima il gioco: è ancora in esecuzione.',
    ),
    "{file} isn't a saves backup made by the launcher.": (
        '{file} ist keine Spielstand-Sicherung des Launchers.',
        "{file} n'est pas une sauvegarde de parties faite par le lanceur.",
        '{file} no es una copia de seguridad de partidas hecha por el launcher.',
        '{file} non è un backup dei salvataggi creato dal launcher.',
    ),
    'Replace your saves with the backup {file}?\n\nYour current saves are backed up first, so you can go back to them.': (
        'Deine Spielstände durch die Sicherung {file} ersetzen?\n\nDeine jetzigen Spielstände werden vorher gesichert, damit du zu ihnen zurückkehren kannst.',
        "Remplacer vos sauvegardes par la copie {file} ?\n\nVos sauvegardes actuelles sont d'abord copiées, pour pouvoir y revenir.",
        '¿Sustituir tus partidas por la copia {file}?\n\nAntes se hace una copia de tus partidas actuales, para que puedas volver a ellas.',
        'Sostituire i salvataggi con il backup {file}?\n\nPrima viene fatto un backup dei salvataggi attuali, così puoi tornare a quelli.',
    ),
    "Couldn't restore the saves: {error}": (
        'Die Spielstände konnten nicht wiederhergestellt werden: {error}',
        'Impossible de restaurer les sauvegardes : {error}',
        'No se pudieron restaurar las partidas: {error}',
        'Impossibile ripristinare i salvataggi: {error}',
    ),
    'Restored {file}.': (
        '{file} wiederhergestellt.',
        '{file} restaurée.',
        '{file} restaurada.',
        '{file} ripristinato.',
    ),
    'Your saves from before are in {backup}.': (
        'Deine vorherigen Spielstände sind in {backup}.',
        "Vos sauvegardes d'avant sont dans {backup}.",
        'Tus partidas de antes están en {backup}.',
        'I salvataggi di prima sono in {backup}.',
    ),
    'Saved {file} to {folder}.\n\nTo put it back, use Restore saves... on this tab.': (
        '{file} in {folder} gespeichert.\n\nZum Zurückholen: Spielstände wiederherstellen... auf diesem Tab.',
        '{file} enregistrée dans {folder}.\n\nPour la remettre : Restaurer les sauvegardes... dans cet onglet.',
        '{file} guardada en {folder}.\n\nPara recuperarla: Restaurar partidas... en esta pestaña.',
        '{file} salvato in {folder}.\n\nPer ripristinarlo: Ripristina salvataggi... in questa scheda.',
    ),
    'No special characters in the path': (
        'Keine Sonderzeichen im Pfad',
        'Aucun caractère spécial dans le chemin',
        'Sin caracteres especiales en la ruta',
        'Nessun carattere speciale nel percorso',
    ),
    'Inside another install or build folder: {outer}': (
        'In einer anderen Installation oder einem Build-Ordner: {outer}',
        'Dans une autre installation ou un dossier de compilation : {outer}',
        'Dentro de otra instalación o carpeta de compilación: {outer}',
        "Dentro un'altra installazione o cartella di compilazione: {outer}",
    ),
    'Not inside another install or build folder': (
        'Nicht in einer anderen Installation oder einem Build-Ordner',
        'Pas dans une autre installation ni un dossier de compilation',
        'No está dentro de otra instalación ni carpeta de compilación',
        "Non è dentro un'altra installazione o cartella di compilazione",
    ),
    'The path is long ({length} characters): the build may fail': (
        'Der Pfad ist lang ({length} Zeichen): der Build kann fehlschlagen',
        'Le chemin est long ({length} caractères) : la compilation peut échouer',
        'La ruta es larga ({length} caracteres): la compilación puede fallar',
        'Il percorso è lungo ({length} caratteri): la compilazione potrebbe fallire',
    ),
    'Path short enough for the build': (
        'Pfad kurz genug für den Build',
        'Chemin assez court pour la compilation',
        'Ruta lo bastante corta para la compilación',
        'Percorso abbastanza corto per la compilazione',
    ),
    'Not enough free space: about {needed} GB needed, {free} GB free': (
        'Nicht genug freier Speicher: etwa {needed} GB nötig, {free} GB frei',
        "Pas assez d'espace libre : environ {needed} Go nécessaires, {free} Go libres",
        'No hay espacio libre suficiente: se necesitan unos {needed} GB, hay {free} GB libres',
        'Spazio libero insufficiente: servono circa {needed} GB, {free} GB liberi',
    ),
    'Enough free space: about {needed} GB needed, {free} GB free': (
        'Genug freier Speicher: etwa {needed} GB nötig, {free} GB frei',
        'Espace libre suffisant : environ {needed} Go nécessaires, {free} Go libres',
        'Espacio libre suficiente: se necesitan unos {needed} GB, hay {free} GB libres',
        'Spazio libero sufficiente: servono circa {needed} GB, {free} GB liberi',
    ),
}


# The launcher's layout from 007's (6 Dec): its new strings, with 007's translations.
TEXT.update({
    'Extra stick dead zone (%)': ('Zusätzliche Stick-Totzone (%)', 'Zone morte supplémentaire du stick (%)', 'Zona muerta extra del stick (%)', 'Zona morta extra della levetta (%)'),
    'Input': ('Eingabe', 'Entrée', 'Entrada', 'Input'),
    'Overlays': ('Einblendungen', 'Affichages', 'Superposiciones', 'Sovrimpressioni'),
    'Performance': ('Leistung', 'Performances', 'Rendimiento', 'Prestazioni'),
    'Picture': ('Bild', 'Image', 'Imagen', 'Immagine'),
    'Point to a setting to see what it does.': ('Zeige auf eine Einstellung, um zu sehen, was sie bewirkt.', "Pointez un réglage pour voir ce qu'il fait.", 'Señala un ajuste para ver qué hace.', "Punta un'impostazione per vedere cosa fa."),
    'Update available': ('Update verfügbar', 'Mise à jour disponible', 'Actualización disponible', 'Aggiornamento disponibile'),
    'Updates': ('Updates', 'Mises à jour', 'Actualizaciones', 'Aggiornamenti'),
    'Version {version} is out: "Download and update" on the Game files tab.': ('Version {version} ist da: „Herunterladen und aktualisieren“ im Tab Spieldateien.', "La version {version} est sortie : « Télécharger et mettre à jour » dans l'onglet Fichiers du jeu.", 'Ya está la versión {version}: «Descargar y actualizar» en la pestaña Archivos del juego.', 'È uscita la versione {version}: «Scarica e aggiorna» nella scheda File di gioco.'),
    'Window': ('Fenster', 'Fenêtre', 'Ventana', 'Finestra'),
    '{version} available (you have {current})': ('{version} verfügbar (du hast {current})', '{version} disponible (vous avez la {current})', '{version} disponible (tienes la {current})', '{version} disponibile (hai la {current})'),
    'Install again...': ('Neu installieren...', 'Réinstaller...', 'Volver a instalar...', 'Reinstalla...'),
    'Locate install...': ('Installation suchen...', "Localiser l'installation...", 'Buscar instalación...', 'Trova installazione...'),
    'Output': ('Ausgabe', 'Sortie', 'Salida', 'Uscita'),
    'Speaker setup': ('Lautsprecher', 'Configuration des haut-parleurs', 'Configuración de altavoces', 'Configurazione altoparlanti'),
    'Stereo': ('Stereo', 'Stéréo', 'Estéreo', 'Stereo'),
    'Headphones': ('Kopfhörer', 'Casque', 'Auriculares', 'Cuffie'),
    'Mix': ('Mischung', 'Mixage', 'Mezcla', 'Mix'),
    'Dialogue boost': ('Dialoge hervorheben', 'Dialogues renforcés', 'Realce de diálogos', 'Dialoghi in risalto'),
    'Mute in the background': ('Im Hintergrund stumm', 'Muet en arrière-plan', 'Silenciar en segundo plano', 'Muto in background'),
    'Auto follows Windows: 5.1 when your sound device is set up for surround, otherwise stereo. Stereo always mixes down to two speakers. Headphones does the same with the sounds from behind you quieter.': ('Auto folgt Windows: 5.1, wenn dein Audiogerät für Surround eingerichtet ist, sonst Stereo. Stereo mischt immer auf zwei Lautsprecher herunter. Kopfhörer macht dasselbe, mit leiseren Geräuschen von hinten.', 'Auto suit Windows : 5.1 si votre périphérique audio est configuré en surround, sinon stéréo. Stéréo mixe toujours sur deux haut-parleurs. Casque fait de même, avec les sons venant de derrière vous moins forts.', 'Auto sigue a Windows: 5.1 si tu dispositivo de sonido está configurado para sonido envolvente; si no, estéreo. Estéreo siempre mezcla a dos altavoces. Auriculares hace lo mismo, con los sonidos de detrás más bajos.', 'Auto segue Windows: 5.1 se il dispositivo audio è configurato per il surround, altrimenti stereo. Stereo mixa sempre su due altoparlanti. Cuffie fa lo stesso, con i suoni alle tue spalle più bassi.'),
    'Speech clearer over gunfire and music: voices stay as loud, everything else goes a little quieter.': ('Sprache klarer über Schüssen und Musik: Stimmen bleiben gleich laut, alles andere wird etwas leiser.', 'Paroles plus claires par-dessus les tirs et la musique : les voix gardent leur volume, tout le reste baisse un peu.', 'Voces más claras sobre los disparos y la música: las voces mantienen su volumen y todo lo demás baja un poco.', "Parlato più chiaro sopra spari e musica: le voci restano allo stesso volume, tutto il resto si abbassa un po'."),
    "No sound while you're in another window (Alt+Tab); it comes back when you return to the game.": ('Kein Ton, solange du in einem anderen Fenster bist (Alt+Tab); er kommt zurück, sobald du zum Spiel zurückkehrst.', 'Pas de son quand vous êtes dans une autre fenêtre (Alt+Tab) ; il revient quand vous retournez au jeu.', 'Sin sonido mientras estás en otra ventana (Alt+Tab); vuelve cuando regresas al juego.', "Nessun suono mentre sei in un'altra finestra (Alt+Tab); torna quando rientri nel gioco."),
})

# Newer launcher text: written for this port, and 007's / Bourne's where they match.
TEXT.update({
    '16:9': ('16:9', '16:9', '16:9', '16:9'),
    '21:9': ('21:9', '21:9', '21:9', '21:9'),
    "60 is the original. 90, 120 and ∞ (uncapped) are new: report anything that runs too fast or too slow. With V-sync on, the frame rate stays at or below your screen's refresh rate.": ('60 ist das Original. 90, 120 und ∞ (unbegrenzt) sind neu: Melde alles, was zu schnell oder zu langsam läuft. Mit V-Sync bleibt die Bildrate bei oder unter der Bildwiederholrate deines Bildschirms.', "60 est l'original. 90, 120 et ∞ (illimité) sont nouveaux : signalez tout ce qui va trop vite ou trop lentement. Avec la V-sync, la fréquence d'images reste égale ou inférieure à la fréquence de rafraîchissement de votre écran.", '60 es el original. 90, 120 y ∞ (sin límite) son nuevos: informa de cualquier cosa que vaya demasiado rápida o lenta. Con V-sync, la tasa de fotogramas se mantiene igual o por debajo de la frecuencia de tu pantalla.', "60 è l'originale. 90, 120 e ∞ (illimitato) sono nuovi: segnala tutto ciò che va troppo veloce o troppo lento. Con il V-sync, la frequenza dei fotogrammi resta pari o inferiore a quella di aggiornamento dello schermo."),
    "A setting changed in wwof.toml or in the game's debug menu is kept until you change it here; the setting shows a note while it is. This puts all of the launcher's settings back into it at the next Play.": ('Eine in wwof.toml oder im Debug-Menü des Spiels geänderte Einstellung bleibt erhalten, bis du sie hier änderst; solange zeigt die Einstellung einen Hinweis. Hiermit kommen beim nächsten Spielen alle Einstellungen des Launchers wieder hinein.', "Un réglage modifié dans wwof.toml ou dans le menu de débogage du jeu est conservé jusqu'à ce que vous le changiez ici ; le réglage affiche alors une note. Ceci y remet tous les réglages du lanceur au prochain lancement.", 'Un ajuste cambiado en wwof.toml o en el menú de depuración del juego se mantiene hasta que lo cambies aquí; mientras tanto, el ajuste muestra una nota. Esto vuelve a poner todos los ajustes del lanzador en él al pulsar Jugar.', "Un'impostazione modificata in wwof.toml o nel menu di debug del gioco resta finché non la cambi qui; nel frattempo l'impostazione mostra una nota. Questo vi rimette tutte le impostazioni del launcher al prossimo avvio."),
    'Aiming zoom': ('Zoom beim Zielen', 'Zoom en visée', 'Zoom al apuntar', 'Zoom in mira'),
    "At the next Play, all of the launcher's settings go into wwof.toml, replacing settings changed there or in the game's debug menu.": ('Beim nächsten Spielen kommen alle Einstellungen des Launchers in wwof.toml und ersetzen dort oder im Debug-Menü des Spiels geänderte Einstellungen.', 'Au prochain lancement, tous les réglages du lanceur sont écrits dans wwof.toml et remplacent ceux modifiés là ou dans le menu de débogage du jeu.', 'Al pulsar Jugar, todos los ajustes del lanzador se escriben en wwof.toml y sustituyen los cambiados allí o en el menú de depuración del juego.', 'Al prossimo avvio, tutte le impostazioni del launcher vanno in wwof.toml e sostituiscono quelle modificate lì o nel menu di debug del gioco.'),
    'Auto uses a dedicated graphics card before a built-in one. Pick one if the game starts on the wrong card (laptops with two).': ('Auto nimmt eine eigene Grafikkarte vor einer eingebauten. Wähle eine aus, wenn das Spiel auf der falschen Karte startet (Laptops mit zwei).', 'Auto utilise une carte graphique dédiée avant une carte intégrée. Choisissez-en une si le jeu démarre sur la mauvaise carte (portables à deux cartes).', 'Auto usa una tarjeta gráfica dedicada antes que una integrada. Elige una si el juego arranca en la tarjeta equivocada (portátiles con dos).', 'Auto usa una scheda grafica dedicata prima di una integrata. Scegline una se il gioco parte sulla scheda sbagliata (portatili con due).'),
    'Borderless': ('Randlos', 'Sans bordure', 'Sin bordes', 'Senza bordi'),
    'Curve sensitivity (%)': ('Kurven-Empfindlichkeit (%)', 'Sensibilité de courbe (%)', 'Sensibilidad de curva (%)', 'Sensibilità della curva (%)'),
    'Display mode': ('Anzeigemodus', "Mode d'affichage", 'Modo de pantalla', 'Modalità di visualizzazione'),
    'Exclusive': ('Exklusiv', 'Exclusif', 'Exclusiva', 'Esclusiva'),
    'Field of view': ('Sichtfeld', 'Champ de vision', 'Campo de visión', 'Campo visivo'),
    'Full-resolution lighting': ('Beleuchtung in voller Auflösung', 'Éclairage en pleine résolution', 'Iluminación a resolución completa', 'Illuminazione a piena risoluzione'),
    "Fullscreen switches your screen to the output resolution: the screen may go black for a moment at the start and on Alt+Tab. Borderless covers the screen and keeps your desktop's resolution: quick to Alt+Tab out of. Windowed plays in a window the size of the output resolution.": ('Vollbild stellt deinen Bildschirm auf die Ausgabeauflösung um: Beim Start und bei Alt+Tab kann er kurz schwarz werden. Randlos füllt den Bildschirm und behält die Auflösung deines Desktops: schnell per Alt+Tab verlassen. Fenster spielt in einem Fenster in der Größe der Ausgabeauflösung.', "Plein écran passe votre écran à la résolution de sortie : l'écran peut devenir noir un instant au démarrage et avec Alt+Tab. Sans bordure couvre l'écran et garde la résolution du bureau : on en sort vite avec Alt+Tab. Fenêtré joue dans une fenêtre de la taille de la résolution de sortie.", 'Pantalla completa cambia tu pantalla a la resolución de salida: puede quedarse en negro un momento al empezar y con Alt+Tab. Sin bordes cubre la pantalla y mantiene la resolución del escritorio: se sale rápido con Alt+Tab. Ventana juega en una ventana del tamaño de la resolución de salida.', "Schermo intero porta lo schermo alla risoluzione di uscita: può diventare nero per un attimo all'avvio e con Alt+Tab. Senza bordi copre lo schermo e mantiene la risoluzione del desktop: si esce in fretta con Alt+Tab. Finestra gioca in una finestra grande quanto la risoluzione di uscita."),
    'Graphics card': ('Grafikkarte', 'Carte graphique', 'Tarjeta gráfica', 'Scheda grafica'),
    'How far the mouse bends a curved bullet while you hold Shift: higher bends it with less movement. 100 is the default.': ('Wie stark die Maus eine gekrümmte Kugel biegt, während du Shift hältst: Höher biegt sie mit weniger Bewegung. 100 ist der Standard.', 'À quel point la souris courbe une balle pendant que vous maintenez Maj : plus haut, elle la courbe avec moins de mouvement. 100 par défaut.', 'Cuánto curva el ratón una bala mientras mantienes Mayús: más alto la curva con menos movimiento. 100 es el valor por defecto.', 'Quanto il mouse curva un proiettile mentre tieni premuto Maiusc: più alto lo curva con meno movimento. 100 è il valore predefinito.'),
    "How far the view zooms in while you aim: Original is the game's, None keeps the normal view, 150% zooms in further.": ('Wie weit die Ansicht beim Zielen heranzoomt: Original ist die des Spiels, Keine behält die normale Ansicht, 150% zoomt weiter heran.', 'À quel point la vue zoome quand vous visez : Original est celui du jeu, Aucun garde la vue normale, 150% zoome davantage.', 'Cuánto se acerca la vista al apuntar: Original es el del juego, Ninguno mantiene la vista normal, 150% acerca más.', 'Quanto si avvicina la visuale mentre miri: Originale è quello del gioco, Nessuno mantiene la visuale normale, 150% avvicina di più.'),
    'How fast the camera turns with the mouse. 100 is the default.': ('Wie schnell sich die Kamera mit der Maus dreht. 100 ist der Standard.', 'Vitesse de rotation de la caméra avec la souris. 100 par défaut.', 'Lo rápido que gira la cámara con el ratón. 100 es el valor por defecto.', 'Quanto velocemente gira la telecamera con il mouse. 100 è il valore predefinito.'),
    'Install again builds the game again from your disc image or extracted folder, after a problem or for another disc. Locate install uses a game already installed somewhere else, such as after moving it. Your saves and settings stay either way.': ('Neu installieren baut das Spiel erneut aus deinem Disc-Image oder entpackten Ordner, nach einem Problem oder für eine andere Disc. Installation suchen nutzt ein anderswo installiertes Spiel, etwa nach dem Verschieben. Spielstände und Einstellungen bleiben in jedem Fall.', "Réinstaller reconstruit le jeu depuis votre image disque ou dossier extrait, après un problème ou pour un autre disque. Localiser l'installation utilise un jeu déjà installé ailleurs, par exemple après un déplacement. Vos sauvegardes et réglages restent dans tous les cas.", 'Instalar de nuevo vuelve a compilar el juego desde tu imagen de disco o carpeta extraída, tras un problema o para otro disco. Buscar instalación usa un juego ya instalado en otro lugar, por ejemplo tras moverlo. Tus partidas y ajustes se conservan en ambos casos.', 'Reinstalla ricompila il gioco dalla tua immagine disco o cartella estratta, dopo un problema o per un altro disco. Trova installazione usa un gioco già installato altrove, ad esempio dopo averlo spostato. Salvataggi e impostazioni restano in ogni caso.'),
    'Main': ('Hauptbildschirm', 'Principal', 'Principal', 'Principale'),
    'None': ('Keine', 'Aucun', 'Ninguno', 'Nessuno'),
    'Off can smooth heavy scenes, with some tearing.': ('Aus kann aufwendige Szenen flüssiger machen, mit etwas Tearing.', 'Désactivée, elle peut fluidifier les scènes lourdes, avec un peu de déchirement.', 'Desactivado puede suavizar las escenas exigentes, con algo de tearing.', "Disattivato può rendere più fluide le scene pesanti, con un po' di tearing."),
    "On top of the game's own brightness setting (Options in the game). Black and white stay as they are.": ('Zusätzlich zur Helligkeit des Spiels (Optionen im Spiel). Schwarz und Weiß bleiben, wie sie sind.', 'En plus du réglage de luminosité du jeu (Options dans le jeu). Le noir et le blanc restent inchangés.', 'Además del brillo del propio juego (Opciones en el juego). El negro y el blanco no cambian.', 'In aggiunta alla luminosità del gioco (Opzioni nel gioco). Il nero e il bianco restano invariati.'),
    "On top of the game's own; raise it if the camera or Wesley drifts on his own. 0: the game's alone.": ('Zusätzlich zu der des Spiels; erhöhe sie, wenn die Kamera oder Wesley von allein driftet. 0: nur die des Spiels.', 'En plus de celle du jeu ; augmentez-la si la caméra ou Wesley dérive tout seul. 0 : celle du jeu seule.', 'Además de la del juego; súbela si la cámara o Wesley se desplazan solos. 0: solo la del juego.', 'In aggiunta a quella del gioco; alzala se la telecamera o Wesley si muovono da soli. 0: solo quella del gioco.'),
    'Screen': ('Bildschirm', 'Écran', 'Pantalla', 'Schermo'),
    'Screen ratio': ('Bildseitenverhältnis', "Format d'écran", 'Relación de pantalla', 'Rapporto dello schermo'),
    'Screen {n}': ('Bildschirm {n}', 'Écran {n}', 'Pantalla {n}', 'Schermo {n}'),
    'Settings are saved with Save settings, or when you press Play.': ('Einstellungen werden mit „Einstellungen speichern“ oder beim Spielen gespeichert.', 'Les réglages sont enregistrés avec « Enregistrer les réglages » ou quand vous appuyez sur Jouer.', 'Los ajustes se guardan con «Guardar ajustes» o al pulsar Jugar.', 'Le impostazioni si salvano con «Salva impostazioni» o quando premi Gioca.'),
    'Shader cache': ('Shader-Cache', 'Cache des shaders', 'Caché de shaders', 'Cache degli shader'),
    'Skip intro videos': ('Intro-Videos überspringen', "Passer les vidéos d'intro", 'Saltar vídeos de introducción', 'Salta i video introduttivi'),
    'Skips the Universal, Warner Bros., Top Cow and GRIN logos when the game starts. The short legal screen still shows while the game loads.': ('Überspringt beim Start die Logos von Universal, Warner Bros., Top Cow und GRIN. Der kurze rechtliche Hinweis erscheint weiterhin, während das Spiel lädt.', "Passe les logos Universal, Warner Bros., Top Cow et GRIN au démarrage. Le court écran légal s'affiche toujours pendant le chargement.", 'Salta los logotipos de Universal, Warner Bros., Top Cow y GRIN al iniciar. La breve pantalla legal sigue apareciendo mientras carga el juego.', "Salta i loghi di Universal, Warner Bros., Top Cow e GRIN all'avvio. La breve schermata legale appare comunque mentre il gioco carica."),
    'Sound': ('Ton', 'Son', 'Sonido', 'Audio'),
    'Start-up': ('Start', 'Démarrage', 'Inicio', 'Avvio'),
    'The build finished but the game program (wwof) wasn\'t produced. Click "Open log" for details.': ('Der Build ist fertig, aber das Spielprogramm (wwof) wurde nicht erzeugt. Klicke auf „Log öffnen“ für Details.', "La compilation est terminée mais le programme du jeu (wwof) n'a pas été créé. Cliquez sur « Ouvrir le journal » pour les détails.", 'La compilación terminó pero no se creó el programa del juego (wwof). Haz clic en «Abrir registro» para ver los detalles.', 'La compilazione è finita ma il programma del gioco (wwof) non è stato creato. Fai clic su «Apri log» per i dettagli.'),
    'The game draws at 720p; the render resolution is what the native renderer draws it at. Output resolution is the size of the picture on your screen. Higher render resolutions are new in this game: report anything that looks wrong at them.': ('Das Spiel rendert in 720p; die Renderauflösung ist die, in der der native Renderer es zeichnet. Die Ausgabeauflösung ist die Bildgröße auf deinem Bildschirm. Höhere Renderauflösungen sind in diesem Spiel neu: Melde alles, was dabei falsch aussieht.', "Le jeu dessine en 720p ; la résolution de rendu est celle à laquelle le moteur natif le dessine. La résolution de sortie est la taille de l'image sur votre écran. Les résolutions de rendu supérieures sont nouvelles dans ce jeu : signalez tout ce qui semble incorrect.", 'El juego se dibuja a 720p; la resolución de renderizado es a la que lo dibuja el renderizador nativo. La resolución de salida es el tamaño de la imagen en tu pantalla. Las resoluciones de renderizado más altas son nuevas en este juego: informa de lo que se vea mal.', "Il gioco disegna a 720p; la risoluzione di rendering è quella a cui lo disegna il renderer nativo. La risoluzione di uscita è la dimensione dell'immagine sullo schermo. Le risoluzioni di rendering più alte sono nuove in questo gioco: segnala tutto ciò che sembra sbagliato."),
    'The game draws its 3D scene and lighting at 1120x640 and stretches it to 720p. On: the full 1280x720 (sharper, a little slower), multiplied by the render resolution as before.': ('Das Spiel zeichnet 3D-Szene und Beleuchtung in 1120x640 und streckt sie auf 720p. An: die vollen 1280x720 (schärfer, etwas langsamer), wie bisher mit der Renderauflösung multipliziert.', 'Le jeu dessine sa scène 3D et son éclairage en 1120x640 puis les étire en 720p. Activé : le 1280x720 complet (plus net, un peu plus lent), multiplié par la résolution de rendu comme avant.', 'El juego dibuja su escena 3D y la iluminación a 1120x640 y las estira a 720p. Activado: los 1280x720 completos (más nítido, algo más lento), multiplicados por la resolución de renderizado como antes.', "Il gioco disegna la scena 3D e l'illuminazione a 1120x640 e le allarga a 720p. Attivo: i 1280x720 completi (più nitido, un po' più lento), moltiplicati per la risoluzione di rendering come prima."),
    "The game's blur on fast movement. Off for a sharper picture while things move. Depth of field isn't adjustable yet.": ('Die Unschärfe des Spiels bei schnellen Bewegungen. Aus für ein schärferes Bild in Bewegung. Die Tiefenschärfe ist noch nicht einstellbar.', "Le flou du jeu sur les mouvements rapides. Désactivé pour une image plus nette en mouvement. La profondeur de champ n'est pas encore réglable.", 'El desenfoque del juego en movimientos rápidos. Desactivado para una imagen más nítida en movimiento. La profundidad de campo aún no se puede ajustar.', "La sfocatura del gioco sui movimenti rapidi. Disattivata per un'immagine più nitida in movimento. La profondità di campo non è ancora regolabile."),
    "The prompts show your keys, or a controller's buttons while you use one. Hold the back key (E) on the title menu to quit.": ('Die Hinweise zeigen deine Tasten oder die Tasten eines Controllers, solange du einen benutzt. Halte im Titelmenü die Zurück-Taste (E), um zu beenden.', "Les indications affichent vos touches, ou les boutons d'une manette quand vous en utilisez une. Maintenez la touche retour (E) au menu titre pour quitter.", 'Los indicadores muestran tus teclas, o los botones de un mando mientras lo usas. Mantén la tecla de volver (E) en el menú principal para salir.', 'I suggerimenti mostrano i tuoi tasti, o i pulsanti di un controller mentre lo usi. Tieni premuto il tasto indietro (E) nel menu principale per uscire.'),
    "The renderer's pipelines, kept so later starts are quicker. Clearing makes the next start build them again (a little slower at first).": ('Die Pipelines des Renderers, aufbewahrt für schnellere Starts. Leeren baut sie beim nächsten Start neu (anfangs etwas langsamer).', 'Les pipelines du moteur de rendu, conservés pour des démarrages plus rapides. Vider les reconstruit au prochain démarrage (un peu plus lent au début).', 'Los pipelines del renderizador, guardados para que los siguientes inicios sean más rápidos. Vaciarlos hace que el próximo inicio los vuelva a crear (algo más lento al principio).', "Le pipeline del renderer, conservate per avvii più rapidi. Svuotarle le fa ricreare al prossimo avvio (un po' più lento all'inizio)."),
    "The screen the game opens on, in Windows' order (Settings > System > Display numbers them).": ('Der Bildschirm, auf dem das Spiel startet, in der Reihenfolge von Windows (Einstellungen > System > Bildschirm nummeriert sie).', "L'écran sur lequel le jeu s'ouvre, dans l'ordre de Windows (Paramètres > Système > Écran les numérote).", 'La pantalla en la que se abre el juego, en el orden de Windows (Configuración > Sistema > Pantalla las numera).', "Lo schermo su cui si apre il gioco, nell'ordine di Windows (Impostazioni > Sistema > Schermo li numera)."),
    "This disc isn't supported yet (media ID {id}). The port's fixes are made for each disc's exact game files, so it can't install this one. Send us its media ID so it can be added.": ('Diese Disc wird noch nicht unterstützt (Medien-ID {id}). Die Korrekturen des Ports gelten den genauen Spieldateien jeder Disc, daher kann diese nicht installiert werden. Schick uns ihre Medien-ID, damit sie hinzugefügt werden kann.', "Ce disque n'est pas encore pris en charge (ID média {id}). Les corrections du portage sont faites pour les fichiers exacts de chaque disque, il ne peut donc pas être installé. Envoyez-nous son ID média pour qu'il soit ajouté.", 'Este disco aún no es compatible (ID de medio {id}). Las correcciones del port se hacen para los archivos exactos de cada disco, así que no se puede instalar. Envíanos su ID de medio para que se pueda añadir.', 'Questo disco non è ancora supportato (ID supporto {id}). Le correzioni del port sono fatte per i file esatti di ogni disco, quindi non si può installare. Inviaci il suo ID supporto perché possa essere aggiunto.'),
    'This game folder or disc image has no {folder} folder. Is it the whole Wanted: Weapons of Fate disc?': ('Dieser Spielordner oder dieses Disc-Image hat keinen Ordner {folder}. Ist es die ganze Disc von Wanted: Weapons of Fate?', "Ce dossier de jeu ou cette image disque n'a pas de dossier {folder}. S'agit-il du disque complet de Wanted: Weapons of Fate ?", 'Esta carpeta del juego o imagen de disco no tiene la carpeta {folder}. ¿Es el disco completo de Wanted: Weapons of Fate?', 'Questa cartella del gioco o immagine disco non ha la cartella {folder}. È il disco completo di Wanted: Weapons of Fate?'),
    'W A S D move, mouse looks, left button shoots, right button aims, Shift curves a bullet (hold, steer with the mouse, let go), Space or Enter jumps / confirms, E or Backspace takes cover / goes back, R reloads, Q or F picks up, Tab switches weapon, T shows objectives, Esc pauses, arrow keys move in menus.': ('W A S D bewegen, die Maus schaut sich um, linke Taste schießt, rechte Taste zielt, Shift krümmt eine Kugel (halten, mit der Maus lenken, loslassen), Leertaste oder Enter springt / bestätigt, E oder Rücktaste geht in Deckung / zurück, R lädt nach, Q oder F hebt auf, Tab wechselt die Waffe, T zeigt die Ziele, Esc pausiert, Pfeiltasten bewegen in Menüs.', "W A S D pour se déplacer, la souris pour regarder, clic gauche pour tirer, clic droit pour viser, Maj pour courber une balle (maintenir, diriger avec la souris, relâcher), Espace ou Entrée pour sauter / valider, E ou Retour arrière pour se mettre à couvert / revenir, R pour recharger, Q ou F pour ramasser, Tab pour changer d'arme, T pour les objectifs, Échap pour la pause, flèches pour les menus.", 'W A S D para moverse, el ratón para mirar, botón izquierdo dispara, botón derecho apunta, Mayús curva una bala (mantener, dirigir con el ratón, soltar), Espacio o Intro salta / confirma, E o Retroceso se cubre / vuelve, R recarga, Q o F recoge, Tab cambia de arma, T muestra los objetivos, Esc pausa, las flechas se mueven en los menús.', 'W A S D per muoversi, il mouse per guardare, tasto sinistro spara, tasto destro mira, Maiusc curva un proiettile (tieni premuto, dirigi con il mouse, rilascia), Spazio o Invio salta / conferma, E o Backspace si ripara / torna indietro, R ricarica, Q o F raccoglie, Tab cambia arma, T mostra gli obiettivi, Esc mette in pausa, le frecce si muovono nei menu.'),
    'Wanted: Weapons of Fate is a trademark of its owners. This project is not affiliated with or endorsed by Warner Bros. Interactive Entertainment, GRIN, Universal Pictures or Microsoft.': ('Wanted: Weapons of Fate ist eine Marke ihrer Inhaber. Dieses Projekt steht in keiner Verbindung zu Warner Bros. Interactive Entertainment, GRIN, Universal Pictures oder Microsoft und wird von ihnen nicht unterstützt.', "Wanted: Weapons of Fate est une marque de ses propriétaires. Ce projet n'est ni affilié à Warner Bros. Interactive Entertainment, GRIN, Universal Pictures ou Microsoft, ni approuvé par eux.", 'Wanted: Weapons of Fate es una marca de sus propietarios. Este proyecto no está afiliado ni respaldado por Warner Bros. Interactive Entertainment, GRIN, Universal Pictures o Microsoft.', 'Wanted: Weapons of Fate è un marchio dei rispettivi proprietari. Questo progetto non è affiliato né approvato da Warner Bros. Interactive Entertainment, GRIN, Universal Pictures o Microsoft.'),
    "Widens every camera's view: more of the scene on screen, things a little smaller. Aiming and cutscenes widen too, in proportion.": ('Erweitert die Sicht jeder Kamera: mehr von der Szene im Bild, alles etwas kleiner. Zielen und Zwischensequenzen werden anteilig mit erweitert.', "Élargit la vue de chaque caméra : plus de scène à l'écran, des objets un peu plus petits. La visée et les cinématiques s'élargissent aussi, en proportion.", 'Amplía la vista de cada cámara: más escena en pantalla, las cosas un poco más pequeñas. Al apuntar y en las cinemáticas también se amplía, en proporción.', "Allarga la visuale di ogni telecamera: più scena sullo schermo, oggetti un po' più piccoli. Anche la mira e i filmati si allargano, in proporzione."),
    'Windowed': ('Fenster', 'Fenêtré', 'Ventana', 'Finestra'),
    "Your screen's shape. 21:9 (ultrawide) is experimental: the game draws a wider picture with a wider view, and the menus and HUD spread to the edges.": ('Die Form deines Bildschirms. 21:9 (Ultrawide) ist experimentell: Das Spiel zeichnet ein breiteres Bild mit breiterer Sicht, und Menüs und HUD reichen bis an die Ränder.', "La forme de votre écran. Le 21:9 (ultra-large) est expérimental : le jeu dessine une image plus large avec une vue plus large, et les menus et l'interface s'étendent jusqu'aux bords.", 'La forma de tu pantalla. 21:9 (ultrapanorámica) es experimental: el juego dibuja una imagen más ancha con una vista más amplia, y los menús y el HUD llegan a los bordes.', "La forma del tuo schermo. Il 21:9 (ultrawide) è sperimentale: il gioco disegna un'immagine più larga con una visuale più ampia, e menu e HUD arrivano ai bordi."),
    # The first tab, "Game files" until 12 Dec.
    'Game setup': ('Spiel-Setup', 'Installation du jeu', 'Configurar juego', 'Configura gioco'),
    'Version {version} is out: "Download and update" on the Game setup tab.': ('Version {version} ist da: „Herunterladen und aktualisieren“ im Tab Spiel-Setup.', "La version {version} est sortie : « Télécharger et mettre à jour » dans l'onglet Installation du jeu.", 'Ya está la versión {version}: «Descargar y actualizar» en la pestaña Configurar juego.', 'È uscita la versione {version}: «Scarica e aggiorna» nella scheda Configura gioco.'),
})

# The sidebar layout (14 Dec, 007's): mostly 007's and Bourne's translations.
TEXT.update({
    '60 is the original. 90, 120 and ∞ (uncapped) are new.': ('60 ist das Original. 90, 120 und ∞ (unbegrenzt) sind neu.', "60 est l'original. 90, 120 et ∞ (illimité) sont nouveaux.", '60 es el original. 90, 120 y ∞ (sin límite) son nuevos.', "60 è l'originale. 90, 120 e ∞ (illimitato) sono nuovi."),
    'All settings': ('Alle Einstellungen', 'Tous les paramètres', 'Todos los ajustes', 'Tutte le impostazioni'),
    'Auto matches the buttons on screen to your controller.': ('Auto passt die Tasten auf dem Bildschirm an deinen Controller an.', 'Auto adapte les boutons affichés à votre manette.', 'Auto ajusta los botones en pantalla a tu mando.', 'Auto adatta i tasti a schermo al tuo controller.'),
    'Borderless is quick to Alt+Tab out of. Fullscreen switches your screen to the output resolution.': ('Randlos lässt sich schnell per Alt+Tab verlassen. Vollbild stellt deinen Bildschirm auf die Ausgabeauflösung um.', 'Sans bordure se quitte vite avec Alt+Tab. Plein écran passe votre écran à la résolution de sortie.', 'Sin bordes permite salir rápido con Alt+Tab. Pantalla completa cambia tu pantalla a la resolución de salida.', 'Senza bordi si lascia in fretta con Alt+Tab. Schermo intero porta lo schermo alla risoluzione di uscita.'),
    "Couldn't save the settings: {error}": ('Die Einstellungen konnten nicht gespeichert werden: {error}', "Impossible d'enregistrer les paramètres : {error}", 'No se pudieron guardar los ajustes: {error}', 'Impossibile salvare le impostazioni: {error}'),
    'Find a setting…': ('Einstellung suchen…', 'Chercher un paramètre…', 'Buscar un ajuste…', 'Cerca un’impostazione…'),
    'Game build {version}': ('Spiel-Build {version}', 'Version du jeu {version}', 'Compilación del juego {version}', 'Build del gioco {version}'),
    'Game folder': ('Spielordner', 'Dossier du jeu', 'Carpeta del juego', 'Cartella del gioco'),
    'Keys': ('Tasten', 'Touches', 'Teclas', 'Tasti'),
    'Last save': ('Letzter Spielstand', 'Dernière sauvegarde', 'Última partida guardada', 'Ultimo salvataggio'),
    'No Vulkan graphics card found': ('Keine Vulkan-Grafikkarte gefunden', 'Aucune carte graphique Vulkan trouvée', 'No se encontró ninguna tarjeta gráfica Vulkan', 'Nessuna scheda grafica Vulkan trovata'),
    'No settings match “{query}”.': ('Keine Einstellung passt zu „{query}“.', 'Aucun paramètre ne correspond à « {query} ».', 'Ningún ajuste coincide con «{query}».', 'Nessuna impostazione corrisponde a «{query}».'),
    'PC PORT': ('PC-PORTIERUNG', 'PORTAGE PC', 'PORT PARA PC', 'PORT PER PC'),
    'Put the {tab} settings back to their defaults?': ('Die Einstellungen unter {tab} auf die Standardwerte zurücksetzen?', 'Remettre les paramètres de l’onglet {tab} à leurs valeurs par défaut ?', '¿Restablecer los ajustes de {tab} a sus valores predeterminados?', 'Ripristinare i valori predefiniti delle impostazioni di {tab}?'),
    'Quick settings': ('Schnelleinstellungen', 'Réglages rapides', 'Ajustes rápidos', 'Impostazioni rapide'),
    'Ready to play': ('Bereit zum Spielen', 'Prêt à jouer', 'Listo para jugar', 'Pronto per giocare'),
    'Reinstall needed': ('Neuinstallation nötig', 'Réinstallation nécessaire', 'Hace falta reinstalar', 'Reinstallazione necessaria'),
    'Reset tab': ('Tab zurücksetzen', 'Réinitialiser l’onglet', 'Restablecer pestaña', 'Ripristina scheda'),
    'Saved': ('Gespeichert', 'Enregistré', 'Guardado', 'Salvato'),
    'Saved as you change them. The game uses them the next time it starts.': ('Werden beim Ändern gespeichert. Das Spiel verwendet sie beim nächsten Start.', 'Enregistrés dès que vous les modifiez. Le jeu les utilise à son prochain lancement.', 'Se guardan al cambiarlos. El juego los usa la próxima vez que se inicie.', 'Vengono salvate mentre le cambi. Il gioco le usa al prossimo avvio.'),
    'Saving…': ('Wird gespeichert…', 'Enregistrement…', 'Guardando…', 'Salvataggio…'),
    'Settings': ('Einstellungen', 'Paramètres', 'Ajustes', 'Impostazioni'),
    'The size of the picture on your screen.': ('Die Größe des Bildes auf deinem Bildschirm.', "La taille de l'image sur votre écran.", 'El tamaño de la imagen en tu pantalla.', "La dimensione dell'immagine sullo schermo."),
    "What the renderer draws the game's 720p at.": ('Die Auflösung, in der der Renderer die 720p des Spiels zeichnet.', 'La résolution à laquelle le moteur de rendu dessine le 720p du jeu.', 'La resolución a la que el renderizador dibuja los 720p del juego.', 'La risoluzione a cui il renderer disegna i 720p del gioco.'),
})

# Gyro aiming (14 Dec): 007's translations, two new.
TEXT.update({
    'Gyro aiming': ('Gyro-Zielen', 'Visée gyroscopique', 'Apuntado con giroscopio', 'Mira giroscopica'),
    'Gyro aiming (PS only)': ('Gyro-Zielen (nur PS)', 'Visée gyroscopique (PS uniquement)', 'Apuntado con giroscopio (solo PS)', 'Mira giroscopica (solo PS)'),
    'Aim by turning the controller: a DualShock 4 or DualSense (Xbox controllers have no gyro). If Steam is running, turn Steam Input off for the game, or Steam keeps the gyro.': ('Ziele, indem du den Controller drehst: mit einem DualShock 4 oder DualSense (Xbox-Controller haben kein Gyroskop). Läuft Steam, schalte Steam Input für das Spiel aus, sonst behält Steam das Gyroskop.', "Visez en tournant la manette : une DualShock 4 ou une DualSense (les manettes Xbox n'ont pas de gyroscope). Si Steam est lancé, désactivez Steam Input pour le jeu, sinon Steam garde le gyroscope.", 'Apunta girando el mando: un DualShock 4 o DualSense (los mandos de Xbox no tienen giroscopio). Si Steam está abierto, desactiva Steam Input para el juego o Steam se quedará el giroscopio.', 'Mira ruotando il controller: un DualShock 4 o un DualSense (i controller Xbox non hanno il giroscopio). Se Steam è aperto, disattiva Steam Input per il gioco, altrimenti Steam si tiene il giroscopio.'),
    'The gyro turns the view only while L2 is held.': ('Das Gyroskop dreht die Sicht nur, solange L2 gedrückt ist.', 'Le gyroscope ne tourne la vue que tant que L2 est enfoncée.', 'El giroscopio solo gira la vista mientras mantienes L2.', 'Il giroscopio ruota la visuale solo mentre tieni premuto L2.'),
    'Gyro sensitivity (%)': ('Gyro-Empfindlichkeit (%)', 'Sensibilité du gyroscope (%)', 'Sensibilidad del giroscopio (%)', 'Sensibilità giroscopio (%)'),
    'Invert gyro up/down': ('Gyro oben/unten umkehren', 'Inverser le gyroscope haut/bas', 'Invertir giroscopio arriba/abajo', 'Inverti giroscopio su/giù'),
    'Only while aiming': ('Nur beim Zielen', 'Seulement en visant', 'Solo al apuntar', 'Solo mentre miri'),
    '100 turns the view as far as the controller turns.': ('Bei 100 dreht sich die Sicht so weit wie der Controller.', 'À 100, la vue tourne autant que la manette.', 'Con 100, la vista gira tanto como el mando.', 'A 100 la visuale ruota quanto il controller.'),
})

# Discord activity, 16:10, control maps (14 Dec).
TEXT.update({
    'Acrobatic move / human shield': ('Akrobatische Bewegung / menschlicher Schild', 'Mouvement acrobatique / bouclier humain', 'Movimiento acrobático / escudo humano', 'Mossa acrobatica / scudo umano'),
    'Arrow keys': ('Pfeiltasten', 'Flèches', 'Teclas de flecha', 'Tasti freccia'),
    # Not 007's ("Steuerung", "Commandes"...: the same words as the Controls tab in every language).
    'Control maps': ('Tastenbelegung', 'Schémas des commandes', 'Mapas de controles', 'Mappe dei comandi'),
    'Cover / evade / confirm': ('Deckung / ausweichen / bestätigen', 'Couverture / esquive / valider', 'Cobertura / esquivar / confirmar', 'Copertura / schivata / conferma'),
    'Curve a bullet (hold, steer with the mouse, let go)': ('Kugel krümmen (halten, mit der Maus lenken, loslassen)', 'Courber une balle (maintenir, diriger avec la souris, relâcher)', 'Curvar una bala (mantener, dirigir con el ratón, soltar)', 'Curvare un proiettile (tieni premuto, dirigi con il mouse, rilascia)'),
    'Curve a bullet (hold, steer, let go)': ('Kugel krümmen (halten, lenken, loslassen)', 'Courber une balle (maintenir, diriger, relâcher)', 'Curvar una bala (mantener, dirigir, soltar)', 'Curvare un proiettile (tieni premuto, dirigi, rilascia)'),
    'D-pad': ('Steuerkreuz', 'Croix directionnelle', 'Cruceta', 'Croce direzionale'),
    'Discord activity': ('Discord-Aktivität', 'Activité Discord', 'Actividad en Discord', 'Attività su Discord'),
    'Look and aim': ('Umsehen und zielen', 'Regarder et viser', 'Mirar y apuntar', 'Guardare e mirare'),
    'Melee / back': ('Nahkampf / zurück', 'Corps à corps / retour', 'Cuerpo a cuerpo / volver', 'Corpo a corpo / indietro'),
    'Objectives': ('Ziele', 'Objectifs', 'Objetivos', 'Obiettivi'),
    'Options': ('Options', 'Options', 'Options', 'Options'),
    'Space / Enter': ('Leertaste / Enter', 'Espace / Entrée', 'Espacio / Intro', 'Spazio / Invio'),
    'Start': ('Start', 'Start', 'Start', 'Start'),
    "The prompts show your keys, or a controller's buttons while you use one. Hold the back key (E) on the title menu to quit. Every key is on the Control maps tab.": ('Die Hinweise zeigen deine Tasten oder die Tasten eines Controllers, solange du einen benutzt. Halte im Titelmenü die Zurück-Taste (E), um zu beenden. Alle Tasten stehen im Tab Tastenbelegung.', "Les indications affichent vos touches, ou les boutons d'une manette quand vous en utilisez une. Maintenez la touche retour (E) au menu titre pour quitter. Toutes les touches sont dans l'onglet Schémas des commandes.", 'Los indicadores muestran tus teclas, o los botones de un mando mientras lo usas. Mantén la tecla de volver (E) en el menú principal para salir. Todas las teclas están en la pestaña Mapas de controles.', 'I suggerimenti mostrano i tuoi tasti, o i pulsanti di un controller mentre lo usi. Tieni premuto il tasto indietro (E) nel menu principale per uscire. Tutti i tasti sono nella scheda Mappe dei comandi.'),
    "While Discord is running, your profile shows the act you're playing and the game mode.": ('Solange Discord läuft, zeigt dein Profil den Akt, den du spielst, und den Spielmodus.', "Quand Discord est lancé, votre profil affiche l'acte en cours et le mode de jeu.", 'Mientras Discord esté abierto, tu perfil muestra el acto que juegas y el modo de juego.', "Mentre Discord è in esecuzione, il tuo profilo mostra l'atto che stai giocando e la modalità di gioco."),
    "Your screen's shape. 16:10 and 21:9 (ultrawide) are experimental: the game draws a picture of that shape with the view narrowed or widened to match, and the menus and HUD spread to its edges.": ('Die Form deines Bildschirms. 16:10 und 21:9 (Ultrawide) sind experimentell: Das Spiel zeichnet ein Bild in dieser Form mit passend schmalerer oder breiterer Sicht, und Menüs und HUD reichen bis an seine Ränder.', "La forme de votre écran. Le 16:10 et le 21:9 (ultra-large) sont expérimentaux : le jeu dessine une image de cette forme, avec une vue rétrécie ou élargie en conséquence, et les menus et l'interface s'étendent jusqu'à ses bords.", 'La forma de tu pantalla. 16:10 y 21:9 (ultrapanorámica) son experimentales: el juego dibuja una imagen con esa forma, con la vista estrechada o ampliada a juego, y los menús y el HUD llegan a sus bordes.', "La forma del tuo schermo. 16:10 e 21:9 (ultrawide) sono sperimentali: il gioco disegna un'immagine di quella forma con la visuale ristretta o allargata di conseguenza, e menu e HUD arrivano ai suoi bordi."),
})

# Cheats (14 Dec).
TEXT.update({
    "The game's Gameplay Enhancements (its cheat codes), always on without entering a code. While any of these is on, achievements can't be earned, as in the game. Its other enhancements (characters, game modes, Cinematic Mode) are chosen in the game's own menus once their codes are entered.": ('Die Spielverbesserungen des Spiels (seine Cheat-Codes), immer an, ohne einen Code einzugeben. Solange eine davon an ist, können keine Erfolge freigeschaltet werden, wie im Spiel. Die übrigen (Figuren, Spielmodi, Kinomodus) wählst du in den Menüs des Spiels, sobald ihre Codes eingegeben sind.', "Les améliorations de jeu (ses codes de triche), toujours actives sans saisir de code. Tant que l'une d'elles est active, les succès ne peuvent pas être débloqués, comme dans le jeu. Les autres (personnages, modes de jeu, mode cinématique) se choisissent dans les menus du jeu une fois leurs codes saisis.", 'Las mejoras de juego (sus trucos), siempre activas sin introducir un código. Mientras alguna esté activa, no se pueden conseguir logros, como en el juego. Las demás (personajes, modos de juego, modo cinemático) se eligen en los menús del juego una vez introducidos sus códigos.', 'I potenziamenti di gioco (i suoi codici trucco), sempre attivi senza inserire un codice. Finché uno di questi è attivo, non si possono ottenere obiettivi, come nel gioco. Gli altri (personaggi, modalità di gioco, modalità cinematica) si scelgono nei menu del gioco dopo averne inserito i codici.'),
    'Gameplay Enhancements': ('Spielverbesserungen', 'Améliorations de jeu', 'Mejoras de juego', 'Potenziamenti di gioco'),
    'Health Improvement': ('Verbesserte Gesundheit', 'Santé améliorée', 'Mejora de salud', 'Salute migliorata'),
    'Super Weapons': ('Superwaffen', 'Super armes', 'Superarmas', 'Super armi'),
    'Unlimited Ammo': ('Unbegrenzte Munition', 'Munitions illimitées', 'Munición ilimitada', 'Munizioni illimitate'),
    'Unlimited Adrenaline': ('Unbegrenztes Adrenalin', 'Adrénaline illimitée', 'Adrenalina ilimitada', 'Adrenalina illimitata'),
    'One Shot One Kill': ('Ein Schuss, ein Treffer', 'Un tir, un mort', 'Un disparo, una muerte', "Un colpo, un'uccisione"),
    'Wesley can take a lot more damage before he dies.': ('Wesley hält viel mehr Schaden aus, bevor er stirbt.', 'Wesley encaisse beaucoup plus de dégâts avant de mourir.', 'Wesley aguanta mucho más daño antes de morir.', 'Wesley sopporta molti più danni prima di morire.'),
    'Every level starts with upgraded weapons. From the next level or checkpoint load.': ('Jedes Level beginnt mit verbesserten Waffen. Ab dem nächsten Level oder Kontrollpunkt.', 'Chaque niveau commence avec des armes améliorées. À partir du prochain niveau ou point de contrôle chargé.', 'Cada nivel empieza con armas mejoradas. Desde el siguiente nivel o punto de control que cargues.', 'Ogni livello inizia con armi potenziate. Dal prossimo livello o checkpoint caricato.'),
    'Firing never runs out of ammo.': ('Beim Schießen geht nie die Munition aus.', 'Vous ne tombez jamais à court de munitions.', 'Nunca te quedas sin munición al disparar.', 'Sparando non finisci mai le munizioni.'),
    'Adrenaline never runs out: curve bullets and use bullet time as much as you like.': ('Das Adrenalin geht nie aus: Krümme Kugeln und nutze die Zeitlupe, so oft du willst.', "L'adrénaline ne s'épuise jamais : courbez les balles et utilisez le ralenti autant que vous voulez.", 'La adrenalina nunca se acaba: curva balas y usa el tiempo bala tanto como quieras.', "L'adrenalina non finisce mai: curva i proiettili e usa il bullet time quanto vuoi."),
    'Any shot that hits an enemy kills them.': ('Jeder Treffer tötet einen Gegner.', 'Chaque tir qui touche un ennemi le tue.', 'Cualquier disparo que alcance a un enemigo lo mata.', 'Ogni colpo che va a segno uccide il nemico.'),
})

# Cheats: unlock all (14 Dec 21:16).
TEXT.update({
    "The game's Gameplay Enhancements (its cheat codes), without entering a code. While any of the five below is on, achievements can't be earned, as in the game.": ('Die Spielverbesserungen des Spiels (seine Cheat-Codes), ohne einen Code einzugeben. Solange eine der fünf unten an ist, können keine Erfolge freigeschaltet werden, wie im Spiel.', "Les améliorations de jeu (ses codes de triche), sans saisir de code. Tant que l'une des cinq ci-dessous est active, les succès ne peuvent pas être débloqués, comme dans le jeu.", 'Las mejoras de juego (sus trucos), sin introducir un código. Mientras alguna de las cinco de abajo esté activa, no se pueden conseguir logros, como en el juego.', 'I potenziamenti di gioco (i suoi codici trucco), senza inserire un codice. Finché uno dei cinque qui sotto è attivo, non si possono ottenere obiettivi, come nel gioco.'),
    'Unlocks': ('Freischaltungen', 'Déblocages', 'Desbloqueos', 'Sblocchi'),
    'Always on': ('Immer an', 'Toujours actives', 'Siempre activas', 'Sempre attivi'),
    'Unlock all enhancements': ('Alle Verbesserungen freischalten', 'Débloquer toutes les améliorations', 'Desbloquear todas las mejoras', 'Sblocca tutti i potenziamenti'),
    "As if every code were entered and every enhancement earned: the characters and the special suit, Headshot, Close Combat and Time Attack (Start New Game), Cinematic Mode (Options) and the pause menu's Gameplay Enhancements. Not saved to your profile: off again, they're locked again.": ('Als wären alle Codes eingegeben und alle Verbesserungen verdient: die Figuren und der Spezialanzug, Kopfschuss, Nahkampf und Zeitangriff (Neues Spiel), der Kinomodus (Optionen) und die Spielverbesserungen im Pausenmenü. Nicht im Profil gespeichert: Wieder aus, sind sie wieder gesperrt.', 'Comme si tous les codes étaient saisis et toutes les améliorations gagnées : les personnages et la tenue spéciale, Tir à la tête, Corps à corps et Contre la montre (Nouvelle partie), le mode cinématique (Options) et les améliorations du menu pause. Non enregistré dans votre profil : une fois désactivé, tout est de nouveau verrouillé.', 'Como si se hubieran introducido todos los códigos y ganado todas las mejoras: los personajes y el traje especial, Disparo a la cabeza, Cuerpo a cuerpo y Contrarreloj (Nueva partida), el modo cinemático (Opciones) y las mejoras del menú de pausa. No se guarda en tu perfil: al desactivarlo, vuelven a estar bloqueadas.', 'Come se fossero stati inseriti tutti i codici e ottenuti tutti i potenziamenti: i personaggi e la tuta speciale, Colpo alla testa, Corpo a corpo e Contro il tempo (Nuova partita), la modalità cinematica (Opzioni) e i potenziamenti del menu di pausa. Non salvato nel profilo: disattivato, sono di nuovo bloccati.'),
})

# Combat music (18 Dec).
TEXT.update({
    'Combat music': ('Kampfmusik', 'Musique de combat', 'Música de combate', 'Musica di combattimento'),
    "The music that takes over during every fight. Disabled, the level's own music keeps playing through fights.": ('Die Musik, die bei jedem Kampf einsetzt. Deaktiviert läuft die Musik des Levels auch während der Kämpfe weiter.', 'La musique qui prend le relais à chaque combat. Désactivée, la musique du niveau continue pendant les combats.', 'La música que suena en cada combate. Desactivada, la música del nivel sigue sonando durante los combates.', 'La musica che parte a ogni combattimento. Disattivata, la musica del livello continua anche durante i combattimenti.'),
})

# Auto input with the keyboard and mouse (18 Dec).
TEXT.update({
    'Auto plays with a controller or the keyboard and mouse: the buttons on screen follow the one you used last, Xbox or PlayStation to match your controller.': ('Auto spielt mit einem Controller oder mit Tastatur und Maus: Die Tasten auf dem Bildschirm folgen dem zuletzt benutzten Gerät, Xbox oder PlayStation passend zu deinem Controller.', "Auto joue avec une manette ou le clavier et la souris : les boutons à l'écran suivent le dernier utilisé, Xbox ou PlayStation selon votre manette.", 'Auto juega con un mando o con teclado y ratón: los botones en pantalla siguen al último que usaste, Xbox o PlayStation según tu mando.', "Auto gioca con un controller o con tastiera e mouse: i pulsanti sullo schermo seguono l'ultimo usato, Xbox o PlayStation in base al tuo controller."),
    'Auto takes a controller or the keyboard and mouse, with the buttons on screen to match.': ('Auto nimmt einen Controller oder Tastatur und Maus, mit passenden Tasten auf dem Bildschirm.', "Auto accepte une manette ou le clavier et la souris, avec les boutons à l'écran assortis.", 'Auto admite un mando o teclado y ratón, con los botones en pantalla a juego.', 'Auto accetta un controller o tastiera e mouse, con i pulsanti sullo schermo corrispondenti.'),
})

# Play as (18 Dec).
TEXT.update({
    'Play as': ('Spielen als', 'Jouer en tant que', 'Jugar como', 'Gioca come'),
    'Character': ('Figur', 'Personnage', 'Personaje', 'Personaggio'),
    "Game's choice": ('Wahl des Spiels', 'Choix du jeu', 'Elección del juego', 'Scelta del gioco'),
    "Every level starts as this character, whatever the game's own character choice. Sloan and Araña are playable characters left unused in the game's files. From the next level or checkpoint load.": ('Jedes Level beginnt mit dieser Figur, unabhängig von der Figurenwahl im Spiel. Sloan und Araña sind spielbare Figuren, die ungenutzt in den Spieldateien liegen. Ab dem nächsten Level oder Laden eines Kontrollpunkts.', "Chaque niveau commence avec ce personnage, quel que soit le choix du jeu. Sloan et Araña sont des personnages jouables restés inutilisés dans les fichiers du jeu. À partir du niveau suivant ou du chargement d'un point de contrôle.", 'Cada nivel empieza con este personaje, sea cual sea la elección del juego. Sloan y Araña son personajes jugables que quedaron sin usar en los archivos del juego. A partir del siguiente nivel o al cargar un punto de control.', 'Ogni livello inizia con questo personaggio, qualunque sia la scelta del gioco. Sloan e Araña sono personaggi giocabili rimasti inutilizzati nei file del gioco. Dal livello successivo o dal caricamento di un checkpoint.'),
})

# Play as: the two Spider models (18 Dec).
TEXT.update({
    'Spider (boss model)': ('Spider (Boss-Modell)', 'Spider (modèle du boss)', 'Spider (modelo del jefe)', 'Spider (modello del boss)'),
    "Spider (game's skin)": ('Spider (Skin des Spiels)', 'Spider (skin du jeu)', 'Spider (aspecto del juego)', 'Spider (skin del gioco)'),
    "Every level starts as this character, whatever the game's own character choice. Sloan and Spider's boss model are playable characters left unused in the game's files. From the next level or checkpoint load.": ('Jedes Level beginnt mit dieser Figur, unabhängig von der Figurenwahl im Spiel. Sloan und Spiders Boss-Modell sind spielbare Figuren, die ungenutzt in den Spieldateien liegen. Ab dem nächsten Level oder Laden eines Kontrollpunkts.', "Chaque niveau commence avec ce personnage, quel que soit le choix du jeu. Sloan et le modèle de boss de Spider sont des personnages jouables restés inutilisés dans les fichiers du jeu. À partir du niveau suivant ou du chargement d'un point de contrôle.", 'Cada nivel empieza con este personaje, sea cual sea la elección del juego. Sloan y el modelo de jefe de Spider son personajes jugables que quedaron sin usar en los archivos del juego. A partir del siguiente nivel o al cargar un punto de control.', 'Ogni livello inizia con questo personaggio, qualunque sia la scelta del gioco. Sloan e il modello del boss di Spider sono personaggi giocabili rimasti inutilizzati nei file del gioco. Dal livello successivo o dal caricamento di un checkpoint.'),
})

# Play as: Spider (Arana) and her henchman (18 Dec 17:50).
TEXT.update({
    'Spider (Araña)': ('Spider (Araña)', 'Spider (Araña)', 'Spider (Araña)', 'Spider (Araña)'),
    "Spider's henchman": ('Spiders Handlanger', 'Homme de main de Spider', 'Secuaz de Spider', 'Scagnozzo di Spider'),
    "Every level starts as this character, whatever the game's own character choice. Sloan and Spider (Araña) are playable characters left unused in the game's files. From the next level or checkpoint load.": ('Jedes Level beginnt mit dieser Figur, unabhängig von der Figurenwahl im Spiel. Sloan und Spider (Araña) sind spielbare Figuren, die ungenutzt in den Spieldateien liegen. Ab dem nächsten Level oder Laden eines Kontrollpunkts.', "Chaque niveau commence avec ce personnage, quel que soit le choix du jeu. Sloan et Spider (Araña) sont des personnages jouables restés inutilisés dans les fichiers du jeu. À partir du niveau suivant ou du chargement d'un point de contrôle.", 'Cada nivel empieza con este personaje, sea cual sea la elección del juego. Sloan y Spider (Araña) son personajes jugables que quedaron sin usar en los archivos del juego. A partir del siguiente nivel o al cargar un punto de control.', 'Ogni livello inizia con questo personaggio, qualunque sia la scelta del gioco. Sloan e Spider (Araña) sono personaggi giocabili rimasti inutilizzati nei file del gioco. Dal livello successivo o dal caricamento di un checkpoint.'),
})

# Play as: Cathy (18 Dec 18:10).
TEXT.update({
    'Cathy': ('Cathy', 'Cathy', 'Cathy', 'Cathy'),
    "Every level starts as this character, whatever the game's own character choice. Sloan, Spider (Araña) and Cathy are characters from the game's files it never lets you play. From the next level or checkpoint load.": ('Jedes Level beginnt mit dieser Figur, unabhängig von der Figurenwahl im Spiel. Sloan, Spider (Araña) und Cathy sind Figuren aus den Spieldateien, die das Spiel nie spielbar macht. Ab dem nächsten Level oder Laden eines Kontrollpunkts.', "Chaque niveau commence avec ce personnage, quel que soit le choix du jeu. Sloan, Spider (Araña) et Cathy sont des personnages des fichiers du jeu que celui-ci ne rend jamais jouables. À partir du niveau suivant ou du chargement d'un point de contrôle.", 'Cada nivel empieza con este personaje, sea cual sea la elección del juego. Sloan, Spider (Araña) y Cathy son personajes de los archivos del juego que este nunca deja controlar. A partir del siguiente nivel o al cargar un punto de control.', 'Ogni livello inizia con questo personaggio, qualunque sia la scelta del gioco. Sloan, Spider (Araña) e Cathy sono personaggi dei file del gioco che il gioco non rende mai giocabili. Dal livello successivo o dal caricamento di un checkpoint.'),
})
