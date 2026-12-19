// Henkilökohtaiset Savu API -avaimet. Paneeli (Oma API-avain -sivu) ja botti (/avain, rajapinta)
// jakavat saman tiedoston. Tiedostoon tallennetaan vain avaimen SHA-256-tiiviste — avainta itseään
// ei voi palauttaa, vain luoda uuden. Avaimessa on 256 bittiä satunnaisuutta, joten hidas tiiviste on tarpeeton.
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const tiiviste = (avain) => crypto.createHash("sha256").update(String(avain)).digest("hex");

function luoAvaimet(tiedosto) {
  let valimuisti = {};
  let leima = null;

  // Kirjoitus tehdään tmp+rename, joten uusi inode kertoo muutoksesta luotettavasti myös toiselle prosessille.
  function lue() {
    let st;
    try { st = fs.statSync(tiedosto); } catch { valimuisti = {}; leima = null; return valimuisti; }
    const uusi = `${st.ino}:${st.mtimeMs}:${st.size}`;
    if (uusi !== leima) {
      try {
        const d = JSON.parse(fs.readFileSync(tiedosto, "utf8"));
        valimuisti = d && typeof d === "object" && !Array.isArray(d) ? d : {};
      } catch { valimuisti = {}; }
      leima = uusi;
    }
    return valimuisti;
  }

  function kirjoita(data) {
    fs.mkdirSync(path.dirname(tiedosto), { recursive: true });
    const tmp = `${tiedosto}.${process.pid}.${Date.now()}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), { mode: 0o600 });
    fs.renameSync(tmp, tiedosto);
    leima = null;
  }

  return {
    luo(id, nimi = "") {
      const avain = "savu_" + crypto.randomBytes(32).toString("base64url");
      const data = { ...lue() };
      data[String(id)] = { tiiviste: tiiviste(avain), luotu: new Date().toISOString(), nimi: String(nimi || "") };
      kirjoita(data);
      return avain;
    },
    poista(id) {
      const data = { ...lue() };
      if (!data[String(id)]) return false;
      delete data[String(id)];
      kirjoita(data);
      return true;
    },
    tila(id) {
      const m = lue()[String(id)];
      return m ? { luotu: m.luotu } : null;
    },
    tunnista(avain) {
      if (!avain || typeof avain !== "string" || !avain.startsWith("savu_")) return null;
      const t = Buffer.from(tiiviste(avain));
      for (const [id, m] of Object.entries(lue())) {
        if (typeof m?.tiiviste === "string" && m.tiiviste.length === t.length && crypto.timingSafeEqual(Buffer.from(m.tiiviste), t)) {
          return { id, nimi: m.nimi || "" };
        }
      }
      return null;
    }
  };
}

module.exports = { luoAvaimet, tiiviste };
