// Savu-API:n reitit. Jokainen käsittelijä saa (params, { funktiot, historia }) ja palauttaa
// datan (sarjallistetaan api.js:ssä) tai raaka(...)-vastauksen. Botin funktiot tulevat `funktiot`-taulusta.
const fs = require("fs");
const path = require("path");
const { raaka, ParametriVirhe, EiDataa, EiOikeuksia, aikakatkaise } = require("./api.js");

const SEURATUT_MAX = 3;
const HISTORIA_MAX_S = 366 * 86400;
const HISTORIA_MAX_PISTEET = 2000;
const KOTI_TUORE_S = 2 * 3600;

// Graafia varten: tasavälein poimittu otos, ensimmäinen ja viimeinen piste aina mukana.
function harvenna(pisteet, max) {
  if (pisteet.length <= max) return pisteet;
  const askel = (pisteet.length - 1) / (max - 1);
  return Array.from({ length: max }, (_, i) => pisteet[Math.round(i * askel)]);
}

function pakollinen(params, nimi) {
  const arvo = (params[nimi] || "").trim();
  if (!arvo) throw new ParametriVirhe(`Parametri puuttuu: ${nimi}`);
  return arvo;
}

function valinta(params, nimi, sallitut, oletus) {
  const arvo = params[nimi] || oletus;
  if (!sallitut.includes(arvo)) throw new ParametriVirhe(`Virheellinen ${nimi}: sallitut ${sallitut.join(", ")}`);
  return arvo;
}

// Funktio palautti null → bottifunktioiden tapa kertoa epäonnistumisesta.
async function vaadi(lupaus, virhe = "Tiedon haku epäonnistui") {
  const tulos = await lupaus;
  if (tulos === null || tulos === undefined) throw new EiDataa(virhe);
  return tulos;
}

/* --- seuratut ulkopaikkakunnat (historian keruu) --- */
const seuratutTiedosto = (historia) => path.join(historia.hakemisto, "seuratut.json");

function seuratutPaikkakunnat(historia) {
  if (!historia) return [];
  try {
    const lista = JSON.parse(fs.readFileSync(seuratutTiedosto(historia), "utf8"));
    return Array.isArray(lista) ? lista.filter(p => typeof p === "string") : [];
  } catch { return []; }
}

function kirjaaSeurattu(historia, paikkakunta) {
  if (!historia || !paikkakunta) return;
  const pieni = paikkakunta.toLowerCase();
  const lista = seuratutPaikkakunnat(historia).filter(p => p.toLowerCase() !== pieni);
  lista.push(paikkakunta);
  const uusi = lista.slice(-SEURATUT_MAX);
  try {
    fs.mkdirSync(historia.hakemisto, { recursive: true });
    fs.writeFileSync(seuratutTiedosto(historia), JSON.stringify(uusi));
  } catch (err) { console.error("[savu-api] seuratut.json:", err.message); }
}

/* --- muunnokset --- */
function muunnaSaa(d) {
  const c = d.current, paiva = d.forecast?.forecastday?.[0];
  return {
    paikka: d.location?.name,
    lampo: c.temp_c,
    tuntuu: c.feelslike_c,
    kuvaus: c.condition?.text,
    koodi: c.condition?.code,
    paiva: c.is_day === 1,
    tuuliMs: Math.round(c.wind_kph / 3.6 * 10) / 10,
    kosteus: c.humidity,
    pilvisyys: c.cloud,
    nakyvyysKm: c.vis_km,
    min: paiva?.day?.mintemp_c ?? null,
    max: paiva?.day?.maxtemp_c ?? null,
    tunnit: (paiva?.hour || []).map(h => ({ ts: h.time_epoch, lampo: h.temp_c, koodi: h.condition?.code, sadeTn: h.chance_of_rain, paiva: h.is_day === 1 }))
  };
}

const sekunneiksi = (aika) => {
  const n = typeof aika === "number" ? aika : Date.parse(aika);
  return Math.floor(n > 1e12 ? n / 1000 : n);
};

