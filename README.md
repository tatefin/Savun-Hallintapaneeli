# Savun hallintapaneeli · Savu Dashboard · Savus kontrollpanel

[Suomi](#suomi) · [English](#english) · [Svenska](#svenska)

---

## Suomi

Työpöytäsovellus [Savu-Discord-botin](https://github.com/tatefin/savu-discord-bot) tiedoille. Etusivulle voi koota ruutuja: HSL-lähdöt, sää, pörssisähkö, kurssit, nimipäivät, synttärit, Lotto ja Eurojackpot, uutiset ja muuta. Jokaisella ominaisuudella on myös oma näkymänsä. Sovellus on tehty PySide6:lla. Se on testattu Linuxissa, ja Windows-tuki on kokeellinen. Kielivaihtoehdot ovat suomi, englanti ja ruotsi.

### Asennus

#### 1. Mitä tarvitset

- **Python 3.10 tai uudempi.** Useimmissa Linux-jakeluissa Python on valmiina. Windowsiin sen saa osoitteesta <https://www.python.org/downloads/>. Valitse asennuksessa **Add python.exe to PATH**.
- **Tämän repon tiedostot.** Lataa ne joko komennolla `git clone` tai GitHubin painikkeesta *Code → Download ZIP* ja pura ZIP-paketti.
- **Henkilökohtainen API-avain.** Ohjeet ovat alempana kohdassa [API-avain](#api-avain).

#### 2a. Linux

```sh
git clone <tämän repon osoite> SavuHallinta    # tai pura ZIP ja siirry kansioon
cd SavuHallinta
./asenna.sh
```

Skripti tekee seuraavat asiat:
- luo kansioon virtuaaliympäristön `.venv`
- asentaa riippuvuudet (PySide6, pyqtgraph, httpx, keyring)
- lisää sovellusvalikkoon käynnistimen *Savun hallintapaneeli*

Mitään ei asenneta järjestelmätasolle, eikä pääkäyttäjän oikeuksia tarvita. Siksi asennus toimii myös Bazziten ja Fedora Silverbluen kaltaisissa immutable-jakeluissa.

- Debianissa ja Ubuntussa tarvitaan lisäksi paketti `python3-venv`: `sudo apt install python3-venv`.
- Jos käynnistin ei näy valikossa heti, kirjaudu ulos ja takaisin sisään.
- Sovelluksen voi aina käynnistää myös komennolla `.venv/bin/python -m savupaneeli`.

#### 2b. Windows

1. Lataa ja pura tämän repon ZIP-paketti esimerkiksi kansioon `Dokumentit\SavuHallinta`.
2. Avaa kansio Resurssienhallinnassa. Kirjoita osoiteriville `powershell` ja paina Enter.
3. Aja komento:

   ```powershell
   powershell -ExecutionPolicy Bypass -File asenna.ps1
   ```

4. Käynnistä-valikkoon ilmestyy **Savu Dashboard**.

Voit asentaa myös käsin:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw -m savupaneeli
```

Windows-asennusta ei ole vielä testattu. Jos jokin ei toimi, tee GitHubiin issue.

#### 3. Ensimmäinen käynnistys

1. Hae API-avain (ks. alla).
2. Avaa sovelluksesta **Asetukset**, liitä avain kenttään **API-avain** ja tallenna.
3. Valitse **Discord-palvelin** -kohdasta palvelin, jonka synttärit ja laskurit haluat nähdä. Sovellus valitsee valmiiksi ensimmäisen palvelimesi, joten vaihda valinta tarvittaessa.
4. Valitse halutessasi sään paikkakunta, HSL-pysäkki, seurattavat osakkeet, teema ja kieli.

#### Päivittäminen

- **Linux:** aja kansiossa `git pull` (tai pura uusi ZIP vanhan päälle) ja sen jälkeen `./asenna.sh`.
- **Windows:** pura uusi ZIP vanhan päälle ja aja `asenna.ps1` uudelleen.

Asetukset ja API-avain säilyvät, koska ne eivät ole sovelluskansiossa.

#### Poistaminen

- **Linux:**
  1. Poista sovelluskansio.
  2. Poista käynnistin `~/.local/share/applications/savu-hallintapaneeli.desktop`.
  3. Halutessasi poista myös asetukset `~/.config/savu/hallintapaneeli.conf`.
- **Windows:**
  1. Poista sovelluskansio.
  2. Poista pikakuvake Käynnistä-valikosta.
  3. Halutessasi poista myös asetukset rekisteristä: `HKEY_CURRENT_USER\Software\savu\hallintapaneeli`.

API-avain jää käyttöjärjestelmän avainnippuun nimellä `savu-hallintapaneeli`. Voit poistaa sen avainnipun hallinnasta, Windowsissa *Credential Managerista*. Avaimen voi myös mitätöidä web-paneelissa tai komennolla `/avain poista`.

#### Vianetsintä

- **"API-avain puuttuu tai on väärä":** tarkista, että liitit koko avaimen. Se alkaa `savu_`. Jos avain on hukassa, luo uusi: vanha lakkaa samalla toimimasta.
- **Avain pitää syöttää joka käynnistyksellä:** koneelta puuttuu avainnippu (Linuxissa esimerkiksi GNOME Keyring tai KDE Wallet), joten avainta ei voi tallentaa. Asenna avainnippu.
- **"Ei yhteyttä savuun":** palvelin ei vastaa. Tarkista verkkoyhteys ja kohta *Asetukset → Palvelimen osoite*.
- **Synttärit ja laskurit eivät näy:** valitse Discord-palvelin asetuksista. Palvelimella täytyy olla Savu-botti, ja sinun täytyy olla sen jäsen.

### API-avain

Sovellus tarvitsee henkilökohtaisen API-avaimen. Avaimen saa kahdella tavalla:

- **Web-paneelista:** kirjaudu Discordilla osoitteessa <https://savu.dy.fi/botti-admin/oma-avain>.
- **Discordissa:** anna komento `/avain luo` palvelimella, jolla Savu-botti on.

Liitä avain kohtaan *Asetukset → API-avain*. Sovellus tallentaa avaimen käyttöjärjestelmän avainnippuun eikä tavalliseen asetustiedostoon.

Avaimella näet ne Discord-palvelimet, joilla olet itse jäsenenä. Synttärit, laskurit ja palvelinkohtaiset asetukset haetaan valitulta palvelimelta. Ylläpitäjän omat tiedot, kuten kodin lämpötila ja palvelimen tila, näkyvät vain ylläpitäjälle.

### Asetukset

- **Kieli:** järjestelmän kieli, suomi, englanti tai ruotsi. Muutos tulee voimaan, kun sovellus käynnistetään uudelleen.
- **Palvelimen osoite:** oletuksena `https://savu.dy.fi/savu-api`. Vaihda, jos käytät omaa bottiasennusta.
- **Webkamera:** jos annat osoitteen, Savu-näkymään tulee Webkamera-painike. Tyhjä kenttä piilottaa painikkeen.
- **Etusivu:** *Muokkaa etusivua* -tilassa ruutuja voi lisätä, poistaa, siirtää ja muuttaa niiden kokoa.

Palvelimen lähettämät tekstit, kuten sääkuvaukset, virheilmoitukset ja uutiset, ovat suomeksi kielivalinnasta riippumatta.

### Palvelinosa (botin ylläpitäjille)

Kansiossa `savu/` on rajapinta, jota sovellus käyttää. Se ajetaan botin sisällä.

| Tiedosto | Tehtävä |
|---|---|
| `api.js` | HTTP-palvelin (vain 127.0.0.1), Bearer-tunnistus, nopeusrajoitus, roolit |
| `api-reitit.js` | reitit ja oikeustarkistukset |
| `api-avaimet.js` | henkilökohtaiset avaimet (tallennetaan vain SHA-256-tiiviste) |
| `historia.js` | lämpöhistorian keruu |
| `savuapi-kytkenta.js` | kytkee edellä mainitut botin funktioihin |
| `deploy/savuapi-botti.patch`, `deploy/avain-komento.py` | muutokset botin pääskriptiin (kytkentä ja `/avain`-komento) |

Ympäristömuuttujat (`.env`):

- `SAVU_API_KEY`: ylläpitäjän avain.
- `SAVU_API_PORT`: portti, oletuksena 3310.
- `SAVU_API_AVAIMET`: henkilökohtaisten avainten tiedosto, oletuksena `data/api-avaimet.json`.

Ylläpitäjän oikeudet saavat myös ne käyttäjät, joiden Discord-ID on botin asetuksessa `lampoKotiAllowedUserIds`. Ohjaa rajapinta ulos esimerkiksi nginxillä polkuun `/savu-api/`.

### Testit

```sh
./asenna.sh --dev
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
cd savu && node --test tests/
```

### Lisenssi

CC0 1.0. Teos on luovutettu vapaaseen käyttöön, katso [LICENSE](LICENSE).

---

## English

A desktop app for the [Savu Discord bot](https://github.com/tatefin/savu-discord-bot). You can build a home page from tiles such as HSL departures, weather, spot electricity prices, stocks, name days, birthdays, Lotto and Eurojackpot, news and more. Every feature also has a view of its own. The app is built with PySide6. It is tested on Linux; Windows support is experimental. The interface is available in Finnish, English and Swedish.

### Installation

#### 1. What you need

- **Python 3.10 or newer.** Most Linux distributions ship with Python. On Windows, get it from <https://www.python.org/downloads/>. During installation, select **Add python.exe to PATH**.
- **This repository's files.** Get them with `git clone`, or with GitHub's *Code → Download ZIP* button, and unzip the archive.
- **A personal API key.** See [API key](#api-key) below.

#### 2a. Linux

```sh
git clone <this repository's URL> SavuHallinta    # or unzip and cd into the folder
cd SavuHallinta
./asenna.sh
```

The script does the following:
- creates a `.venv` virtual environment in the folder
- installs the dependencies (PySide6, pyqtgraph, httpx, keyring)
- adds a *Savu Dashboard* launcher to your application menu

Nothing is installed system-wide and no root access is needed. Because of this, it also works on immutable distributions such as Bazzite and Fedora Silverblue.

- On Debian and Ubuntu you also need the `python3-venv` package: `sudo apt install python3-venv`.
- If the launcher does not appear in the menu right away, log out and back in.
- You can always start the app with `.venv/bin/python -m savupaneeli`.

#### 2b. Windows

1. Download and unzip this repository, for example into `Documents\SavuHallinta`.
2. Open the folder in File Explorer. Type `powershell` in the address bar and press Enter.
3. Run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File asenna.ps1
   ```

4. **Savu Dashboard** appears in the Start menu.

You can also install by hand:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw -m savupaneeli
```

The Windows installation has not been tested yet. If something does not work, please open an issue on GitHub.

#### 3. First start

1. Get an API key (see below).
2. Open **Settings** in the app, paste the key into **API key** and save.
3. Under **Discord server**, choose the server whose birthdays and countdowns you want to see. The app preselects your first server, so change it if needed.
4. Optionally, choose the weather location, HSL stop, stocks to follow, theme and language.

#### Updating

- **Linux:** run `git pull` in the folder (or unzip the new version over the old one), then run `./asenna.sh`.
- **Windows:** unzip the new version over the old one and run `asenna.ps1` again.

Your settings and API key are kept, because they are not stored in the app folder.

#### Uninstalling

- **Linux:**
  1. Delete the app folder.
  2. Delete the launcher `~/.local/share/applications/savu-hallintapaneeli.desktop`.
  3. If you like, also delete the settings `~/.config/savu/hallintapaneeli.conf`.
- **Windows:**
  1. Delete the app folder.
  2. Delete the Start menu shortcut.
  3. If you like, also delete the settings from the registry: `HKEY_CURRENT_USER\Software\savu\hallintapaneeli`.

The API key stays in the system keyring under the name `savu-hallintapaneeli`. You can remove it with your keyring manager (on Windows, *Credential Manager*). You can also revoke the key in the web panel or with `/avain poista`.

#### Troubleshooting

- **"API key missing or invalid":** check that you pasted the whole key. It starts with `savu_`. If you have lost the key, create a new one; this disables the old one.
- **You have to enter the key on every start:** your system has no keyring (on Linux, for example GNOME Keyring or KDE Wallet), so the key cannot be saved. Install a keyring.
- **"No connection to Savu":** the server is not responding. Check your network connection and *Settings → Server address*.
- **Birthdays and countdowns do not show:** choose a Discord server in the settings. The server must have the Savu bot, and you must be a member of it.

### API key

The app needs a personal API key. You can get one in two ways:

- **Web panel:** sign in with Discord at <https://savu.dy.fi/botti-admin/oma-avain>.
- **Discord:** run `/avain luo` on a server where the Savu bot is present.

Paste the key into *Settings → API key*. The app stores the key in your operating system's keyring, not in a plain settings file.

The key shows you the Discord servers you are a member of. Birthdays, countdowns and per-server settings come from the server you select. The bot owner's own data, such as home temperature and server status, is visible only to the owner.

### Settings

- **Language:** system language, Finnish, English or Swedish. The change takes effect when you restart the app.
- **Server address:** defaults to `https://savu.dy.fi/savu-api`. Change it if you run your own copy of the bot.
- **Webcam:** if you enter an address, a Webcam button appears in the Savu view. An empty field hides the button.
- **Home:** in *Edit home* mode you can add, remove, move and resize tiles.

Texts sent by the server, such as weather descriptions, error messages and news, are in Finnish whatever language you choose.

### Server part (for bot operators)

The `savu/` folder contains the API the app uses. It runs inside the bot.

| File | Purpose |
|---|---|
| `api.js` | HTTP server (127.0.0.1 only), Bearer authentication, rate limiting, roles |
| `api-reitit.js` | routes and permission checks |
| `api-avaimet.js` | personal keys (only a SHA-256 hash is stored) |
| `historia.js` | temperature history collection |
| `savuapi-kytkenta.js` | connects the above to the bot's functions |
| `deploy/savuapi-botti.patch`, `deploy/avain-komento.py` | changes to the bot's main script (wiring and the `/avain` command) |

Environment variables (`.env`):

- `SAVU_API_KEY`: the owner key.
- `SAVU_API_PORT`: the port, default 3310.
- `SAVU_API_AVAIMET`: the personal key file, default `data/api-avaimet.json`.

Users whose Discord ID is in the bot setting `lampoKotiAllowedUserIds` also get owner rights. Expose the API through a reverse proxy such as nginx at `/savu-api/`.

### Tests

```sh
./asenna.sh --dev
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
cd savu && node --test tests/
```

### License

CC0 1.0. The work is dedicated to the public domain, see [LICENSE](LICENSE).

---

## Svenska

En skrivbordsapp för [Discord-boten Savu](https://github.com/tatefin/savu-discord-bot). Du kan bygga en startsida av rutor som HSL-avgångar, väder, spotpris på el, aktier, namnsdagar, födelsedagar, Lotto och Eurojackpot, nyheter och mer. Varje funktion har också en egen vy. Appen är byggd med PySide6. Den är testad på Linux; stödet för Windows är experimentellt. Gränssnittet finns på finska, engelska och svenska.

### Installation

#### 1. Det här behöver du

- **Python 3.10 eller nyare.** De flesta Linuxdistributioner har Python förinstallerat. På Windows hämtar du det från <https://www.python.org/downloads/>. Välj **Add python.exe to PATH** under installationen.
- **Filerna i det här repot.** Hämta dem med `git clone` eller med knappen *Code → Download ZIP* på GitHub, och packa upp ZIP-filen.
- **En personlig API-nyckel.** Se [API-nyckel](#api-nyckel) nedan.

#### 2a. Linux

```sh
git clone <adressen till detta repo> SavuHallinta    # eller packa upp ZIP-filen och gå till mappen
cd SavuHallinta
./asenna.sh
```

Skriptet gör följande:
- skapar en virtuell miljö `.venv` i mappen
- installerar beroendena (PySide6, pyqtgraph, httpx, keyring)
- lägger till genvägen *Savus kontrollpanel* i programmenyn

Ingenting installeras systemomfattande och du behöver inte root-behörighet. Därför fungerar det också på immutabla distributioner som Bazzite och Fedora Silverblue.

- På Debian och Ubuntu behövs dessutom paketet `python3-venv`: `sudo apt install python3-venv`.
- Om genvägen inte syns i menyn direkt, logga ut och in igen.
- Du kan alltid starta appen med `.venv/bin/python -m savupaneeli`.

#### 2b. Windows

1. Ladda ner och packa upp repot, till exempel i `Dokument\SavuHallinta`.
2. Öppna mappen i Utforskaren. Skriv `powershell` i adressfältet och tryck på Enter.
3. Kör:

   ```powershell
   powershell -ExecutionPolicy Bypass -File asenna.ps1
   ```

4. **Savu Dashboard** visas i Start-menyn.

Du kan också installera för hand:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw -m savupaneeli
```

Windows-installationen har inte testats än. Om något inte fungerar, skapa ett issue på GitHub.

#### 3. Första start

1. Skaffa en API-nyckel (se nedan).
2. Öppna **Inställningar** i appen, klistra in nyckeln i fältet **API-nyckel** och spara.
3. Under **Discord-server** väljer du den server vars födelsedagar och nedräkningar du vill se. Appen förväljer din första server, så byt vid behov.
4. Välj vid behov ort för vädret, HSL-hållplats, aktier att följa, tema och språk.

#### Uppdatera

- **Linux:** kör `git pull` i mappen (eller packa upp den nya ZIP-filen över den gamla) och sedan `./asenna.sh`.
- **Windows:** packa upp den nya ZIP-filen över den gamla och kör `asenna.ps1` igen.

Inställningarna och API-nyckeln finns kvar, eftersom de inte sparas i appens mapp.

#### Avinstallera

- **Linux:**
  1. Ta bort appens mapp.
  2. Ta bort genvägen `~/.local/share/applications/savu-hallintapaneeli.desktop`.
  3. Ta vid behov även bort inställningarna `~/.config/savu/hallintapaneeli.conf`.
- **Windows:**
  1. Ta bort appens mapp.
  2. Ta bort genvägen i Start-menyn.
  3. Ta vid behov även bort inställningarna i registret: `HKEY_CURRENT_USER\Software\savu\hallintapaneeli`.

API-nyckeln ligger kvar i systemets nyckelring under namnet `savu-hallintapaneeli`. Du kan ta bort den i nyckelringens hantering (i Windows *Autentiseringshanteraren*). Du kan också spärra nyckeln i webbpanelen eller med `/avain poista`.

#### Felsökning

- **"API-nyckeln saknas eller är fel":** kontrollera att du klistrade in hela nyckeln. Den börjar med `savu_`. Om du har tappat bort nyckeln, skapa en ny; då slutar den gamla att fungera.
- **Du måste ange nyckeln vid varje start:** datorn saknar nyckelring (på Linux till exempel GNOME Keyring eller KDE Wallet), så nyckeln kan inte sparas. Installera en nyckelring.
- **"Ingen anslutning till Savu":** servern svarar inte. Kontrollera nätverksanslutningen och *Inställningar → Serverns adress*.
- **Födelsedagar och nedräkningar syns inte:** välj en Discord-server i inställningarna. Servern måste ha Savu-boten, och du måste vara medlem i den.

### API-nyckel

Appen behöver en personlig API-nyckel. Du kan få en på två sätt:

- **Webbpanelen:** logga in med Discord på <https://savu.dy.fi/botti-admin/oma-avain>.
- **Discord:** skriv `/avain luo` på en server där Savu-boten finns.

Klistra in nyckeln under *Inställningar → API-nyckel*. Appen sparar nyckeln i operativsystemets nyckelring, inte i en vanlig inställningsfil.

Med nyckeln ser du de Discord-servrar som du själv är medlem i. Födelsedagar, nedräkningar och serverspecifika inställningar hämtas från den server du väljer. Botägarens egna uppgifter, som temperaturen hemma och serverns status, syns bara för ägaren.

### Inställningar

- **Språk:** systemets språk, finska, engelska eller svenska. Ändringen gäller när du startar om appen.
- **Serverns adress:** som standard `https://savu.dy.fi/savu-api`. Ändra den om du kör en egen installation av boten.
- **Webbkamera:** om du anger en adress visas en Webbkamera-knapp i Savu-vyn. Ett tomt fält döljer knappen.
- **Startsida:** i läget *Redigera startsidan* kan du lägga till, ta bort, flytta och ändra storlek på rutor.

Texter som servern skickar, som väderbeskrivningar, felmeddelanden och nyheter, är på finska oavsett vilket språk du väljer.

### Serverdelen (för botens administratörer)

Mappen `savu/` innehåller det API som appen använder. Det körs inuti boten.

| Fil | Uppgift |
|---|---|
| `api.js` | HTTP-server (bara 127.0.0.1), Bearer-autentisering, hastighetsbegränsning, roller |
| `api-reitit.js` | rutter och behörighetskontroller |
| `api-avaimet.js` | personliga nycklar (bara en SHA-256-hash sparas) |
| `historia.js` | insamling av temperaturhistorik |
| `savuapi-kytkenta.js` | kopplar ihop ovanstående med botens funktioner |
| `deploy/savuapi-botti.patch`, `deploy/avain-komento.py` | ändringar i botens huvudskript (koppling och kommandot `/avain`) |

Miljövariabler (`.env`):

- `SAVU_API_KEY`: ägarnyckeln.
- `SAVU_API_PORT`: porten, standard 3310.
- `SAVU_API_AVAIMET`: filen med personliga nycklar, standard `data/api-avaimet.json`.

Användare vars Discord-ID finns i botinställningen `lampoKotiAllowedUserIds` får också ägarbehörighet. Exponera API:t via till exempel nginx på sökvägen `/savu-api/`.

### Tester

```sh
./asenna.sh --dev
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
cd savu && node --test tests/
```

### Licens

CC0 1.0. Verket är tillägnat allmän egendom, se [LICENSE](LICENSE).
