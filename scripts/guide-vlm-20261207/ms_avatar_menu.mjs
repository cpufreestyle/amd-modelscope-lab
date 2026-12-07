import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-avatar");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

const pos = await page.evaluate(() => {
  const imgs = [...document.querySelectorAll("img,div")].filter((e) => {
    const r = e.getBoundingClientRect();
    return e.getClientRects().length && r.y < 60 && r.x > 1250 && r.width < 60 && r.width > 20;
  });
  const el = imgs[0];
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
});
console.log("AVATAR=" + JSON.stringify(pos));
if (!pos) {
  await task.finish({ keep: [] });
  process.exit(0);
}
await page.mouse.click(pos.x, pos.y);
await page.waitForTimeout(2000);

const menu = await page.evaluate(() =>
  [...document.querySelectorAll("a,div,span")]
    .filter((e) => e.getClientRects().length && e.children.length === 0)
    .map((e) => ({ t: (e.textContent || "").trim(), href: e.closest("a")?.getAttribute("href") || "" }))
    .filter((x) => x.t && x.t.length < 18)
    .slice(0, 30),
);
console.log("MENU=" + JSON.stringify(menu, null, 1));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-avatar.png`,
});
await task.finish({ keep: [] });
