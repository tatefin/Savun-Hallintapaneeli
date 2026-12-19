// Mittaushistoria (ulkolämpö, kämpän lämpö, Savun CPU) päiväkohtaisiin CSV-tiedostoihin:
// <hakemisto>/<sarja>/<YYYY-MM-DD UTC>.csv, rivit "ts,arvo" (ts = UTC epoch-sekunnit).
const fs = require("fs");
const path = require("path");

function turvallinenNimi(sarja) {
  return String(sarja).toLowerCase().replace(/[^a-z0-9_åäö-]/g, "_").replace(/^[-_]+/, "") || "_";
}

const utcPaiva = (ts) => new Date(ts * 1000).toISOString().slice(0, 10);

const HELSINKI = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Europe/Helsinki", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23"
});
const helsinginAika = (ts) => HELSINKI.format(new Date(ts * 1000));

function luoHistoria(hakemisto) {
  const sarjanHakemisto = (sarja) => path.join(hakemisto, turvallinenNimi(sarja));

  function luePaiva(tiedosto) {
    let sisalto;
    try { sisalto = fs.readFileSync(tiedosto, "utf8"); } catch { return []; }
    const pisteet = [];
    for (const rivi of sisalto.split("\n")) {
      const [ts, arvo] = rivi.split(",");
      if (ts && arvo !== undefined && Number.isFinite(+ts) && Number.isFinite(+arvo)) pisteet.push({ ts: +ts, arvo: +arvo });
    }
    return pisteet;
  }

  function lisaa(sarja, ts, arvo) {
    ts = Math.round(ts);
    if (!Number.isFinite(ts) || !Number.isFinite(arvo)) return;
    const dir = sarjanHakemisto(sarja);
    fs.mkdirSync(dir, { recursive: true });
    const tiedosto = path.join(dir, `${utcPaiva(ts)}.csv`);
    if (luePaiva(tiedosto).some(p => p.ts === ts)) return;
    fs.appendFileSync(tiedosto, `${ts},${arvo}\n`);
  }

  function hae(sarja, alku, loppu) {
    const dir = sarjanHakemisto(sarja);
    let tiedostot;
    try { tiedostot = fs.readdirSync(dir); } catch { return []; }
    const alkuPv = utcPaiva(Math.max(0, alku)), loppuPv = utcPaiva(Math.min(loppu, 4102444800));
    return tiedostot
      .filter(f => /^\d{4}-\d{2}-\d{2}\.csv$/.test(f) && f.slice(0, 10) >= alkuPv && f.slice(0, 10) <= loppuPv)
      .flatMap(f => luePaiva(path.join(dir, f)))
      .filter(p => p.ts >= alku && p.ts <= loppu)
      .sort((a, b) => a.ts - b.ts);
  }

  // Sama kuin hae, mutta ei tuki botin tapahtumasilmukkaa pitkillä aikaväleillä.
  async function haeAsync(sarja, alku, loppu) {
    const dir = sarjanHakemisto(sarja);
    let tiedostot;
    try { tiedostot = await fs.promises.readdir(dir); } catch { return []; }
    const alkuPv = utcPaiva(Math.max(0, alku)), loppuPv = utcPaiva(Math.min(loppu, 4102444800));
    const valitut = tiedostot.filter(f => /^\d{4}-\d{2}-\d{2}\.csv$/.test(f) && f.slice(0, 10) >= alkuPv && f.slice(0, 10) <= loppuPv).sort();
    const pisteet = [];
    for (const f of valitut) {
      let sisalto;
      try { sisalto = await fs.promises.readFile(path.join(dir, f), "utf8"); } catch { continue; }
      for (const rivi of sisalto.split("\n")) {
        const [ts, arvo] = rivi.split(",");
        if (ts && arvo !== undefined && Number.isFinite(+ts) && Number.isFinite(+arvo) && +ts >= alku && +ts <= loppu) pisteet.push({ ts: +ts, arvo: +arvo });
      }
    }
    return pisteet.sort((a, b) => a.ts - b.ts);
  }

  // aika = Helsingin aika (Excel ymmärtää), utc = yksiselitteinen (lokakuun toistuva tunti).
  const utc = (ts) => new Date(ts * 1000).toISOString().replace(".000Z", "Z");
  const csvRivit = (pisteet) => "\uFEFFaika;arvo;utc\n" +
    pisteet.map(p => `${helsinginAika(p.ts)};${String(p.arvo).replace(".", ",")};${utc(p.ts)}\n`).join("");
  const csvAsync = async (sarja, alku, loppu) => csvRivit(await haeAsync(sarja, alku, loppu));

  const csv = (sarja, alku, loppu) => csvRivit(hae(sarja, alku, loppu));

  // Poistaa yli `paivia` vuorokautta vanhat päivätiedostot kaikista sarjoista; palauttaa poistettujen määrän.
  function siivoa(paivia, nyt = Date.now() / 1000) {
    const raja = utcPaiva(nyt - paivia * 86400);
    let poistettu = 0;
    for (const sarja of sarjat()) {
      const dir = path.join(hakemisto, sarja);
      for (const f of fs.readdirSync(dir)) {
        if (/^\d{4}-\d{2}-\d{2}\.csv$/.test(f) && f.slice(0, 10) < raja) {
          try { fs.unlinkSync(path.join(dir, f)); poistettu++; } catch { /* ohitetaan */ }
        }
      }
    }
    return poistettu;
  }

  function sarjat() {
    try {
      return fs.readdirSync(hakemisto, { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name);
    } catch { return []; }
  }

  return { hakemisto, lisaa, hae, haeAsync, csv, csvAsync, sarjat, siivoa };
}

module.exports = { luoHistoria, turvallinenNimi, helsinginAika };
