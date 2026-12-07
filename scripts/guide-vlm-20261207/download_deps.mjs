import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 下载 onnxruntime 缺失的纯 Python 依赖
import fs from "node:fs";

const WHEELS = `${__ROOT}/.wheels`;
fs.mkdirSync(WHEELS, { recursive: true });

const PKGS = ["flatbuffers", "packaging", "numpy", "sympy", "coloredlogs", "humanfriendly", "pyreadline3", "protobuf", "mpmath", "onnxruntime"];

const task = await taskSpace("guide-vlm-deps");
const page = (await task.pages())[0];

for (const name of PKGS) {
  await page.goto("https://pypi.org/pypi/" + name + "/json", { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(1200);
  const info = await page.evaluate((pkg) => {
    try {
      const j = JSON.parse(document.body.innerText);
      const files = j.urls || [];
      const py312 = files.filter((f) => /cp312.*win_amd64\.whl$/.test(f.filename));
      const universal = files.filter((f) => /py3-none-any\.whl$/.test(f.filename));
      const pick = py312[0] || universal[0];
      return pick ? { file: pick.filename, url: pick.url } : null;
    } catch {
      return null;
    }
  }, name);
  if (!info) {
    console.log(name + " | no wheel");
    continue;
  }
  if (fs.existsSync(WHEELS + "/" + info.file)) {
    console.log(name + " | exists");
    continue;
  }
  const dl = page.waitForEvent("download", { timeout: 120000 });
  await page.goto(info.url, { waitUntil: "commit" }).catch(() => null);
  const got = await dl;
  await got.saveAs(WHEELS + "/" + info.file);
  console.log(name + " | " + info.file + " | " + fs.statSync(WHEELS + "/" + info.file).size);
}

await task.finish({ keep: [] });
