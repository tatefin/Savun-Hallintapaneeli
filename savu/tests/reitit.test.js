const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { luoApi } = require("../api.js");
const { luoHistoria } = require("../historia.js");
const { rakennaReitit, seuratutPaikkakunnat, REITIT } = require("../api-reitit.js");

const AVAIN = "k";
const SAA = {
  location: { name: "Tampere" },
  current: { temp_c: -4.2, feelslike_c: -8, condition: { text: "Pilvistä", code: 1006 }, is_day: 1, wind_kph: 10.8, humidity: 90, cloud: 100, vis_km: 10 },
  forecast: { forecastday: [{ day: { mintemp_c: -6, maxtemp_c: -2 }, hour: [{ time_epoch: 1, temp_c: -5, condition: { code: 1006 }, chance_of_rain: 0 }] }] }
};
const stubit = () => ({
  haeHslPysakinLahdot: async () => [{ pysakki: "Kamppi", linja: "20", suunta: "Munkkiniemi", hetki: 1800000000, aika: "12:00" }],
  haeHslHairiot: async () => [{ otsikko: "x" }],
  haeSaa: async () => SAA,
  haeKotiMittaukset: async () => [{ timestamp: 1700000000000, value: 21.6 }],
  haeSavuLampotila: () => 48.5,
  haeOsaketiedot: async (t) => ({ nimi: t, ticker: t, valuutta: "USD", hinta: 1, muutos: 0.1, muutosProsentti: 1, pisteet: [{ pvm: new Date(0), hinta: 1 }] }),
  haeOsakeTicker: async () => "NOKIA.HE",
  haePorssisahkoData: async () => ({ halvin: {}, kallein: {}, keski: "1", kaikki: [] }),
  haeHuomisenSahko: async () => ({ x: 1 }),
  haeKuukausiSahkoVertailu: async () => ({ x: 1 }),
  haeTiehairot: async () => [], haeJunahahairot: async () => [], haeMeriHairot: async () => [],
  haeAlkoTuotteet: async () => [{ nimi: "a", alkoholi_prosentti: 5, tilavuus_litraa: 0.33 }],
  alkoEfHinta: () => 1, alkoAnnosHinta: () => 2,
  haeLotto: async () => ({ paiva: "1.1.2026" }), haeEurojaska: async () => ({ paiva: "1.1.2026" }),
  haeTmUutiset: async () => [], haeTilannehuone: async () => [], haeThLahella: async () => [],
  haeLeffat: async () => [], haeAmpparitUutiset: async () => [],
  haeEtunimihaku: async () => ({ found: false }), haeSukunimihaku: async () => ({ found: false }),
  haeNimipaivat: () => ["Aapo"], haeNimipaivaNimelle: () => ({ paivat: ["1-1"] }), haeLiputuspaiva: () => null,
  haeSynttaritLista: () => [], haeLaskurit: () => [], haeGuildit: () => [{ id: "1", nimi: "A" }],
  haePP2Palvelin: async () => null, haeOmaTMPalvelinTila: async () => ({ online: false }),
  laskeUnipisteet: () => ({ kokonais: 80, osat: {} }), uptimeS: () => 100, kuorma: () => [0.1, 0.2, 0.3]
});

async function palvelin(funktiot = stubit(), historia = luoHistoria(fs.mkdtempSync(path.join(os.tmpdir(), "reitit-")))) {
  const api = luoApi({ avain: AVAIN, funktiot, historia, reitit: rakennaReitit() });
  const p = await api.kaynnista(0);
  const url = `http://127.0.0.1:${p.address().port}`;
  return {
    historia,
    hae: (polku) => fetch(url + polku, { headers: { Authorization: `Bearer ${AVAIN}` } }),
    sulje: () => new Promise(r => p.close(r))
  };
}

