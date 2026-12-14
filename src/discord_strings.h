// Made by tools/make_discord_strings.py from the game's XLAST and string tables: don't edit by hand.
#pragma once

namespace wwof::discord {

using Text = const char* const[5];  // English, German, French, Spanish, Italian

// kPresenceModes: by value; each entry the text in English, German, French, Spanish, Italian.
inline constexpr Text kPresenceModes[] = {
    {"Idle", "Untätig", "Repos", "En espera", "Inattivo"},
    {"Navigating the main menu.", "Im Hauptmenü.", "Parcourt le menu principal.", "Desplazándote por el menú principal.", "Spostamento all'interno del menu principale."},
    {"Game is paused.", "Spiel pausiert.", "Jeu en pause.", "El juego está en pausa.", "Il gioco è in pausa."},
    {"Playing single player mode.", "Einzelspieler-Modus.", "Joue en mode un joueur.", "Jugando en el modo para un jugador.", "È attiva la modalità giocatore singolo."},
    {"{c2} {c1}", "{c2} {c1}", "{c2} {c1}", "{c2} {c1}", "{c2} {c1}"},
};

// kActs: by value; each entry the text in English, German, French, Spanish, Italian.
inline constexpr Text kActs[] = {
    {"Act 1 - Killing a lame SWAT", "Akt 1 - Ende eines SWATs", "Acte 1 - Tue un glandu du SWAT", "Acto 1: Matar a un pobre SWAT", "Atto 1 - Uccidere SWAT zoppo"},
    {"Act 2 - Protecting my wife", "Akt 2 - Für meine Frau", "Acte 2 - Protège ma femme", "Acto 2: Protegeré a mi esposa", "Atto 2 - Proteggere mia moglie"},
    {"Act 3 - On bloodstained hands", "Akt 3 - Blutverschmierte Hände", "Acte 3 - Du sang sur les mains", "Acto 3: Manos ensangrentadas", "Atto 3 - Su mani insanguinate"},
    {"Act 4 - In a falling airplane", "Akt 4 - Ein Flugzeugabsturz", "Acte 4 - Avion en chute libre", "Acto 4: Caída en picado", "Atto 4 - In un aereo che cade"},
    {"Act 5 - After Brummel's arm", "Akt 5 - Brummels Arm", "Acte 5 - Le bras de Brummel", "Acto 5: El brazo de Brummel", "Atto 5 - Braccio di Brummel"},
    {"Act 6 - Protecting the Loom", "Akt 6 - Für den Webstuhl", "Acte 6 - Protège le métier", "Acto 6: Protegiendo el Telar", "Atto 6 - Proteggere il Telaio"},
    {"Act 7 - Chasing a sexy girl", "Akt 7 - Mädchenjagd", "Acte 7 - À moi la fille sexy", "Acto 7: Una chica atractiva", "Atto 7 - Inseguire ragazza sexy"},
    {"Act 8 - Approaching my destiny", "Akt 8 - Auf mein Schicksal zu", "Acte 8 - Devant moi, mon destin", "Acto 8: Destino inminente", "Atto 8 - Vicino al mio destino"},
    {"Act 9 - In the Wolf's mouth", "Akt 9 - Im Rachen des Wolfes", "Acte 9 - Dans la gueule du loup", "Acto 9: En la boca del lobo", "Atto 9 - Nella bocca del lupo"},
    {"Tut A-Leaving it all behind", "Tutorial A - Alles hinter mir", "Didacticiel A - Tout abandonner", "Tutorial A: Lo dejaré todo atrás", "Tutorial A - Lasciare tutto"},
    {"Tut B-Bullets fly straight?", "Tutorial B - Gerade Flugbahnen?", "Didacticiel B - Balles surprise", "Tut B: ¿Las balas van rectas?", "Tutorial B - Proiettili dritti?"},
    {"Tut C-Having anxiety attacks", "Tutorial C - Panikattacken", "Didacticiel C - Crises d'anxiété", "Tutorial C: Ataques de ansiedad", "Tutorial C - Avere crisi d'ansia"},
};

// kModes: by value; each entry the text in English, German, French, Spanish, Italian.
inline constexpr Text kModes[] = {
    {"Normal mode", "Normaler Modus", "Mode Normal", "Modo normal", "Modalità normale"},
    {"Tutorial", "Tutorial", "Didacticiel", "Tutorial", "Tutorial"},
    {"Running Against Clock!", "Gegen die Uhr!", "Contre la montre !", "¡Contrarreloj!", "Corsa contro il tempo!"},
    {"Playing with Knives!", "Messerspielchen!", "Jeux de mains…!", "¡Juego de cuchillos!", "Giocare con i coltelli!"},
    {"Blowing up Heads!", "Köpfe sammeln!", "Cervelle au dîner !", "¡Volarán cabezas!", "Esplosione di teste!"},
};

}  // namespace wwof::discord
