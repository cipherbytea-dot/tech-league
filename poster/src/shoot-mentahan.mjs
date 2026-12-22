// Tangkapan layar mentah (halaman penuh) aplikasi Telisik lewat Chrome CDP.
// Pemakaian: node poster/src/shoot-mentahan.mjs <token> <share-token>
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const BASE = "http://localhost:3000";
const PORT = 9335;
const PROJECT_ID = "a6076f10-2193-5f0a-85b0-8033cc5b24e8";
const SUBMITTED = "1f27a713-dbe2-5d94-bde9-14dcd5bedd1c";
const FIVE = "e5472466-6865-551c-9a2c-83a519ebe40c";
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT_DIR = resolve("poster/mentahan");
const PROFILE = join(tmpdir(), `telisik-mentahan-profile-${Date.now()}`);

const token = process.argv[2] ?? "";
const shareToken = process.argv[3] ?? "";
if (!token) {
  console.error("Token akses wajib diberikan sebagai argumen pertama.");
  process.exit(1);
}

mkdirSync(OUT_DIR, { recursive: true });
mkdirSync(PROFILE, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForJson(url, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return await res.json();
    } catch {
      // Chrome belum siap.
    }
    await sleep(200);
  }
  throw new Error(`Tidak bisa terhubung ke ${url}`);
}

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${PROFILE}`,
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-gpu",
    "--hide-scrollbars",
    "--window-size=1440,1000",
    "about:blank",
  ],
  { stdio: "ignore" },
);

let ws;
let nextId = 1;
const pending = new Map();
const listeners = new Set();

function send(method, params = {}) {
  const id = nextId++;
  return new Promise((resolvePromise, reject) => {
    pending.set(id, { resolvePromise, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}

function waitEvent(eventName, timeoutMs = 20000) {
  return new Promise((resolvePromise, reject) => {
    const timer = setTimeout(() => {
      listeners.delete(handler);
      reject(new Error(`Timeout menunggu ${eventName}`));
    }, timeoutMs);
    const handler = (msg) => {
      if (msg.method === eventName) {
        clearTimeout(timer);
        listeners.delete(handler);
        resolvePromise(msg.params);
      }
    };
    listeners.add(handler);
  });
}

async function main() {
  const targets = await waitForJson(`http://127.0.0.1:${PORT}/json/list`);
  const page = targets.find((t) => t.type === "page");
  if (!page) throw new Error("Target halaman tidak ditemukan.");
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.addEventListener("open", res);
    ws.addEventListener("error", rej);
  });
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolvePromise, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolvePromise(msg.result);
    } else if (msg.method) {
      for (const fn of [...listeners]) fn(msg);
    }
  });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");

  async function evaluate(expression) {
    const res = await send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    return res.result?.value;
  }

  async function goto(url, { width = 1440, height = 1000, dpr = 2, waitMs = 2500, waitForText = "" } = {}) {
    await send("Emulation.setDeviceMetricsOverride", {
      width,
      height,
      deviceScaleFactor: dpr,
      mobile: false,
    });
    await send("Page.navigate", { url });
    await sleep(600);
    const deadline = Date.now() + 45000;
    if (waitForText) {
      while (Date.now() < deadline) {
        const text = await evaluate("document.body ? document.body.innerText : ''");
        if (text && text.includes(waitForText)) break;
        await sleep(500);
      }
    }
    await sleep(waitMs);
    await evaluate(`document.cookie = "telisik.access_token=" + encodeURIComponent(${JSON.stringify(token)}) + "; Path=/; SameSite=Lax";`);
    await sleep(400);
  }

  async function shotFull(name) {
    const metrics = await send("Page.getLayoutMetrics");
    const size = metrics.cssContentSize;
    const result = await send("Page.captureScreenshot", {
      format: "png",
      fromSurface: true,
      captureBeyondViewport: true,
      clip: { x: 0, y: 0, width: size.width, height: size.height, scale: 1 },
    });
    const outPath = join(OUT_DIR, `${name}.png`);
    writeFileSync(outPath, Buffer.from(result.data, "base64"));
    console.log("tersimpan", name, `${Math.round(size.width)}x${Math.round(size.height)}`);
  }

  // Tanam sesi seperti setelah login.
  await send("Page.navigate", { url: `${BASE}/login` });
  await sleep(1500);
  const expiry = String(Date.now() + 3600 * 1000);
  await evaluate(`
    localStorage.setItem("telisik.access_token", ${JSON.stringify(token)});
    localStorage.setItem("telisik.token_expiry", ${JSON.stringify(expiry)});
    document.cookie = "telisik.access_token=" + encodeURIComponent(${JSON.stringify(token)}) + "; Path=/; SameSite=Lax";
    document.cookie = "telisik.token_expiry=" + ${JSON.stringify(expiry)} + "; Path=/; SameSite=Lax";
  `);

  await goto(`${BASE}/login`, { waitMs: 1200, waitForText: "Masuk" });
  await shotFull("01-masuk");

  await goto(`${BASE}/`, { waitForText: "Proposal Saya" });
  await shotFull("02-beranda");

  await goto(`${BASE}/projects/new`, { waitForText: "Proyek" });
  await shotFull("03-buat-proyek");

  await goto(`${BASE}/projects/${PROJECT_ID}/ruang-kerja`, { waitForText: "Temuan" });
  await shotFull("04-ruang-kerja");

  await goto(`${BASE}/projects/${PROJECT_ID}/persetujuan`, { waitForText: "Persetujuan" });
  await shotFull("05-persetujuan");

  await goto(`${BASE}/projects/${PROJECT_ID}/riwayat`, { waitForText: "Riwayat" });
  await shotFull("06-riwayat");

  // Halaman bandingkan butuh parameter revisi; ambil revisi terbaru proyek terkirim.
  const revisionsRes = await fetch(`http://localhost:8000/api/v1/projects/${SUBMITTED}/revisions`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const revisions = await revisionsRes.json();
  const revisionId = revisions.items?.[0]?.id ?? "";
  const compareUrl = `${BASE}/projects/${SUBMITTED}/riwayat/bandingkan${revisionId ? `?revision=${revisionId}` : ""}`;
  await goto(compareUrl, { waitForText: "Bandingkan" });
  await shotFull("07-bandingkan");

  await goto(`${BASE}/projects/${FIVE}/ruang-kerja`, { waitForText: "Temuan" });
  await shotFull("08-ruang-kerja-lima-temuan");

  await goto(`${BASE}/projects/${SUBMITTED}/riwayat`, { waitForText: "Riwayat" });
  await shotFull("09-riwayat-terkirim");

  await goto(`${BASE}/projects/${PROJECT_ID}/ruang-kerja`, { width: 390, height: 844, dpr: 2, waitForText: "Temuan" });
  await shotFull("10-ruang-kerja-seluler");

  if (shareToken) {
    await goto(`${BASE}/share/${shareToken}`, { waitForText: "Telisik" });
    await shotFull("11-pratinjau-publik");
  }

  console.log("selesai");
}

main()
  .catch((err) => {
    console.error(err);
    process.exitCode = 1;
  })
  .finally(async () => {
    try {
      ws?.close();
    } catch {
      // abaikan
    }
    chrome.kill();
    await sleep(500);
    try {
      rmSync(PROFILE, { recursive: true, force: true });
    } catch {
      // abaikan
    }
  });