function muunnaKoti(mittaukset) {
  const pisteet = (mittaukset || [])
    .map(m => ({ ts: sekunneiksi(m.timestamp), arvo: Number(m.value) }))
    .filter(p => Number.isFinite(p.ts) && Number.isFinite(p.arvo))
    .sort((a, b) => a.ts - b.ts);
  if (!pisteet.length) throw new EiDataa("Kämpän lämpötilaa ei saatu");
  return { nyt: pisteet.at(-1), pisteet };
}

const muunnaKurssi = (k) => ({ ticker: k.ticker, nimi: k.nimi, hinta: k.hinta, muutos: k.muutos, muutosProsentti: k.muutosProsentti, valuutta: k.valuutta });

// Kurssit etusivulle: 1 pv aikaväli → chartPreviousClose = edellinen päätös, eli päivämuutos. Ei graafipisteitä.
function haeKurssit(f, tickerit) {
  const lista = String(tickerit).split(",").map(s => s.trim()).filter(Boolean).slice(0, 10);
  return Promise.all(lista.map(async t => {
    const k = await Promise.resolve().then(() => f.haeOsaketiedot(t, "1d")).catch(() => null);
    return k ? muunnaKurssi(k) : { ticker: t, virhe: "Kurssia ei saatu" };
  }));
}

async function haeSaaMuunnettu(f, paikkakunta) {
  return muunnaSaa(await vaadi(f.haeSaa(paikkakunta), `Säätietoja ei löytynyt: ${paikkakunta}`));
}

const ALKO_TOP = 5;
function alkoLista(f, tuotteet, hintaFn) {
  return [...tuotteet]
    .map(t => ({ t, hinta: hintaFn(t) }))
    .filter(x => Number.isFinite(x.hinta) && x.t.alkoholi_prosentti > 0)
    .sort((a, b) => a.hinta - b.hinta)
    .slice(0, ALKO_TOP)
    .map(({ t, hinta }) => ({ nimi: t.nimi, linkki: t.linkki, tyyppi: t.tyyppi, prosentti: t.alkoholi_prosentti, litrat: t.tilavuus_litraa, hinta: Math.round(hinta * 100) / 100 }));
}

/* --- oikeudet --- */
// Omistaja = .env-avain tai omistajalistan henkilökohtainen avain; muut henkilökohtaiset avaimet = kayttaja.
// kayttaja puuttuu kokonaan vain yksikkötesteissä, joissa käsittelijää kutsutaan suoraan → omistaja.
const onOmistaja = (kayttaja) => !kayttaja || kayttaja.rooli === "omistaja";
function vaadiOmistaja(kayttaja) { if (!onOmistaja(kayttaja)) throw new EiOikeuksia(); }

// Palvelimet, joiden dataa avaimella saa: omistajalle kaikki, muille ne joissa sekä botti että käyttäjä ovat.
async function sallitutGuildit(f, kayttaja) {
  if (onOmistaja(kayttaja)) return (f.haeGuildit && f.haeGuildit()) || [];
  if (!kayttaja.id || !f.kayttajanGuildit) return [];
  return (await f.kayttajanGuildit(kayttaja.id)) || [];
}

async function vaadiGuild(f, kayttaja, guildId) {
  if (onOmistaja(kayttaja) || !guildId) return;
  if (!(await sallitutGuildit(f, kayttaja)).some(g => g.id === guildId)) throw new EiOikeuksia();
}

