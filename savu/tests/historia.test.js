const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { luoHistoria, turvallinenNimi } = require("../historia.js");

const uusiHakemisto = () => fs.mkdtempSync(path.join(os.tmpdir(), "historia-"));

test("lisaa+hae palauttaa pisteet aikajärjestyksessä ja rajaa aikavälin", () => {
  const h = luoHistoria(uusiHakemisto());
  h.lisaa("koti", 300, 21.3);
  h.lisaa("koti", 100, 21.1);
  h.lisaa("koti", 200, 21.2);
  h.lisaa("koti", 400, 21.4);
  assert.deepEqual(h.hae("koti", 100, 300), [
    { ts: 100, arvo: 21.1 }, { ts: 200, arvo: 21.2 }, { ts: 300, arvo: 21.3 }
  ]);
});

test("sama ts kahdesti tallentuu kerran", () => {
  const dir = uusiHakemisto();
  luoHistoria(dir).lisaa("koti", 100, 21);
  const h = luoHistoria(dir); // uusi instanssi: dedupe ei saa nojata pelkkään muistiin
  h.lisaa("koti", 100, 21);
  h.lisaa("koti", 100, 22);
  assert.deepEqual(h.hae("koti", 0, 1000), [{ ts: 100, arvo: 21 }]);
});

test("pisteet jakautuvat päivätiedostoihin UTC-päivän mukaan", () => {
  const dir = uusiHakemisto();
  const h = luoHistoria(dir);
  h.lisaa("savu_cpu", 1792886400 - 60, 50); // 2026-10-24 23:59 UTC
  h.lisaa("savu_cpu", 1792886400, 51);      // 2026-10-25 00:00 UTC
  assert.deepEqual(fs.readdirSync(path.join(dir, "savu_cpu")).sort(), ["2026-10-24.csv", "2026-10-25.csv"]);
});

test("csv: BOM, otsikko aika;arvo;utc, desimaalipilkku", () => {
  const h = luoHistoria(uusiHakemisto());
  h.lisaa("koti", 1792886400, 21.55);
  const csv = h.csv("koti", 0, 2e9);
  assert.ok(csv.startsWith("\uFEFFaika;arvo;utc\n"));
  assert.match(csv, /;21,55;/);
});

test("sarjat listaa tallennetut sarjat", () => {
  const h = luoHistoria(uusiHakemisto());
  h.lisaa("ulko:Tampere", 1, 1);
  h.lisaa("koti", 1, 1);
  assert.deepEqual(h.sarjat().sort(), ["koti", "ulko_tampere"]);
});

test("turvallinenNimi", () => {
  assert.equal(turvallinenNimi("ulko:Tampere"), "ulko_tampere");
  assert.equal(turvallinenNimi("ulko:Hämeenlinna"), "ulko_hämeenlinna");
  const n = turvallinenNimi("../x/y");
  assert.ok(!n.includes("/") && !n.includes(".."), n);
});

test("haeAsync palauttaa saman kuin hae", async () => {
  const h = luoHistoria(uusiHakemisto());
  for (let i = 0; i < 50; i++) h.lisaa("koti", 1792800000 + i * 3600, 20 + i / 10);
  assert.deepEqual(await h.haeAsync("koti", 1792800000, 1792900000), h.hae("koti", 1792800000, 1792900000));
});

test("csv: kolmas sarake utc erottaa lokakuun toistuvan tunnin", () => {
  const h = luoHistoria(uusiHakemisto());
  h.lisaa("koti", 1792886400, 19);
  h.lisaa("koti", 1792890000, 20);
  assert.equal(h.csv("koti", 0, 2e9),
    "\uFEFFaika;arvo;utc\n2026-10-25 03:00;19;2026-10-25T00:00:00Z\n2026-10-25 03:00;20;2026-10-25T01:00:00Z\n");
});

test("siivoa poistaa vanhat päivätiedostot", () => {
  const dir = uusiHakemisto();
  const h = luoHistoria(dir);
  const nyt = 1797670000;
  h.lisaa("savu_cpu", nyt - 500 * 86400, 1);
  h.lisaa("savu_cpu", nyt - 10 * 86400, 2);
  assert.equal(h.siivoa(400, nyt), 1);
  assert.deepEqual(h.hae("savu_cpu", 0, nyt).map(p => p.arvo), [2]);
});
