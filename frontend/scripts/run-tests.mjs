import { spawnSync } from "node:child_process";
import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const TEST_FILE_PATTERN = /\.test\.(ts|tsx)$/;
const SOURCE_DIR = "src";

function collectTestFiles(directory) {
  const entries = readdirSync(directory);
  const files = [];

  for (const entry of entries) {
    const fullPath = join(directory, entry);
    if (statSync(fullPath).isDirectory()) {
      files.push(...collectTestFiles(fullPath));
      continue;
    }
    if (TEST_FILE_PATTERN.test(fullPath)) {
      files.push(fullPath);
    }
  }

  return files;
}

const testFiles = collectTestFiles(SOURCE_DIR).sort();
if (testFiles.length === 0) {
  console.error("Tidak ada berkas uji di src/.");
  process.exit(1);
}

const result = spawnSync(
  process.execPath,
  ["--import", "tsx", "--test", ...testFiles],
  { stdio: "inherit" },
);

process.exit(result.status ?? 1);
