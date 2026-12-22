// Tangkapan layar aplikasi Telisik yang sedang berjalan lewat Chrome CDP.
// Pemakaian: node poster/src/shoot.mjs <token> <share-token>
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const BASE = "http://localhost:3000";
const PORT = 9333;
const PROJECT_ID = "a6076f10-2193-5f0a-85b0-8033cc5b24e8";
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT_DIR = resolve("poster/screenshots");
const PROFILE = join(tmpdir(), `telisik-poster-profile-${Date.now()}`);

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
    "--window-size=1440,1500",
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

  async function goto(url, { width = 1440, height = 1000, dpr = 2, waitMs = 3000, waitForText = "" } = {}) {
    await send("Emulation.setDeviceMetricsOverride", {
      width,
      height,
      deviceScaleFactor: dpr,
      mobile: false,
    });
    await send("Page.navigate", { url });
    await sleep(600);
    // Tunggu teks yang diharapkan muncul (kompilasi dev Next.js bisa lambat).
    const deadline = Date.now() + 45000;
    if (waitForText) {
      while (Date.now() < deadline) {
        const text = await evaluate("document.body ? document.body.innerText : ''");
        if (text && text.includes(waitForText)) break;
        await sleep(500);
      }
    }
    await sleep(waitMs);
    // Ganti token sesi bila perlu agar tidak kedaluwarsa di tengah tangkapan.
    await evaluate(`document.cookie = "telisik.access_token=" + encodeURIComponent(${JSON.stringify(token)}) + "; Path=/; SameSite=Lax";`);
    await sleep(400);
  }

  async function shot(name, { fullPage = false } = {}) {
    let params = { format: "png", fromSurface: true };
    if (fullPage) {
      const metrics = await send("Page.getLayoutMetrics");
      const size = metrics.cssContentSize;
      params = {
        ...params,
        captureBeyondViewport: true,
        clip: { x: 0, y: 0, width: size.width, height: size.height, scale: 1 },
      };
    }
    const result = await send("Page.captureScreenshot", params);
    writeFileSync(join(OUT_DIR, `${name}.png`), Buffer.from(result.data, "base64"));
    console.log("tersimpan", name);
  }

  // 1. Buka origin lalu tanam sesi (cookie + localStorage) seperti setelah login.
  await send("Page.navigate", { url: `${BASE}/login` });
  await sleep(1500);
  const expiry = String(Date.now() + 3600 * 1000);
  await evaluate(`
    localStorage.setItem("telisik.access_token", ${JSON.stringify(token)});
    localStorage.setItem("telisik.token_expiry", ${JSON.stringify(expiry)});
    document.cookie = "telisik.access_token=" + encodeURIComponent(${JSON.stringify(token)}) + "; Path=/; SameSite=Lax";
    document.cookie = "telisik.token_expiry=" + ${JSON.stringify(expiry)} + "; Path=/; SameSite=Lax";
  `);
  await goto(`${BASE}/login`, { height: 1000, waitMs: 1500, waitForText: "Masuk" });
  await shot("01-login");

  await goto(`${BASE}/`, { height: 1000, waitForText: "Proposal Saya" });
  await shot("02-beranda");

  await goto(`${BASE}/projects/${PROJECT_ID}/ruang-kerja`, { height: 1000, waitForText: "Temuan" });
  await shot("03-ruang-kerja");

  await goto(`${BASE}/projects/${PROJECT_ID}/persetujuan`, { height: 1000, waitForText: "Persetujuan" });
  await shot("04-persetujuan");

  await goto(`${BASE}/projects/${PROJECT_ID}/riwayat`, { height: 1000, waitForText: "Riwayat" });
  await shot("05-riwayat");

  await goto(`${BASE}/projects/new`, { height: 1100, waitForText: "Proyek" });
  await shot("06-buat-proyek");

  await goto(`${BASE}/projects/${PROJECT_ID}/ruang-kerja`, { width: 390, height: 844, dpr: 2, waitForText: "Temuan" });
  await shot("07-ruang-kerja-seluler");

  const SUBMITTED = "1f27a713-dbe2-5d94-bde9-14dcd5bedd1c";
  const FIVE = "e5472466-6865-551c-9a2c-83a519ebe40c";

  await goto(`${BASE}/projects/${SUBMITTED}/riwayat`, { height: 1000, waitForText: "Riwayat" });
  await shot("09-riwayat-terkirim");

  await goto(`${BASE}/projects/${SUBMITTED}/ruang-kerja`, { height: 1000, waitForText: "Temuan" });
  await shot("10-ruang-kerja-terkirim");

  await goto(`${BASE}/projects/${FIVE}/ruang-kerja`, { height: 1000, waitForText: "Temuan" });
  await shot("11-ruang-kerja-lima-temuan");

  await goto(`${BASE}/projects/${PROJECT_ID}/riwayat/bandingkan`, { height: 1000, waitForText: "Bandingkan" });
  await shot("12-bandingkan");

  if (shareToken) {
    await goto(`${BASE}/share/${shareToken}`, { height: 1100, waitForText: "Telisik" });
    console.log("share url sekarang:", await evaluate("location.href"));
    await shot("13-pratinjau-publik");
  }

  // Ganti nama berkas login agar konsisten dengan urutan layar.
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