/* --- reittitaulu --- */
function rakennaReitit() {
  const r = {};
  const get = (polku, fn) => { r[`GET /api/v1/${polku}`] = fn; };

  get("koti", async (p, { funktiot: f, historia, aikakatkaisuMs = 20000, kayttaja }) => {
    const paikkakunta = (p.paikkakunta || "").trim();
    const pysakki = (p.pysakki || "").trim();
    const osakkeet = (p.osakkeet || "BTC-USD,ETH-USD").split(",").map(s => s.trim()).filter(Boolean).slice(0, 10);
    if (paikkakunta && onOmistaja(kayttaja)) kirjaaSeurattu(historia, paikkakunta);
    // Ruutukohtainen aikakatkaisu hieman koko pyynnön rajaa lyhyempi, ettei yksi hidas ruutu vie muitakin.
    const raja = Math.max(10, aikakatkaisuMs - 2000);
    const osat = {
      hsl: () => pysakki ? vaadi(f.haeHslPysakinLahdot(pysakki, p.linja || undefined), "HSL-lähtöjä ei saatu") : Promise.reject(new ParametriVirhe("Pysäkkiä ei ole valittu")),
      saa: () => paikkakunta ? haeSaaMuunnettu(f, paikkakunta) : Promise.reject(new ParametriVirhe("Paikkakuntaa ei ole valittu")),
      koti: async () => { vaadiOmistaja(kayttaja); return muunnaKoti(await vaadi(f.haeKotiMittaukset(), "Kämpän lämpötilaa ei saatu")); },
      kurssit: () => haeKurssit(f, osakkeet.join(",")),
      nimipaivat: async () => f.haeNimipaivat() || [],
      synttarit: async () => { if (!p.guild) return []; await vaadiGuild(f, kayttaja, p.guild); return (await f.haeSynttaritLista(p.guild)) || []; }
    };
    const avaimet = Object.keys(osat);
    const tulokset = await Promise.allSettled(avaimet.map(k => aikakatkaise(Promise.resolve().then(osat[k]), raja)));
    const ulos = {};
    tulokset.forEach((t, i) => {
      ulos[avaimet[i]] = t.status === "fulfilled" ? t.value
        : { virhe: t.reason?.aikakatkaisu ? "Haku kesti liian kauan" : (t.reason instanceof ParametriVirhe || t.reason instanceof EiDataa || t.reason instanceof EiOikeuksia) ? t.reason.message : "Tiedon haku epäonnistui" };
    });
    return ulos;
  });

  get("hsl/lahdot", (p, { funktiot: f }) => vaadi(f.haeHslPysakinLahdot(pakollinen(p, "pysakki"), p.linja || undefined), "HSL-lähtöjä ei saatu"));
  get("hsl/hairiot", (p, { funktiot: f }) => vaadi(f.haeHslHairiot()));
  get("saa", (p, { funktiot: f, historia, kayttaja }) => {
    const paikkakunta = pakollinen(p, "paikkakunta");
    if (p.seuraa === "1" && onOmistaja(kayttaja)) kirjaaSeurattu(historia, paikkakunta);
    return haeSaaMuunnettu(f, paikkakunta);
  });
  get("kurssit", (p, { funktiot: f }) => haeKurssit(f, pakollinen(p, "tickerit")));
  // Botti kerää kämpän lämmön historiaan 15 min välein; tuoreesta historiasta vastataan ilman SATO-kirjautumista.
  get("kotilampo", async (p, { funktiot: f, historia, kayttaja }) => {
    vaadiOmistaja(kayttaja);
    const nyt = Math.floor(Date.now() / 1000);
    const pisteet = historia ? await historia.haeAsync("koti", nyt - 7 * 86400, nyt) : [];
    if (pisteet.length && nyt - pisteet.at(-1).ts <= KOTI_TUORE_S) return { nyt: pisteet.at(-1), pisteet };
    return muunnaKoti(await vaadi(f.haeKotiMittaukset()));
  });

  get("kurssi", async (p, { funktiot: f }) => {
    const aikavali = valinta(p, "aikavali", ["5d", "1mo", "3mo", "1y", "5y"], "1mo");
    return vaadi(f.haeOsaketiedot(pakollinen(p, "ticker"), aikavali), "Kurssia ei löytynyt");
  });
  get("kurssi/haku", async (p, { funktiot: f }) => ({ ticker: await vaadi(f.haeOsakeTicker(pakollinen(p, "q")), "Osaketta ei löytynyt") }));

  get("sahko", (p, { funktiot: f }) => {
    const nakyma = valinta(p, "nakyma", ["tanaan", "huomenna", "kuukausi"], "tanaan");
    if (nakyma === "huomenna") return vaadi(f.haeHuomisenSahko(), "Huomisen hintoja ei ole vielä julkaistu");
    if (nakyma === "kuukausi") return vaadi(f.haeKuukausiSahkoVertailu());
    return vaadi(f.haePorssisahkoData(false));
  });

  get("liikenne/tie", (p, { funktiot: f }) => vaadi(f.haeTiehairot()));
  get("liikenne/juna", (p, { funktiot: f }) => vaadi(f.haeJunahahairot()));
  get("liikenne/meri", (p, { funktiot: f }) => vaadi(f.haeMeriHairot()));

  get("alko", async (p, { funktiot: f }) => {
    const tuotteet = await vaadi(f.haeAlkoTuotteet());
    return { halvinHinta: alkoLista(f, tuotteet, f.alkoEfHinta), halvinAnnos: alkoLista(f, tuotteet, f.alkoAnnosHinta) };
  });

  get("lotto", (p, { funktiot: f }) => vaadi(f.haeLotto()));
  get("eurojackpot", (p, { funktiot: f }) => vaadi(f.haeEurojaska()));
  get("arvonnat", async (p, { funktiot: f }) => {
    const [lotto, ej] = await Promise.allSettled([vaadi(f.haeLotto()), vaadi(f.haeEurojaska())]);
    const tulos = (t) => t.status === "fulfilled" ? t.value : { virhe: "Tulosta ei saatu" };
    return { lotto: tulos(lotto), eurojackpot: tulos(ej) };
  });
  get("tm/uutiset", (p, { funktiot: f }) => vaadi(f.haeTmUutiset()));
  get("th/uusimmat", (p, { funktiot: f }) => vaadi(f.haeTilannehuone("uusimmat")));
  get("th/lista", (p, { funktiot: f }) => vaadi(f.haeTilannehuone("lista")));
  get("th/haku", (p, { funktiot: f }) => {
    const km = p.km ? Number(p.km) : undefined;
    if (km !== undefined && !(km > 0 && km <= 500)) throw new ParametriVirhe("Virheellinen km (1–500)");
    return vaadi(f.haeThLahella(pakollinen(p, "kunta"), km));
  });
  get("leffat", (p, { funktiot: f }) => vaadi(f.haeLeffat(valinta(p, "milloin", ["tanaan", "huomenna"], "tanaan") === "tanaan" ? "tänään" : "huomenna")));
  get("uutiset", (p, { funktiot: f }) => {
    const tyyppi = valinta(p, "tyyppi", ["uusimmat", "luetuimmat"], "uusimmat");
    return vaadi(f.haeAmpparitUutiset(`https://www.ampparit.com/${tyyppi}`, 10));
  });

  get("nimipaivat", async (p, { funktiot: f }) => ({ nimet: f.haeNimipaivat() || [] }));
  get("nimipaiva", async (p, { funktiot: f }) => vaadi(f.haeNimipaivaNimelle(pakollinen(p, "nimi")), "Nimelle ei löytynyt nimipäivää"));
  get("nimihaku/etu", (p, { funktiot: f }) => vaadi(f.haeEtunimihaku(pakollinen(p, "nimi"))));
  get("nimihaku/suku", (p, { funktiot: f }) => vaadi(f.haeSukunimihaku(pakollinen(p, "nimi"))));
  get("liputus", async (p, { funktiot: f }) => ({ liputus: f.haeLiputuspaiva() || null }));
  get("laskurit", async (p, { funktiot: f, kayttaja }) => {
    await vaadiGuild(f, kayttaja, p.guild || "");
    return f.haeLaskurit(p.guild || "") || [];
  });
  get("synttarit", async (p, { funktiot: f, kayttaja }) => {
    const guild = pakollinen(p, "guild");
    await vaadiGuild(f, kayttaja, guild);
    return (await f.haeSynttaritLista(guild)) || [];
  });
  get("guildit", async (p, { funktiot: f, kayttaja }) => sallitutGuildit(f, kayttaja));
  // Sovellus kysyy tämän käynnistyessään: mitä näkymiä näytetään ja mikä palvelin on oletus.
  get("mina", async (p, { funktiot: f, kayttaja }) => ({
    rooli: onOmistaja(kayttaja) ? "omistaja" : "kayttaja",
    kayttaja: kayttaja?.id ? { id: kayttaja.id, nimi: kayttaja.nimi } : null,
    guildit: (await sallitutGuildit(f, kayttaja)).map(g => ({ id: g.id, nimi: g.nimi, ominaisuudet: (f.guildOminaisuudet && f.guildOminaisuudet(g.id)) || {} }))
  }));

  get("uni", async (p, { funktiot: f }) => {
    const luku = (n, min, max) => {
      const v = Number(pakollinen(p, n));
      if (!Number.isFinite(v) || v < min || v > max) throw new ParametriVirhe(`Virheellinen ${n} (${min}–${max})`);
      return v;
    };
    return f.laskeUnipisteet({
      minuutit: luku("tunnit", 0, 16) * 60,
      syva: luku("syva", 0, 100), kevyt: luku("kevyt", 0, 100), rem: luku("rem", 0, 100),
      heraamiset: luku("heraamiset", 0, 30)
    });
  });

  get("savu", async (p, { funktiot: f, kayttaja }) => {
    vaadiOmistaja(kayttaja);
    const [pp2, tm] = await Promise.allSettled([Promise.resolve().then(() => f.haePP2Palvelin()), Promise.resolve().then(() => f.haeOmaTMPalvelinTila())]);
    return {
      cpu: f.haeSavuLampotila(),
      uptimeS: f.uptimeS(),
      kuorma: f.kuorma(),
      pp2: pp2.status === "fulfilled" ? pp2.value : null,
      tm: tm.status === "fulfilled" ? tm.value : null
    };
  });

  get("historia", async (p, { historia, kayttaja }) => {
    const sarja = pakollinen(p, "sarja");
    if (!sarja.startsWith("ulko:")) vaadiOmistaja(kayttaja);
    const nyt = Math.floor(Date.now() / 1000);
    const alku = p.alku ? Number(p.alku) : nyt - 86400;
    const loppu = p.loppu ? Number(p.loppu) : nyt;
    if (!Number.isFinite(alku) || !Number.isFinite(loppu) || alku > loppu) throw new ParametriVirhe("Virheellinen aikaväli");
    if (loppu - alku > HISTORIA_MAX_S) throw new ParametriVirhe("Aikaväli on liian pitkä (enintään 366 päivää)");
    if (valinta(p, "muoto", ["json", "csv"], "json") === "csv") {
      const pv = (ts) => new Date(ts * 1000).toISOString().slice(0, 10);
      return raaka(await historia.csvAsync(sarja, alku, loppu), "text/csv; charset=utf-8", `${sarja.replace(/[^\wåäö-]/gi, "_")}_${pv(alku)}_${pv(loppu)}.csv`);
    }
    return { sarja, pisteet: harvenna(await historia.haeAsync(sarja, alku, loppu), HISTORIA_MAX_PISTEET) };
  });
  get("historia/sarjat", async (p, { historia, kayttaja }) => (vaadiOmistaja(kayttaja), { sarjat: historia.sarjat(), seuratut: seuratutPaikkakunnat(historia) }));

  return r;
}

