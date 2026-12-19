// Kytkee Savun hallintapaneelin rajapinnan ja lämpöhistorian keruun bottiin.
// Botti kutsuu clientReadyssä: kytkeSavuApi({ cron, env: process.env, hakemisto, botti: { ...hae*-funktiot, ...rakennaKaareet(...) } })
const os = require("os");
const { luoApi } = require("./api.js");
const { luoHistoria } = require("./historia.js");
const { rakennaReitit, seuratutPaikkakunnat } = require("./api-reitit.js");
const { luoAvaimet } = require("./api-avaimet.js");
const path = require("path");

const sekunneiksi = (aika) => {
  const n = typeof aika === "number" ? aika : Date.parse(aika);
  return Math.floor(n > 1e12 ? n / 1000 : n);
};

async function turvallisesti(nimi, fn) {
  try { await fn(); } catch (err) { console.error(`[savu-api] keruu ${nimi}:`, err.message); }
}

const OLETUSPORTTI = 3310;
const HISTORIA_SAILYTYS_PV = 400;

// Tyhjä tai puuttuva SAVU_API_PORT → oletusportti (Number("") olisi 0 = satunnainen portti).
function porttiAsetuksesta(arvo) {
  if (arvo === undefined || String(arvo).trim() === "") return OLETUSPORTTI;
  const n = Number(arvo);
  return Number.isInteger(n) && n >= 0 && n < 65536 ? n : OLETUSPORTTI;
}

async function kytkeSavuApi({ cron, botti, env = {}, hakemisto }) {
  const historia = luoHistoria(hakemisto);
  const funktiot = { uptimeS: () => Math.floor(os.uptime()), kuorma: () => os.loadavg(), ...botti };
  const tz = { timezone: "Europe/Helsinki" };
  const nytS = () => Math.floor(Date.now() / 1000);

  cron.schedule("* * * * *", () => turvallisesti("savu_cpu", () => {
    const c = funktiot.haeSavuLampotila();
    if (typeof c === "number") historia.lisaa("savu_cpu", nytS(), c);
  }), tz);

  cron.schedule("*/10 * * * *", () => turvallisesti("ulko", async () => {
    for (const p of seuratutPaikkakunnat(historia)) {
      const d = await funktiot.haeSaa(p).catch(() => null);
      const t = d?.current?.temp_c;
      if (typeof t === "number") historia.lisaa(`ulko:${p}`, nytS(), t);
    }
  }), tz);

  cron.schedule("*/15 * * * *", () => turvallisesti("koti", async () => {
    for (const m of (await funktiot.haeKotiMittaukset()) || []) {
      const ts = sekunneiksi(m.timestamp), v = Number(m.value);
      if (Number.isFinite(ts) && Number.isFinite(v)) historia.lisaa("koti", ts, v);
    }
  }), tz);

  cron.schedule("30 4 * * *", () => turvallisesti("siivous", () => {
    const n = historia.siivoa(HISTORIA_SAILYTYS_PV);
    if (n) console.log(`[savu-api] poistettiin ${n} vanhaa historiatiedostoa`);
  }), tz);

  // Henkilökohtaiset avaimet (paneelin Oma API-avain -sivu ja /avain): sama tiedosto kuin paneelilla.
  const avaimet = luoAvaimet(env.SAVU_API_AVAIMET || path.join(hakemisto, "..", "data", "api-avaimet.json"));
  const api = luoApi({
    avain: env.SAVU_API_KEY || "", funktiot, historia, reitit: rakennaReitit(),
    tunnista: (a) => avaimet.tunnista(a),
    omistajat: () => (funktiot.omistajat ? funktiot.omistajat() : [])
  });
  let palvelin = null;
  try {
    palvelin = await api.kaynnista(porttiAsetuksesta(env.SAVU_API_PORT), "127.0.0.1");
    if (palvelin) console.log(`[savu-api] kuuntelee 127.0.0.1:${palvelin.address().port}`);
  } catch (err) {
    console.error("[savu-api] käynnistys epäonnistui:", err.message);
  }
  return { api, historia, palvelin };
}

