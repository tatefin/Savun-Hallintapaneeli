// Savun hallintapaneelin JSON-rajapinta. Botti antaa hakufunktionsa `funktiot`-taulussa;
// tämä moduuli ei require:aa bottia. Kuuntelee vain 127.0.0.1:ssä, nginx välittää /savu-api/.
const http = require("http");
const crypto = require("crypto");

class ParametriVirhe extends Error {}
class EiDataa extends Error {}
class EiOikeuksia extends Error { constructor() { super("Ei oikeuksia"); } }

const RAAKA = Symbol("raaka");
const raaka = (sisalto, tyyppi, tiedostonimi) => ({ [RAAKA]: true, sisalto, tyyppi, tiedostonimi });

// Date → epoch-sekunnit koko rakenteesta.
function sarjallista(arvo) {
  if (arvo instanceof Date) return Math.floor(arvo.getTime() / 1000);
  if (Array.isArray(arvo)) return arvo.map(sarjallista);
  if (arvo && typeof arvo === "object") {
    const ulos = {};
    for (const [k, v] of Object.entries(arvo)) if (v !== undefined && typeof v !== "function") ulos[k] = sarjallista(v);
    return ulos;
  }
  return arvo;
}

function aikakatkaise(lupaus, ms) {
  let ajastin;
  return Promise.race([
    Promise.resolve(lupaus).finally(() => clearTimeout(ajastin)),
    new Promise((_, hylkaa) => { ajastin = setTimeout(() => hylkaa(Object.assign(new Error("Aikakatkaisu"), { aikakatkaisu: true })), ms); })
  ]);
}

const vakioAikaVertailu = (a, b) => {
  const A = Buffer.from(String(a)), B = Buffer.from(String(b));
  return A.length === B.length && crypto.timingSafeEqual(A, B);
};

// tunnista(avain) → { id, nimi } | null (henkilökohtaiset avaimet, api-avaimet.js);
// omistajat() → Discord-ID:t, joiden henkilökohtainen avain saa omistajan oikeudet.
function luoApi({ avain, tunnista = () => null, omistajat = () => [], funktiot = {}, historia = null, aikakatkaisuMs = 20000, rajaMinuutissa = 120, reitit } = {}) {
  const taulu = reitit || require("./api-reitit").rakennaReitit();
  const pyynnot = new Map(); // ip → [aikaleimat ms]

  function ylittaaRajan(tunniste) {
    const nyt = Date.now();
    const lista = (pyynnot.get(tunniste) || []).filter(t => nyt - t < 60000);
    lista.push(nyt);
    pyynnot.set(tunniste, lista);
    if (pyynnot.size > 1000) for (const [k, v] of pyynnot) if (!v.some(t => nyt - t < 60000)) pyynnot.delete(k);
    return lista.length > rajaMinuutissa;
  }

  function tunnistaKayttaja(annettu) {
    if (!annettu) return null;
    if (avain && vakioAikaVertailu(annettu, avain)) return { rooli: "omistaja", id: null, nimi: "" };
    let k = null;
    try { k = tunnista(annettu); } catch (err) { console.error("[savu-api] avaimen tunnistus:", err.message); }
    if (!k) return null;
    let omat = [];
    try { omat = omistajat() || []; } catch { omat = []; }
    return { rooli: omat.includes(k.id) ? "omistaja" : "kayttaja", id: k.id, nimi: k.nimi || "" };
  }

  function laheta(res, status, runko) {
    const json = JSON.stringify(runko);
    res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" });
    res.end(json);
  }

  async function kasittele(req, res) {
    try {
      const url = new URL(req.url, "http://savu");
      const ip = req.headers["x-real-ip"] || req.socket.remoteAddress || "?";
      const otsake = req.headers.authorization || "";
      const annettu = otsake.startsWith("Bearer ") ? otsake.slice(7) : "";
      if (ylittaaRajan(ip)) return laheta(res, 429, { ok: false, virhe: "Liikaa pyyntöjä, odota hetki" });
      const kayttaja = tunnistaKayttaja(annettu);
      if (!kayttaja) return laheta(res, 401, { ok: false, virhe: "API-avain puuttuu tai on väärä" });
      if (ylittaaRajan(`avain:${kayttaja.id ?? "env"}`)) return laheta(res, 429, { ok: false, virhe: "Liikaa pyyntöjä, odota hetki" });
      const kasittelija = taulu[`${req.method} ${url.pathname.replace(/\/+$/, "")}`];
      if (!kasittelija) return laheta(res, 404, { ok: false, virhe: "Tuntematon reitti" });
      const params = Object.fromEntries(url.searchParams);
      let data;
      try {
        data = await aikakatkaise(kasittelija(params, { funktiot, historia, aikakatkaisuMs, kayttaja }), aikakatkaisuMs);
      } catch (err) {
        if (err instanceof ParametriVirhe) return laheta(res, 400, { ok: false, virhe: err.message });
        if (err instanceof EiOikeuksia) return laheta(res, 403, { ok: false, virhe: err.message });
        if (err.aikakatkaisu) return laheta(res, 504, { ok: false, virhe: "Tiedon haku kesti liian kauan" });
        console.error("[savu-api]", url.pathname, err.message);
        return laheta(res, 502, { ok: false, virhe: err instanceof EiDataa ? err.message : "Tiedon haku epäonnistui" });
      }
      if (data && data[RAAKA]) {
        res.writeHead(200, {
          "Content-Type": data.tyyppi,
          "Cache-Control": "no-store",
          ...(data.tiedostonimi ? { "Content-Disposition": `attachment; filename="${data.tiedostonimi}"` } : {})
        });
        return res.end(data.sisalto);
      }
      if (data === null || data === undefined) return laheta(res, 502, { ok: false, virhe: "Tietoa ei saatu" });
      laheta(res, 200, { ok: true, data: sarjallista(data), haettu: Math.floor(Date.now() / 1000) });
    } catch (err) {
      console.error("[savu-api] odottamaton virhe:", err);
      if (!res.headersSent) laheta(res, 500, { ok: false, virhe: "Sisäinen virhe" });
    }
  }

  function kaynnista(portti = 3310, host = "127.0.0.1") {
    if (!avain) {
      console.warn("[savu-api] SAVU_API_KEY puuttuu — rajapinta ei käynnisty");
      return Promise.resolve(null);
    }
    return new Promise((ok, hylkaa) => {
      const palvelin = http.createServer((req, res) => { kasittele(req, res); });
      palvelin.on("error", (err) => { console.error("[savu-api] palvelinvirhe:", err.message); hylkaa(err); });
      palvelin.listen(portti, host, () => ok(palvelin));
    });
  }

  return { kasittele, kaynnista };
}

module.exports = { luoApi, sarjallista, raaka, ParametriVirhe, EiDataa, EiOikeuksia, aikakatkaise };
