import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile } from "node:fs/promises";
import { createServer } from "node:net";
import test, { after, before } from "node:test";
import { fileURLToPath } from "node:url";

const projectRoot = fileURLToPath(new URL("..", import.meta.url));
let application;
let applicationUrl;
let serverOutput = "";

async function findAvailablePort() {
  const server = createServer();
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const address = server.address();
  const port = typeof address === "object" && address ? address.port : 3001;
  server.close();
  await once(server, "close");
  return port;
}

async function waitUntilReady(url) {
  for (let attempt = 0; attempt < 80; attempt += 1) {
    try {
      const response = await fetch(url);
      if (response.ok) return;
    } catch {
      // The server may still be starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`Next.js did not start in time.\n${serverOutput}`);
}

before(async () => {
  const port = await findAvailablePort();
  applicationUrl = `http://127.0.0.1:${port}`;
  application = spawn(process.execPath, [".next/standalone/server.js"], {
    cwd: projectRoot,
    env: {
      ...process.env,
      HOSTNAME: "127.0.0.1",
      PORT: String(port),
    },
    stdio: ["ignore", "pipe", "pipe"],
  });
  application.stdout.on("data", (chunk) => {
    serverOutput += chunk.toString();
  });
  application.stderr.on("data", (chunk) => {
    serverOutput += chunk.toString();
  });
  await waitUntilReady(applicationUrl);
});

after(() => {
  application?.kill();
});

test("server-renders the Pulse product shell and metadata", async () => {
  const response = await fetch(applicationUrl);
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<html[^>]*lang="pt-BR"/i);
  assert.match(html, /<title>Pulse \| Avaliação de Liderança<\/title>/i);
  assert.match(html, /Transforme feedback em crescimento\./);
  assert.match(
    html,
    /Avaliações semanais simples, seguras e orientadas ao crescimento\./,
  );
  assert.match(html, /http:\/\/localhost:3000\/og\.svg/);
});

test("keeps the identity switch local and authorization in the API", async () => {
  const [client, api] = await Promise.all([
    readFile(new URL("../app/EvaluationApp.tsx", import.meta.url), "utf8"),
    readFile(new URL("../backend/app/service.py", import.meta.url), "utf8"),
  ]);

  assert.match(client, /localStorage\.setItem\("pulse\.leaderId"/);
  assert.match(client, /\/leaders\/\$\{leaderId\}\/team/);
  assert.match(api, /def is_descendant/);
  assert.match(api, /BEGIN IMMEDIATE/);
  assert.match(api, /Esta liderança já enviou a avaliação/);
});

test("shows the latest evaluation independently from the selected cycle", async () => {
  const [list, history, types] = await Promise.all([
    readFile(
      new URL("../app/components/EvaluationList.tsx", import.meta.url),
      "utf8",
    ),
    readFile(
      new URL("../app/components/EvaluationHistory.tsx", import.meta.url),
      "utf8",
    ),
    readFile(new URL("../app/lib/evaluations.ts", import.meta.url), "utf8"),
  ]);

  assert.match(types, /latest_evaluation_id: number \| null/);
  assert.match(types, /latest_cycle: string \| null/);
  assert.match(list, /Última avaliação · Nota/);
  assert.match(list, /person\.latest_evaluation_id/);
  assert.match(history, /Última avaliação:/);
  assert.match(history, /person\.latest_weighted_score/);
});
