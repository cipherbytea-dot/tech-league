import assert from "node:assert/strict";
import test from "node:test";

import { ApiError } from "@/lib/api/client";
import type { AuthUser } from "@/lib/api/types";

import {
  removeLoginAccount,
  type RemoveAccountDependencies,
} from "./removeAccount";

function user(email: string): AuthUser {
  return {
    email,
    full_name: "Peneliti Contoh",
    id: "user-1",
    institution: "Universitas Contoh",
    role: "peneliti",
  };
}

function dependencies(
  overrides: Partial<RemoveAccountDependencies> = {},
): RemoveAccountDependencies & {
  calls: string[];
  removed: string[];
} {
  const calls: string[] = [];
  const removed: string[] = [];
  return {
    calls,
    removed,
    clearAccessToken: () => {
      calls.push("clearToken");
    },
    deleteCurrentUser: async () => {
      calls.push("deleteRemote");
    },
    getCurrentUser: async () => {
      calls.push("getCurrentUser");
      return user("rina@kampus.ac.id");
    },
    hasActiveSession: () => true,
    removeRegisteredAccount: (email) => {
      calls.push("removeLocal");
      removed.push(email);
    },
    ...overrides,
  };
}

test("removeLoginAccount_menghapus_server_dulu_lalu_sesi_dan_entri_lokal", async () => {
  const deps = dependencies();

  const result = await removeLoginAccount("Rina@Kampus.ac.id", deps);

  assert.equal(result.status, "removed");
  assert.equal(result.remoteDeleted, true);
  assert.deepEqual(deps.calls, [
    "getCurrentUser",
    "deleteRemote",
    "clearToken",
    "removeLocal",
  ]);
  assert.deepEqual(deps.removed, ["rina@kampus.ac.id"]);
});

test("removeLoginAccount_mempertahankan_sesi_dan_entri_lokal_saat_delete_gagal", async () => {
  const deps = dependencies({
    deleteCurrentUser: async () => {
      deps.calls.push("deleteRemote");
      throw new ApiError(500, "INTERNAL", "Server sedang gangguan.");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "failed");
  assert.match(result.message, /Server gagal menghapus akun/);
  assert.match(result.message, /dipertahankan/);
  assert.deepEqual(deps.calls, ["getCurrentUser", "deleteRemote"]);
  assert.deepEqual(deps.removed, []);
});

test("removeLoginAccount_mempertahankan_sesi_dan_entri_lokal_saat_delete_gagal_jaringan", async () => {
  const deps = dependencies({
    deleteCurrentUser: async () => {
      throw new TypeError("fetch gagal");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "failed");
  assert.match(result.message, /Tidak dapat menghubungi server/);
  assert.deepEqual(deps.calls, ["getCurrentUser"]);
  assert.deepEqual(deps.removed, []);
});

test("removeLoginAccount_mempertahankan_entri_lokal_saat_sesi_berakhir_di_server", async () => {
  const deps = dependencies({
    deleteCurrentUser: async () => {
      deps.calls.push("deleteRemote");
      throw new ApiError(401, "UNAUTHENTICATED", "Sesi berakhir.");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "failed");
  assert.match(result.message, /Sesi sudah berakhir/);
  assert.match(result.message, /Masuk kembali/);
  assert.deepEqual(deps.calls, ["getCurrentUser", "deleteRemote"]);
  assert.deepEqual(deps.removed, []);
});

test("removeLoginAccount_mempertahankan_sesi_saat_delete_gagal_tanpa_pesan_server", async () => {
  const deps = dependencies({
    deleteCurrentUser: async () => {
      deps.calls.push("deleteRemote");
      throw new Error("gangguan tak terduga");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "failed");
  assert.match(result.message, /Akun gagal dihapus/);
  assert.match(result.message, /dipertahankan/);
  assert.deepEqual(deps.calls, ["getCurrentUser", "deleteRemote"]);
  assert.deepEqual(deps.removed, []);
});

test("removeLoginAccount_menghapus_lokal_saja_untuk_akun_bukan_sesi_aktif", async () => {
  const deps = dependencies({
    getCurrentUser: async () => {
      deps.calls.push("getCurrentUser");
      return user("lain@kampus.ac.id");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "removed");
  assert.equal(result.remoteDeleted, false);
  assert.deepEqual(deps.calls, ["getCurrentUser", "removeLocal"]);
  assert.deepEqual(deps.removed, ["rina@kampus.ac.id"]);
});

test("removeLoginAccount_menghapus_lokal_tanpa_memeriksa_server_tanpa_sesi", async () => {
  const deps = dependencies({ hasActiveSession: () => false });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "removed");
  assert.equal(result.remoteDeleted, false);
  assert.deepEqual(deps.calls, ["removeLocal"]);
});

test("removeLoginAccount_menghentikan_penghapusan_saat_sesi_gagal_diverifikasi", async () => {
  const deps = dependencies({
    getCurrentUser: async () => {
      throw new TypeError("fetch gagal");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "failed");
  assert.deepEqual(deps.calls, []);
  assert.deepEqual(deps.removed, []);
});

test("removeLoginAccount_menghapus_lokal_saat_sesi_server_sudah_berakhir", async () => {
  const deps = dependencies({
    getCurrentUser: async () => {
      throw new ApiError(401, "UNAUTHENTICATED", "Sesi berakhir.");
    },
  });

  const result = await removeLoginAccount("rina@kampus.ac.id", deps);

  assert.equal(result.status, "removed");
  assert.equal(result.remoteDeleted, false);
  assert.deepEqual(deps.calls, ["removeLocal"]);
});
