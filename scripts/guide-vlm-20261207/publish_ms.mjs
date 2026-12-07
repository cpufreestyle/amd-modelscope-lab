import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 在魔搭创建数据集仓库并上传全部文件
import fs from "node:fs";
import path from "node:path";

const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;
const REPO = "Michaelqiu/blind-guide-vlm-eval";

const task = await taskSpace("guide-vlm-publish");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3000);

// 先确认仓库是否已存在
const exists = await page.evaluate(async (repo) => {
  const r = await fetch("https://modelscope.cn/api/v1/datasets/" + repo, { credentials: "include" });
  return r.status;
}, REPO);
console.log("EXISTS_STATUS=" + exists);

if (exists !== 200) {
  const created = await page.evaluate(async (repo) => {
    const r = await fetch("https://modelscope.cn/api/v1/datasets", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        Name: repo.split("/")[1],
        Namespace: repo.split("/")[0],
        Visibility: 5,
        License: "cc-by-4.0",
        Description: "盲人导盲引导语生成的三轮对照实验（评估记录，非训练模型）",
      }),
    });
    return { status: r.status, body: (await r.text()).slice(0, 300) };
  }, REPO);
  console.log("CREATE=" + JSON.stringify(created));
}

const files = fs.readdirSync(SRC).filter((f) => !/token-new-dialog|\.png$/.test(f));
console.log("FILES=" + files.length);

for (const f of files) {
  const full = path.join(SRC, f);
  if (!fs.statSync(full).isFile()) continue;
  const b64 = fs.readFileSync(full).toString("base64");
  const r = await page.evaluate(
    async ({ repo, name, b64 }) => {
      const res = await fetch(
        "https://modelscope.cn/api/v1/datasets/" + repo + "/repo/commit",
        {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            Branch: "master",
            CommitMessage: "add " + name,
            Files: [{ Path: name, Name: name, Base64Content: b64 }],
          }),
        },
      );
      return { status: res.status, body: (await res.text()).slice(0, 160) };
    },
    { repo: REPO, name: f, b64 },
  );
  console.log(f + " | " + r.status + " | " + r.body.replace(/\s+/g, " "));
}

await task.finish({ keep: [] });