/* --- kääreet botin datalle, joille botissa ei ole valmista funktiota --- */
const pvAvain = (d) => `${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const paivaNumero = (d) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5;

// Päiviä nyt-päivästä seuraavaan "MM-DD"-esiintymään (0 = tänään).
function paiviaSeuraavaan(mmdd, nyt) {
  const [kk, pv] = mmdd.split("-").map(Number);
  let kohde = new Date(nyt.getFullYear(), kk - 1, pv);
  if (paivaNumero(kohde) < paivaNumero(nyt)) kohde = new Date(nyt.getFullYear() + 1, kk - 1, pv);
  return Math.round(paivaNumero(kohde) - paivaNumero(nyt));
}

const LASKURI_NIMET = { joulu: "Joulu", juhannus: "Juhannus" };
const JASENYYS_VALIMUISTI_MS = 10 * 60 * 1000;

function rakennaKaareet({ lueJSON, lueGuildJSON, loadGuildConfig, loadConfig, Laskurit, client }) {
  const jasenyydet = new Map(); // userId → { aika, guildit }
  // "<@123>" / "<@!123>" → palvelimen näyttönimi tai käyttäjänimi välimuistista; muuten ennallaan.
  // Botilla ei ole GuildMembers-intenttiä, joten välimuistista puuttuvat haetaan yksitellen (kuten /synttarit).
  const naytettavaNimi = async (guildId, nimi) => {
    const m = /^<@!?(\d+)>$/.exec(String(nimi).trim());
    if (!m) return nimi;
    const guild = client?.guilds?.cache?.get(guildId);
    const jasen = guild?.members?.cache?.get(m[1]) || await guild?.members?.fetch?.(m[1]).catch(() => null);
    if (jasen?.displayName) return jasen.displayName;
    const kayttaja = client?.users?.cache?.get(m[1]) || await client?.users?.fetch?.(m[1]).catch(() => null);
    return kayttaja?.globalName || kayttaja?.username || nimi;
  };
  return {
    async haeSynttaritLista(guildId, nyt = new Date(), paivia = 30) {
      if (!guildId) return [];
      const data = lueGuildJSON(guildId, "syntymapaivat.json") || {};
      const lista = Object.entries(data)
        .filter(([pv, nimet]) => /^\d{2}-\d{2}$/.test(pv) && Array.isArray(nimet) && nimet.length)
        .map(([paiva, nimet]) => ({ paiva, nimet, paivia: paiviaSeuraavaan(paiva, nyt) }))
        .filter(s => s.paivia <= paivia)
        .sort((a, b) => a.paivia - b.paivia);
      for (const s of lista) s.nimet = await Promise.all(s.nimet.map(n => naytettavaNimi(guildId, n)));
      return lista;
    },
    haeNimipaivaNimelle(nimi, nyt = new Date()) {
      const pieni = String(nimi).trim().toLowerCase();
      const paivat = Object.entries(lueJSON("nimipaivat.json") || {})
        .filter(([, nimet]) => Array.isArray(nimet) && nimet.some(n => n.toLowerCase() === pieni))
        .map(([pv]) => pv);
      if (!paivat.length) return null;
      const seuraava = [...paivat].sort((a, b) => paiviaSeuraavaan(a, nyt) - paiviaSeuraavaan(b, nyt))[0];
      return { nimi: pieni, paivat, seuraava, paivia: paiviaSeuraavaan(seuraava, nyt) };
    },
    haeLaskurit(guildId, nyt = Date.now()) {
      if (!guildId) return [];
      const laskurit = loadGuildConfig(guildId).laskurit;
      const kohteet = Laskurit.laskuriKohteet(laskurit, nyt);
      const nimet = Object.fromEntries((laskurit.mukautetut || []).map(m => [`muk:${m.id}`, m.nimi]));
      return Object.entries(kohteet)
        .filter(([, ms]) => typeof ms === "number")
        .map(([avain, ms]) => ({ avain, nimi: LASKURI_NIMET[avain] || nimet[avain] || avain, kohde: Math.floor(ms / 1000) }));
    },
    haeGuildit() {
      return [...client.guilds.cache.values()].map(g => ({ id: g.id, nimi: g.name }));
    },
    // Palvelimet, joissa sekä botti että käyttäjä ovat jäseninä. Botilla ei ole GuildMembers-intenttiä,
    // joten jäsenyys kysytään Discordilta yksitellen; tulos muistetaan 10 min.
    async kayttajanGuildit(userId) {
      const muisti = jasenyydet.get(userId);
      if (muisti && Date.now() - muisti.aika < JASENYYS_VALIMUISTI_MS) return muisti.guildit;
      const guildit = [];
      for (const g of client.guilds.cache.values()) {
        const jasen = g.members?.cache?.get(userId) || await g.members?.fetch?.(userId).catch(() => null);
        if (jasen) guildit.push({ id: g.id, nimi: g.name });
      }
      jasenyydet.set(userId, { aika: Date.now(), guildit });
      if (jasenyydet.size > 500) jasenyydet.delete(jasenyydet.keys().next().value);
      return guildit;
    },
    guildOminaisuudet(guildId) {
      return { ...(loadGuildConfig(guildId)?.features || {}) };
    },
    // Henkilökohtainen avain saa omistajan oikeudet samoille käyttäjille, joille /lampo koti on sallittu.
    omistajat() {
      return (loadConfig && loadConfig().lampoKotiAllowedUserIds) || [];
    },
    pvAvain
  };
}

module.exports = { kytkeSavuApi, rakennaKaareet, paiviaSeuraavaan, porttiAsetuksesta };
