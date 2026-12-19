const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { luoAvaimet } = require("../api-avaimet.js");

const tiedosto = () => path.join(fs.mkdtempSync(path.join(os.tmpdir(), "avaimet-")), "data", "api-avaimet.json");

test("luo palauttaa savu_-avaimen ja tiedostoon tallentuu vain tiiviste", () => {
  const t = tiedosto();
  const a = luoAvaimet(t);
  const avain = a.luo("123", "tate");
  assert.match(avain, /^savu_[A-Za-z0-9_-]{43}$/);
  const sisalto = fs.readFileSync(t, "utf8");
  assert.ok(!sisalto.includes(avain.slice(5)));
  assert.deepEqual(a.tunnista(avain), { id: "123", nimi: "tate" });
  assert.ok(a.tila("123").luotu);
  assert.equal(fs.statSync(t).mode & 0o777, 0o600);
});

test("uusi avain korvaa vanhan", () => {
  const a = luoAvaimet(tiedosto());
  const vanha = a.luo("1", "x");
  const uusi = a.luo("1", "x");
  assert.equal(a.tunnista(vanha), null);
  assert.equal(a.tunnista(uusi).id, "1");
});

test("poista mitätöi avaimen", () => {
  const a = luoAvaimet(tiedosto());
  const avain = a.luo("1", "x");
  assert.equal(a.poista("1"), true);
  assert.equal(a.poista("1"), false);
  assert.equal(a.tunnista(avain), null);
  assert.equal(a.tila("1"), null);
});

test("toinen instanssi näkee muutokset (paneeli kirjoittaa, botti lukee)", () => {
  const t = tiedosto();
  const botti = luoAvaimet(t), paneeli = luoAvaimet(t);
  assert.equal(botti.tunnista("savu_eiole"), null);
  const avain = paneeli.luo("7", "y");
  assert.equal(botti.tunnista(avain).id, "7");
  paneeli.poista("7");
  assert.equal(botti.tunnista(avain), null);
});

test("puuttuva tai rikkinäinen tiedosto → ei avaimia", () => {
  const t = tiedosto();
  const a = luoAvaimet(t);
  assert.equal(a.tunnista("savu_x"), null);
  fs.mkdirSync(path.dirname(t), { recursive: true });
  fs.writeFileSync(t, "{rikki");
  assert.equal(luoAvaimet(t).tunnista("savu_x"), null);
  assert.equal(a.tunnista(""), null);
  assert.equal(a.tunnista(null), null);
});