// Kaikki reitit esimerkkiparametreineen (testit + dokumentaatio).
const REITIT = {
  "koti": "paikkakunta=Tampere&pysakki=Kamppi&guild=1",
  "hsl/lahdot": "pysakki=Kamppi&linja=20", "hsl/hairiot": "", "saa": "paikkakunta=Tampere", "kotilampo": "",
  "kurssi": "ticker=BTC-USD&aikavali=1y", "kurssit": "tickerit=BTC-USD,ETH-USD", "kurssi/haku": "q=Nokia", "sahko": "nakyma=tanaan",
  "liikenne/tie": "", "liikenne/juna": "", "liikenne/meri": "", "alko": "", "lotto": "", "eurojackpot": "", "arvonnat": "",
  "tm/uutiset": "", "th/uusimmat": "", "th/lista": "", "th/haku": "kunta=Tampere&km=20", "leffat": "milloin=tanaan",
  "uutiset": "tyyppi=uusimmat", "nimipaivat": "", "nimipaiva": "nimi=Aapo", "nimihaku/etu": "nimi=Aapo", "nimihaku/suku": "nimi=Virtanen",
  "liputus": "", "laskurit": "guild=1", "synttarit": "guild=1", "guildit": "", "mina": "",
  "uni": "tunnit=7&syva=20&kevyt=50&rem=20&heraamiset=2", "savu": "",
  "historia": "sarja=koti", "historia/sarjat": ""
};

module.exports = { rakennaReitit, seuratutPaikkakunnat, kirjaaSeurattu, REITIT, muunnaSaa, muunnaKoti };
