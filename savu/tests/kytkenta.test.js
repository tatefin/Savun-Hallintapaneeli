const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { kytkeSavuApi, rakennaKaareet } = require("../savuapi-kytkenta.js");
const { kirjaaSeurattu } = require("../api-reitit.js");

function stubCron() {
  const ajastukset = [];
  return { ajastukset, schedule: (lauseke, fn, opts) => { ajastukset.push({ lauseke, fn, opts }); return { stop() {} }; } };
}

const botti = (yli = {}) => ({
  haeSavuLampotila: () => 47.5,
  haeSaa: async () => ({ current: { temp_c: -3.5 } }),
  haeKotiMittaukset: async () => [{ timestamp: 1700000000000, value: 21.1 }, { timestamp: 1700003600000, value: 21.4 }],
  ...yli
});

const hakemisto = () => fs.mkdtempSync(path.join(os.tmpdir(), "kytkenta-"));
const ajaKaikki = (cron, lauseke) => Promise.all(cron.ajastukset.filter(a => a.lauseke === lauseke).map(a => a.fn()));

test("ilman avainta api ei käynnisty mutta keruu-cronit ajastuvat", async () => {
  const cron = stubCron();
  const { palvelin } = await kytkeSavuApi({ cron, botti: botti(), env: {}, hakemisto: hakemisto() });
  assert.equal(palvelin, null);
  assert.deepEqual(cron.ajastukset.map(a => a.lauseke).sort(), ["* * * * *", "*/10 * * * *", "*/15 * * * *", "30 4 * * *"]);
  for (const a of cron.ajastukset) assert.equal(a.opts.timezone, "Europe/Helsinki");
});

test("cpu-cron kirjoittaa savu_cpu-pisteen", async () => {
  const cron = stubCron();
  const { historia } = await kytkeSavuApi({ cron, botti: botti(), env: {}, hakemisto: hakemisto() });
  await ajaKaikki(cron, "* * * * *");
  const pisteet = historia.hae("savu_cpu", 0, 4e9);
  assert.equal(pisteet.length, 1);
  assert.equal(pisteet[0].arvo, 47.5);
});

test("koti-cron kahdesti samoilla pisteillä → ei duplikaatteja", async () => {
  const cron = stubCron();
  const { historia } = await kytkeSavuApi({ cron, botti: botti(), env: {}, hakemisto: hakemisto() });
  await ajaKaikki(cron, "*/15 * * * *");
  await ajaKaikki(cron, "*/15 * * * *");
  assert.deepEqual(historia.hae("koti", 0, 4e9), [{ ts: 1700000000, arvo: 21.1 }, { ts: 1700003600, arvo: 21.4 }]);
});

test("ulko-cron hakee jokaisen seuratun paikkakunnan", async () => {
  const cron = stubCron();
  const haetut = [];
  const { historia } = await kytkeSavuApi({
    cron, env: {}, hakemisto: hakemisto(),
    botti: botti({ haeSaa: async (p) => { haetut.push(p); return { current: { temp_c: p === "Oulu" ? -10 : -2 } }; } })
  });
  kirjaaSeurattu(historia, "Oulu");
  kirjaaSeurattu(historia, "Turku");
  await ajaKaikki(cron, "*/10 * * * *");
  assert.deepEqual(haetut, ["Oulu", "Turku"]);
  assert.equal(historia.hae("ulko:Oulu", 0, 4e9)[0].arvo, -10);
});

test("keruuvirhe ei heitä cronista ulos", async () => {
  const cron = stubCron();
  await kytkeSavuApi({ cron, env: {}, hakemisto: hakemisto(), botti: botti({ haeKotiMittaukset: async () => { throw new Error("x"); }, haeSavuLampotila: () => null }) });
  await ajaKaikki(cron, "*/15 * * * *");
  await ajaKaikki(cron, "* * * * *");
});

test("avaimella api käynnistyy annettuun porttiin", async () => {
  const { palvelin } = await kytkeSavuApi({ cron: stubCron(), botti: botti(), env: { SAVU_API_KEY: "a", SAVU_API_PORT: "0" }, hakemisto: hakemisto() });
  try {
    const r = await fetch(`http://127.0.0.1:${palvelin.address().port}/api/v1/savu`, { headers: { Authorization: "Bearer a" } });
    assert.equal(r.status, 200);
  } finally { palvelin.close(); }
});

/* --- kääreet --- */
const kaareDeps = () => ({
  lueJSON: () => ({ "01-02": ["Aapo"], "03-04": ["Matti"] }),
  lueGuildJSON: () => ({ "12-20": ["Pekka"], "12-21": ["Liisa"], "06-01": ["Kesä"] }),
  loadGuildConfig: () => ({ laskurit: { joulu: {}, juhannus: {}, mukautetut: [{ id: "a1", nimi: "Lomat" }] } }),
  Laskurit: { laskuriKohteet: () => ({ joulu: 1800000000000, juhannus: null, "muk:a1": 1790000000000 }) },
  client: { guilds: { cache: new Map([["1", { id: "1", name: "Savu" }]]) } }
});

test("haeSynttaritLista: seuraavat 30 pv, tänään ensin", async () => {
  const k = rakennaKaareet(kaareDeps());
  const nyt = new Date(2026, 11, 20, 12);
  assert.deepEqual(await k.haeSynttaritLista("1", nyt), [
    { paiva: "12-20", nimet: ["Pekka"], paivia: 0 },
    { paiva: "12-21", nimet: ["Liisa"], paivia: 1 }
  ]);
});

