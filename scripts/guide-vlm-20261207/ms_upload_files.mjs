import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
import fs from "node:fs";
import path from "node:path";

const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;
const REPO = "Michaelqiu/blind-guide-vlm-eval";

const task = await taskSpace("guide-vlm-upload");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/" + REPO + "/files", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
console.log("URL=" + (await page.url()));

const files = fs
  .readdirSync(SRC)
  .filter((f) => !/\.png$/.test(f) && fs.statSync(path.join(SRC, f)).isFile());
console.log("FILES=" + files.length);

// 找上传入口
const entry = await page.evaluate(() => {
  const el = [...document.querySelectorAll("*")].find(
    (e) => e.getClientRects().length && (e.textContent || "").trim() === "添加文件",
  );
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
console.log("ADD=" + JSON.stringify(entry));
if (!entry) {
  const txt = await page.evaluate(() => document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 25));
  console.log("PAGE=" + JSON.stringify(txt));
  await task.finish({ keep: [] });
  process.exit(0);
}

await page.mouse.click(entry.x, entry.y);
await page.waitForTimeout(1000);
const up = await page.evaluate(() => {
  const el = [...document.querySelectorAll("*")].find(
    (e) => e.getClientRects().length && (e.textContent || "").trim() === "上传文件" && e.children.length === 0,
  );
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
console.log("UPLOAD_ITEM=" + JSON.stringify(up));
if (!up) {
  await task.finish({ keep: [] });
  process.exit(0);
}
await page.mouse.click(up.x, up.y);
await page.waitForTimeout(2000);

const inputs = await page.evaluate(() =>
  [...document.querySelectorAll("input[type=file]")].map((e, i) => {
    e.setAttribute("data-up", String(i));
    return { i, multiple: e.multiple };
  }),
);
console.log("INPUTS=" + JSON.stringify(inputs));
const idx = inputs.find((x) => x.multiple)?.i ?? 0;
await page.setInputFiles(`input[data-up="${idx}"]`, files.map((f) => path.join(SRC, f)));
console.log("SET_OK");
await page.waitForTimeout(4000);

await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-upload-dialog2.png` });

const msg = await page.evaluate(() => {
  const ta = document.querySelector("textarea");
  if (!ta) return null;
  const r = ta.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
if (msg) {
  await page.mouse.click(msg.x, msg.y);
  await page.keyboard.press("Control+A");
  await page.keyboard.type("add eval results", { delay: 3 });
}

const submit = await page.evaluate(() => {
  const btns = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    });
  return btns.filter((b) => /上传文件|提交|确定/.test(b.t));
});
console.log("SUBMIT_BTNS=" + JSON.stringify(submit));

await task.finish({ keep: [] });