test("koti: yksi ruutu heittää, muut palautuvat", async () => {
  const f = stubit();
  f.haeSaa = async () => { throw new Error("rikki"); };
  const s = await palvelin(f);
  try {
    const j = await (await s.hae("/api/v1/koti?paikkakunta=Tampere&pysakki=Kamppi&osakkeet=BTC-USD,ETH-USD&guild=1")).json();
    assert.equal(j.ok, true);
    assert.ok(j.data.saa.virhe);
    assert.equal(j.data.hsl[0].linja, "20");
    assert.equal(j.data.kurssit.length, 2);
    assert.deepEqual(j.data.nimipaivat, ["Aapo"]);
    assert.equal(j.data.koti.nyt.arvo, 21.6);
  } finally { await s.sulje(); }
});

test("koti kirjaa paikkakunnan seurattaviin, max 3 viimeisintä", async () => {
  const s = await palvelin();
  try {
    for (const p of ["Oulu", "Turku", "Tampere", "Espoo"]) await s.hae(`/api/v1/koti?paikkakunta=${p}`);
    assert.deepEqual(seuratutPaikkakunnat(s.historia), ["Turku", "Tampere", "Espoo"]);
    await s.hae(`/api/v1/koti?paikkakunta=turku`);
    assert.deepEqual(seuratutPaikkakunnat(s.historia), ["Tampere", "Espoo", "turku"]);
  } finally { await s.sulje(); }
});

