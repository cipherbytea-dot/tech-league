// Render poster HTML di poster/src menjadi PNG 1080x1350 dan 2160x2700.
// Pemakaian: node poster/src/render.mjs [nama-poster ...]
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";

const REPO = resolve(".");
const ROOT = resolve("poster");
const OUT = join(ROOT, "contoh");
const PORT_HTTP = 8899;
const PORT_CDP = 9334;
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PROFILE = join(tmpdir(), `telisik-poster-render-${Date.now()}`);

const POSTERS = [
  { html: "poster-a.html", slug: "A-lembar-preflight" },
  { html: "poster-b.html", slug: "B-rantai-bukti" },
  { html: "poster-c.html", slug: "C-dari-3-ke-0" },
  { html: "poster-d.html", slug: "D-hibrida-3-ke-0" },
  { html: "poster-e.html", slug: "E-ilustrasi-rantai-bukti" },
  { html: "poster-f.html", slug: "F-ilustrasi-ceria" },
  { html: "poster-g.html", slug: "G-ilustrasi-anime2d" },
  { html: "poster-h.html", slug: "H-tiga-langkah-anime" },
];
const requested = process.argv.slice(2);
const selected = requested.length
  ? POSTERS.filter((p) => requested.includes(p.slug) || requested.includes(p.html))
  : POSTERS;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ttf": "font/ttf",
  ".txt": "text/plain; charset=utf-8",
};

mkdirSync(OUT, { recursive: true });
mkdirSync(PROFILE, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Server statis kecil agar font dan gambar dimuat tanpa batasan file://.
const server = createServer((req, res) => {
  try {
    const urlPath = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
    const filePath = resolve(join(REPO, urlPath));
    if (!filePath.startsWith(REPO)) {
      res.writeHead(403);
      res.end("forbidden");
      return;
    }
    const data = readFileSync(filePath);
    res.writeHead(200, { "Content-Type": MIME[extname(filePath)] ?? "application/octet-stream" });
    res.end(data);
  } catch {
    res.writeHead(404);
    res.end("not found");
  }
});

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

let chrome;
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

function waitEvent(eventName, timeoutMs = 30000) {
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
  await new Promise((res) => server.listen(PORT_HTTP, "127.0.0.1", res));

  chrome = spawn(
    CHROME,
    [
      "--headless=new",
      `--remote-debugging-port=${PORT_CDP}`,
      `--user-data-dir=${PROFILE}`,
      "--no-first-run",
      "--no-default-browser-check",
      "--disable-gpu",
      "--hide-scrollbars",
      "--window-size=1080,1350",
      "about:blank",
    ],
    { stdio: "ignore" },
  );

  const targets = await waitForJson(`http://127.0.0.1:${PORT_CDP}/json/list`);
  const page = targets.find((t) => t.type === "page");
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

  async function evaluate(expression) {
    const res = await send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    return res.result?.value;
  }

  for (const { html, slug } of selected) {
    for (const dpr of [2, 1]) {
      await send("Emulation.setDeviceMetricsOverride", {
        width: 1080,
        height: 1350,
        deviceScaleFactor: dpr,
        mobile: false,
      });
      const loaded = waitEvent("Page.loadEventFired");
      await send("Page.navigate", { url: `http://127.0.0.1:${PORT_HTTP}/poster/src/${html}` });
      await loaded;
      await evaluate(`(async () => {
        await document.fonts.ready;
        await Promise.all(Array.from(document.images).map((img) => img.decode().catch(() => {})));
        return true;
      })()`);
      await sleep(500);

      const overflow = await evaluate(`(() => {
        const el = document.querySelector(".poster");
        const issues = [];
        for (const node of el.querySelectorAll("*")) {
          const r = node.getBoundingClientRect();
          if (r.width === 0 && r.height === 0) continue;
          if (r.right > 1080.5 || r.bottom > 1350.5 || r.left < -0.5 || r.top < -0.5) {
            issues.push((node.className || node.tagName) + " " + Math.round(r.left) + "," + Math.round(r.top) + " " + Math.round(r.width) + "x" + Math.round(r.height));
          }
        }
        return issues.slice(0, 5);
      })()`);
      if (overflow.length) console.log("  peringatan overflow", slug, overflow);

      const shot = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
      const suffix = dpr === 2 ? "2160x2700" : "1080x1350";
      const outPath = join(OUT, `${slug}-${suffix}.png`);
      writeFileSync(outPath, Buffer.from(shot.data, "base64"));
      console.log("tersimpan", outPath);
    }
  }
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
    chrome?.kill();
    server.close();
    await sleep(400);
    try {
      rmSync(PROFILE, { recursive: true, force: true });
    } catch {
      // abaikan
    }
  });