test("haeSynttaritLista: <@id> muutetaan näyttönimeksi, tuntematon jää ennalleen", async () => {
  const deps = kaareDeps();
  deps.lueGuildJSON = () => ({ "12-20": ["<@111>", "<@!222>", "<@333>", "Pekka"] });
  deps.client = { guilds: { cache: new Map([["1", { id: "1", name: "Savu", members: { cache: new Map([["111", { displayName: "Jäsen Yksi" }]]) } }]]) },
    users: { cache: new Map([["222", { globalName: null, username: "kaksi" }]]) } };
  const k = rakennaKaareet(deps);
  assert.deepEqual((await k.haeSynttaritLista("1", new Date(2026, 11, 20)))[0].nimet, ["Jäsen Yksi", "kaksi", "<@333>", "Pekka"]);
});

test("haeSynttaritLista: välimuistista puuttuva jäsen haetaan Discordista", async () => {
  const deps = kaareDeps();
  deps.lueGuildJSON = () => ({ "12-20": ["<@444>", "<@555>"] });
  const haetut = [];
  deps.client = {
    guilds: { cache: new Map([["1", { members: { cache: new Map(), fetch: async (id) => { haetut.push(id); if (id === "444") return { displayName: "Haettu" }; throw new Error("Unknown Member"); } } }]]) },
    users: { cache: new Map(), fetch: async (id) => ({ globalName: id === "555" ? "Käyttäjä" : null, username: "u" }) }
  };
  const k = rakennaKaareet(deps);
  assert.deepEqual((await k.haeSynttaritLista("1", new Date(2026, 11, 20)))[0].nimet, ["Haettu", "Käyttäjä"]);
  assert.deepEqual(haetut, ["444", "555"]);
});

test("haeNimipaivaNimelle: kirjainkoosta riippumaton, null jos ei löydy", () => {
  const k = rakennaKaareet(kaareDeps());
  assert.deepEqual(k.haeNimipaivaNimelle("matti", new Date(2026, 0, 1)), { nimi: "matti", paivat: ["03-04"], seuraava: "03-04", paivia: 62 });
  assert.equal(k.haeNimipaivaNimelle("eiole"), null);
});

test("haeLaskurit ja haeGuildit", () => {
  const k = rakennaKaareet(kaareDeps());
  assert.deepEqual(k.haeLaskurit("1"), [
    { avain: "joulu", nimi: "Joulu", kohde: 1800000000 },
    { avain: "muk:a1", nimi: "Lomat", kohde: 1790000000 }
  ]);
  assert.deepEqual(k.haeGuildit(), [{ id: "1", nimi: "Savu" }]);
});

test("tyhjä SAVU_API_PORT → oletusportti, ei satunnaista", async () => {
  const { porttiAsetuksesta } = require("../savuapi-kytkenta.js");
  assert.equal(porttiAsetuksesta(undefined), 3310);
  assert.equal(porttiAsetuksesta(""), 3310);
  assert.equal(porttiAsetuksesta("  "), 3310);
  assert.equal(porttiAsetuksesta("3399"), 3399);
  assert.equal(porttiAsetuksesta("0"), 0);
});

test("siivous-cron ajastetaan kerran vuorokaudessa", async () => {
  const cron = stubCron();
  await kytkeSavuApi({ cron, botti: botti(), env: {}, hakemisto: hakemisto() });
  assert.ok(cron.ajastukset.some(a => a.lauseke === "30 4 * * *"));
});

test("kayttajanGuildit: vain palvelimet joissa käyttäjä on jäsen, tulos välimuistissa", async () => {
  const deps = kaareDeps();
  let hakuja = 0;
  const jasenet = { "1": ["11"], "2": [] };
  const guild = (id, name) => ({ id, name, members: { cache: new Map(), fetch: async (u) => { hakuja++; if (jasenet[id].includes(u)) return { id: u }; throw new Error("Unknown Member"); } } });
  deps.client = { guilds: { cache: new Map([["1", guild("1", "A")], ["2", guild("2", "B")]]) } };
  const k = rakennaKaareet(deps);
  assert.deepEqual(await k.kayttajanGuildit("11"), [{ id: "1", nimi: "A" }]);
  assert.deepEqual(await k.kayttajanGuildit("11"), [{ id: "1", nimi: "A" }]);
  assert.equal(hakuja, 2);
  assert.deepEqual(await k.kayttajanGuildit("22"), []);
});

test("guildOminaisuudet ja omistajat configista", () => {
  const deps = kaareDeps();
  deps.loadGuildConfig = () => ({ features: { saa: false }, laskurit: {} });
  deps.loadConfig = () => ({ lampoKotiAllowedUserIds: ["99"] });
  const k = rakennaKaareet(deps);
  assert.deepEqual(k.guildOminaisuudet("1"), { saa: false });
  assert.deepEqual(k.omistajat(), ["99"]);
});

test("henkilökohtainen avain toimii kytketyssä rajapinnassa, omistajalista configista", async () => {
  const { luoAvaimet } = require("../api-avaimet.js");
  const h = hakemisto();
  const tiedosto = path.join(h, "avaimet.json");
  const avain = luoAvaimet(tiedosto).luo("11", "alice");
  let omistajat = [];
  const { palvelin } = await kytkeSavuApi({ cron: stubCron(), botti: botti({ omistajat: () => omistajat, uptimeS: () => 1, kuorma: () => [0], haePP2Palvelin: async () => null, haeOmaTMPalvelinTila: async () => null }),
    env: { SAVU_API_KEY: "a", SAVU_API_PORT: "0", SAVU_API_AVAIMET: tiedosto }, hakemisto: h });
  try {
    const hae = () => fetch(`http://127.0.0.1:${palvelin.address().port}/api/v1/savu`, { headers: { Authorization: `Bearer ${avain}` } });
    assert.equal((await hae()).status, 403);
    omistajat = ["11"];
    assert.equal((await hae()).status, 200);
  } finally { palvelin.close(); }
});