test("historia csv: Content-Type text/csv ja BOM", async () => {
  const s = await palvelin();
  try {
    s.historia.lisaa("koti", 1792886400, 21.5);
    const r = await s.hae("/api/v1/historia?sarja=koti&alku=1792800000&loppu=1792900000&muoto=csv");
    assert.match(r.headers.get("content-type"), /^text\/csv/);
    assert.match(r.headers.get("content-disposition"), /attachment; filename="koti_/);
    const tavut = new Uint8Array(await r.arrayBuffer());
    assert.deepEqual([...tavut.slice(0, 3)], [0xef, 0xbb, 0xbf]);
  } finally { await s.sulje(); }
});

test("hsl/lahdot ilman pysakki-parametria → 400", async () => {
  const s = await palvelin();
  try {
    const r = await s.hae("/api/v1/hsl/lahdot");
    assert.equal(r.status, 400);
    assert.equal((await r.json()).virhe, "Parametri puuttuu: pysakki");
  } finally { await s.sulje(); }
});

test("jokainen reitti vastaa 200:lla kun stub palauttaa dataa", async () => {
  const s = await palvelin();
  try {
    for (const [polku, query] of Object.entries(REITIT)) {
      const r = await s.hae(`/api/v1/${polku}${query ? "?" + query : ""}`);
      assert.equal(r.status, 200, `${polku}: ${await r.clone().text()}`);
    }
  } finally { await s.sulje(); }
});

test("kurssit: monta tickeriä, epäonnistunut merkitään virheeksi", async () => {
  const f = stubit();
  f.haeOsaketiedot = async (t) => t === "HUONO" ? null : { nimi: t, ticker: t, valuutta: "USD", hinta: 2, muutos: -1, muutosProsentti: -33, pisteet: [] };
  const s = await palvelin(f);
  try {
    const j = await (await s.hae("/api/v1/kurssit?tickerit=BTC-USD,HUONO")).json();
    assert.equal(j.data[0].ticker, "BTC-USD");
    assert.equal(j.data[0].pisteet, undefined);
    assert.deepEqual(j.data[1], { ticker: "HUONO", virhe: "Kurssia ei saatu" });
  } finally { await s.sulje(); }
});

test("saa seuraa=1 kirjaa paikkakunnan seurattaviin, ilman ei", async () => {
  const s = await palvelin();
  try {
    await s.hae("/api/v1/saa?paikkakunta=Oulu");
    assert.deepEqual(seuratutPaikkakunnat(s.historia), []);
    await s.hae("/api/v1/saa?paikkakunta=Oulu&seuraa=1");
    assert.deepEqual(seuratutPaikkakunnat(s.historia), ["Oulu"]);
  } finally { await s.sulje(); }
});

test("kurssit käyttää 1d-aikaväliä (päivämuutos, ei 5 pv)", async () => {
  const f = stubit();
  const valit = [];
  f.haeOsaketiedot = async (t, r) => { valit.push(r); return { nimi: t, ticker: t, valuutta: "USD", hinta: 1, muutos: 0, muutosProsentti: 0, pisteet: [] }; };
  const s = await palvelin(f);
  try {
    await s.hae("/api/v1/kurssit?tickerit=BTC-USD");
    assert.deepEqual(valit, ["1d"]);
  } finally { await s.sulje(); }
});

test("historia: yli 366 pv aikaväli → 400", async () => {
  const s = await palvelin();
  try {
    const r = await s.hae(`/api/v1/historia?sarja=koti&alku=0&loppu=${367 * 86400}`);
    assert.equal(r.status, 400);
  } finally { await s.sulje(); }
});

test("historia json harvennetaan enintään 2000 pisteeseen, csv sisältää kaikki", async () => {
  const s = await palvelin();
  try {
    for (let i = 0; i < 5000; i++) s.historia.lisaa("savu_cpu", 1797000000 + i * 60, 40 + (i % 10));
    const j = await (await s.hae(`/api/v1/historia?sarja=savu_cpu&alku=1797000000&loppu=${1797000000 + 5000 * 60}`)).json();
    assert.ok(j.data.pisteet.length <= 2000 && j.data.pisteet.length > 1000, String(j.data.pisteet.length));
    assert.equal(j.data.pisteet[0].ts, 1797000000);
    const csv = await (await s.hae(`/api/v1/historia?sarja=savu_cpu&alku=1797000000&loppu=${1797000000 + 5000 * 60}&muoto=csv`)).text();
    assert.equal(csv.trim().split("\n").length, 5001);
  } finally { await s.sulje(); }
});

test("kotilampo palvelee historiasta ilman SATO-kirjautumista, kun historiaa on", async () => {
  const f = stubit();
  let satoKutsut = 0;
  f.haeKotiMittaukset = async () => { satoKutsut++; return [{ timestamp: 1700000000000, value: 20 }]; };
  const s = await palvelin(f);
  try {
    const nyt = Math.floor(Date.now() / 1000);
    s.historia.lisaa("koti", nyt - 7200, 21.0);
    s.historia.lisaa("koti", nyt - 3600, 21.5);
    const j = await (await s.hae("/api/v1/kotilampo")).json();
    assert.equal(satoKutsut, 0);
    assert.equal(j.data.nyt.arvo, 21.5);
    assert.equal(j.data.pisteet.length, 2);
  } finally { await s.sulje(); }
});

test("kotilampo hakee SATOsta, jos historia on tyhjä tai yli 2 h vanha", async () => {
  const f = stubit();
  let satoKutsut = 0;
  f.haeKotiMittaukset = async () => { satoKutsut++; return [{ timestamp: Date.now(), value: 22 }]; };
  const s = await palvelin(f);
  try {
    s.historia.lisaa("koti", Math.floor(Date.now() / 1000) - 3 * 3600, 21.0);
    const j = await (await s.hae("/api/v1/kotilampo")).json();
    assert.equal(satoKutsut, 1);
    assert.equal(j.data.nyt.arvo, 22);
  } finally { await s.sulje(); }
});

test("arvonnat: lotto ja eurojackpot yhdellä kutsulla, epäonnistunut merkitään", async () => {
  const f = stubit();
  f.haeLotto = async () => null;
  const s = await palvelin(f);
  try {
    const j = await (await s.hae("/api/v1/arvonnat")).json();
    assert.deepEqual(j.data.lotto, { virhe: "Tulosta ei saatu" });
    assert.equal(j.data.eurojackpot.paiva, "1.1.2026");
  } finally { await s.sulje(); }
});

/* --- henkilökohtaiset avaimet: kayttaja-rooli --- */
async function kayttajanPalvelin(f = stubit(), historia = luoHistoria(fs.mkdtempSync(path.join(os.tmpdir(), "reitit-")))) {
  f.kayttajanGuildit = async (id) => id === "11" ? [{ id: "1", nimi: "A" }] : [];
  f.guildOminaisuudet = (g) => g === "1" ? { saa: true, osake: false } : {};
  f.haeGuildit = () => [{ id: "1", nimi: "A" }, { id: "2", nimi: "B" }];
  f.haeSynttaritLista = async (g) => [{ paiva: "01-01", nimet: [`g${g}`], paivia: 1 }];
  f.haeLaskurit = (g) => [{ avain: "joulu", nimi: `g${g}`, kohde: 1 }];
  const api = luoApi({ avain: AVAIN, funktiot: f, historia, reitit: rakennaReitit(), tunnista: (a) => a === "savu_a" ? { id: "11", nimi: "alice" } : null });
  const p = await api.kaynnista(0);
  const url = `http://127.0.0.1:${p.address().port}`;
  const hae = (polku, avain = "savu_a") => fetch(url + polku, { headers: { Authorization: `Bearer ${avain}` } });
  return { historia, hae, sulje: () => new Promise(r => p.close(r)) };
}

test("kayttaja: omistajan reitit 403", async () => {
  const s = await kayttajanPalvelin();
  try {
    for (const polku of ["kotilampo", "savu", "historia/sarjat", "historia?sarja=koti", "historia?sarja=savu_cpu", "historia?sarja=koti&muoto=csv"]) {
      const r = await s.hae(`/api/v1/${polku}`);
      assert.equal(r.status, 403, polku);
      assert.deepEqual(await r.json(), { ok: false, virhe: "Ei oikeuksia" });
    }
    assert.equal((await s.hae("/api/v1/historia?sarja=ulko:Tampere")).status, 200);
    assert.equal((await s.hae("/api/v1/kotilampo", AVAIN)).status, 200);
  } finally { await s.sulje(); }
});

test("kayttaja: ei lisää seurattuja paikkakuntia", async () => {
  const s = await kayttajanPalvelin();
  try {
    await s.hae("/api/v1/saa?paikkakunta=Oulu&seuraa=1");
    await s.hae("/api/v1/koti?paikkakunta=Kuopio");
    assert.deepEqual(seuratutPaikkakunnat(s.historia), []);
  } finally { await s.sulje(); }
});

test("kayttaja: vain omien palvelinten synttärit ja laskurit", async () => {
  const s = await kayttajanPalvelin();
  try {
    assert.equal((await (await s.hae("/api/v1/synttarit?guild=1")).json()).data[0].nimet[0], "g1");
    assert.equal((await s.hae("/api/v1/synttarit?guild=2")).status, 403);
    assert.equal((await s.hae("/api/v1/laskurit?guild=2")).status, 403);
    assert.equal((await (await s.hae("/api/v1/laskurit?guild=1")).json()).data[0].nimi, "g1");
    assert.deepEqual((await (await s.hae("/api/v1/guildit")).json()).data, [{ id: "1", nimi: "A" }]);
    assert.equal((await (await s.hae("/api/v1/guildit", AVAIN)).json()).data.length, 2);
  } finally { await s.sulje(); }
});

test("kayttaja: koti-koosteessa ei kotia eikä vieraan palvelimen synttäreitä", async () => {
  const s = await kayttajanPalvelin();
  try {
    let d = (await (await s.hae("/api/v1/koti?paikkakunta=Tampere&guild=2")).json()).data;
    assert.deepEqual(d.koti, { virhe: "Ei oikeuksia" });
    assert.deepEqual(d.synttarit, { virhe: "Ei oikeuksia" });
    assert.equal(d.saa.paikka, "Tampere");
    d = (await (await s.hae("/api/v1/koti?guild=1")).json()).data;
    assert.equal(d.synttarit[0].nimet[0], "g1");
  } finally { await s.sulje(); }
});

test("mina: rooli, käyttäjä ja palvelimet ominaisuuksineen", async () => {
  const s = await kayttajanPalvelin();
  try {
    assert.deepEqual((await (await s.hae("/api/v1/mina")).json()).data, {
      rooli: "kayttaja", kayttaja: { id: "11", nimi: "alice" },
      guildit: [{ id: "1", nimi: "A", ominaisuudet: { saa: true, osake: false } }]
    });
    const o = (await (await s.hae("/api/v1/mina", AVAIN)).json()).data;
    assert.equal(o.rooli, "omistaja");
    assert.equal(o.kayttaja, null);
    assert.deepEqual(o.guildit.map(g => g.id), ["1", "2"]);
  } finally { await s.sulje(); }
});
