const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { luoApi } = require("../api.js");
const { luoHistoria } = require("../historia.js");

const AVAIN = "salainen";

async function kaynnista(opts) {
  const api = luoApi({ avain: AVAIN, funktiot: {}, historia: luoHistoria(fs.mkdtempSync(path.join(os.tmpdir(), "api-"))), ...opts });
  const palvelin = await api.kaynnista(0, "127.0.0.1");
  const url = `http://127.0.0.1:${palvelin.address().port}`;
  const hae = (polku, avain = AVAIN) => fetch(url + polku, { headers: avain ? { Authorization: `Bearer ${avain}` } : {} });
  return { api, palvelin, url, hae, sulje: () => new Promise(r => palvelin.close(r)) };
}

const testiReitit = {
  "GET /api/v1/ok": async () => ({ hetki: new Date(1700000000000), luku: 1 }),
  "GET /api/v1/heittaa": async () => { throw new Error("rikki"); },
  "GET /api/v1/null": async () => null,
  "GET /api/v1/jumi": () => new Promise(() => {})
};

test("ilman avainta ja väärällä avaimella 401", async () => {
  const s = await kaynnista({ reitit: testiReitit });
  try {
    for (const avain of [null, "vaara"]) {
      const r = await s.hae("/api/v1/ok", avain);
      assert.equal(r.status, 401);
      assert.deepEqual(await r.json(), { ok: false, virhe: "API-avain puuttuu tai on väärä" });
    }
  } finally { await s.sulje(); }
});

test("tuntematon reitti 404", async () => {
  const s = await kaynnista({ reitit: testiReitit });
  try { assert.equal((await s.hae("/api/v1/eiole")).status, 404); } finally { await s.sulje(); }
});

test("funktio heittää → 502, palvelin vastaa seuraavaan pyyntöön", async () => {
  const s = await kaynnista({ reitit: testiReitit });
  try {
    const r = await s.hae("/api/v1/heittaa");
    assert.equal(r.status, 502);
    assert.equal((await r.json()).ok, false);
    assert.equal((await s.hae("/api/v1/null")).status, 502);
    assert.equal((await s.hae("/api/v1/ok")).status, 200);
  } finally { await s.sulje(); }
});

test("funktio ei vastaa → 504 aikakatkaisun jälkeen", async () => {
  const s = await kaynnista({ reitit: testiReitit, aikakatkaisuMs: 50 });
  try { assert.equal((await s.hae("/api/v1/jumi")).status, 504); } finally { await s.sulje(); }
});

test("Date sarjallistuu epoch-sekunneiksi", async () => {
  const s = await kaynnista({ reitit: testiReitit });
  try {
    const j = await (await s.hae("/api/v1/ok")).json();
    assert.equal(j.ok, true);
    assert.deepEqual(j.data, { hetki: 1700000000, luku: 1 });
    assert.equal(typeof j.haettu, "number");
  } finally { await s.sulje(); }
});

test("rajan ylittävä pyyntö samasta IP:stä → 429", async () => {
  const s = await kaynnista({ reitit: testiReitit, rajaMinuutissa: 3 });
  try {
    for (let i = 0; i < 3; i++) assert.equal((await s.hae("/api/v1/ok")).status, 200);
    assert.equal((await s.hae("/api/v1/ok")).status, 429);
  } finally { await s.sulje(); }
});

test("tyhjä avain → kaynnista ei kuuntele", async () => {
  const api = luoApi({ avain: "", funktiot: {}, historia: null, reitit: testiReitit });
  assert.equal(await api.kaynnista(0), null);
});

test("raja koskee myös pyyntöjä ilman avainta", async () => {
  const s = await kaynnista({ reitit: testiReitit, rajaMinuutissa: 2 });
  try {
    assert.equal((await s.hae("/api/v1/ok", "vaara")).status, 401);
    assert.equal((await s.hae("/api/v1/ok", "vaara")).status, 401);
    assert.equal((await s.hae("/api/v1/ok", "vaara")).status, 429);
  } finally { await s.sulje(); }
});

test("roolit: env-avain omistaja, henkilökohtainen kayttaja, omistajalistan ID omistaja", async () => {
  const henk = { "savu_a": { id: "11", nimi: "alice" }, "savu_t": { id: "99", nimi: "tate" } };
  const s = await kaynnista({
    tunnista: (a) => henk[a] || null,
    omistajat: () => ["99"],
    reitit: { "GET /api/v1/kuka": async (p, { kayttaja }) => kayttaja }
  });
  try {
    assert.deepEqual((await (await s.hae("/api/v1/kuka")).json()).data, { rooli: "omistaja", id: null, nimi: "" });
    assert.deepEqual((await (await s.hae("/api/v1/kuka", "savu_a")).json()).data, { rooli: "kayttaja", id: "11", nimi: "alice" });
    assert.deepEqual((await (await s.hae("/api/v1/kuka", "savu_t")).json()).data, { rooli: "omistaja", id: "99", nimi: "tate" });
    assert.equal((await s.hae("/api/v1/kuka", "savu_x")).status, 401);
  } finally { await s.sulje(); }
});

test("nopeusraja koskee myös avainta, ei vain IP:tä", async () => {
  const s = await kaynnista({ reitit: testiReitit, rajaMinuutissa: 2, tunnista: (a) => a === "savu_a" ? { id: "1", nimi: "" } : null });
  try {
    // eri IP:t (x-real-ip) mutta sama avain
    const hae = (ip) => fetch(s.url + "/api/v1/ok", { headers: { Authorization: "Bearer savu_a", "X-Real-IP": ip } });
    assert.equal((await hae("1.1.1.1")).status, 200);
    assert.equal((await hae("2.2.2.2")).status, 200);
    assert.equal((await hae("3.3.3.3")).status, 429);
  } finally { await s.sulje(); }
});
