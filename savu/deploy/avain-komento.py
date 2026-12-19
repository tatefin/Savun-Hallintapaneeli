#!/usr/bin/env python3
"""Lisää botin tiedostoon /avain-komennon ja välittää loadConfigin savu-api-kytkennälle.
Käyttö: avain-komento.py <botin pääskripti, esim. bot.js>  (idempotentti)."""
import sys

p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if 'setName("avain")' in s:
    print("jo lisätty"); sys.exit(0)

def korvaa(vanha, uusi):
    global s
    assert s.count(vanha) == 1, f"ei yksiselitteinen: {vanha[:60]!r}"
    s = s.replace(vanha, uusi)

# 1) komennon määrittely (rekisteröidään kuten muutkin: guild + botin DM)
korvaa('''    .addSubcommand(s => s.setName("u").setDescription("Uusin päivitys (update) trackmania.com:sta")),
].map(c => c''', '''    .addSubcommand(s => s.setName("u").setDescription("Uusin päivitys (update) trackmania.com:sta")),
  new SlashCommandBuilder().setName("avain").setDescription("Oma API-avain Savun hallintapaneeli -sovellukseen")
    .addSubcommand(s => s.setName("luo").setDescription("Luo uuden avaimen (vanha lakkaa toimimasta)"))
    .addSubcommand(s => s.setName("poista").setDescription("Poistaa avaimesi käytöstä")),
].map(c => c''')

# 2) käsittelijä ennen featuretarkistusta (aina käytössä, vastaus vain kysyjälle)
korvaa('''  if (!interaction.isChatInputCommand()) return;
  const cmd = interaction.commandName;
''', '''  if (!interaction.isChatInputCommand()) return;
  const cmd = interaction.commandName;

  if (cmd === "avain") return suoritaAvain(interaction);
''')

korvaa('''// Yhden interaktion käsittely omana funktionaan''', '''/* --- /avain: henkilökohtainen Savu API -avain (sama tiedosto kuin paneelin Oma API-avain -sivulla) --- */
const OMA_AVAIN_SIVU = "https://savu.dy.fi/botti-admin/oma-avain";
let savuAvaimet = null;
function haeSavuAvaimet() {
  if (!savuAvaimet) savuAvaimet = require("./api-avaimet.js").luoAvaimet(path.join(__dirname, "data", "api-avaimet.json"));
  return savuAvaimet;
}

async function suoritaAvain(interaction) {
  const sub = interaction.options.getSubcommand();
  const avaimet = haeSavuAvaimet();
  if (sub === "poista") {
    const poistettu = avaimet.poista(interaction.user.id);
    return interaction.reply({ flags: 64, content: poistettu ? "🗑️ API-avaimesi on poistettu käytöstä." : "Sinulla ei ole API-avainta." });
  }
  const avain = avaimet.luo(interaction.user.id, interaction.user.username);
  console.log(`[savu-api] uusi API-avain käyttäjälle ${interaction.user.id}`);
  return interaction.reply({
    flags: 64,
    content: [
      "🔑 **Oma API-avaimesi Savun hallintapaneeliin**",
      "```",
      avain,
      "```",
      "Liitä avain sovelluksen *Asetukset → API-avain* -kenttään. Avain näytetään vain nyt — jos hukkaat sen, luo uusi (vanha lakkaa silloin toimimasta).",
      "Pidä avain omana tietonasi: sillä näkee palvelimiesi synttärit ja laskurit.",
      `Avaimen voi hallita myös selaimessa: ${OMA_AVAIN_SIVU}`
    ].join("\\n")
  });
}

// Yhden interaktion käsittely omana funktionaan''')

# 3) omistajalista configista savu-api:lle
korvaa('''SavuApi.rakennaKaareet({ lueJSON, lueGuildJSON, loadGuildConfig, Laskurit, client })''',
       '''SavuApi.rakennaKaareet({ lueJSON, lueGuildJSON, loadGuildConfig, loadConfig, Laskurit, client })''')

open(p, "w", encoding="utf-8").write(s)
print("ok")
