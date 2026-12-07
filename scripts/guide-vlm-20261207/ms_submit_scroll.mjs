import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-upfinal");
const page = (await task.pages())[0];

const info = await page.evaluate(() => {
  const btns = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return {
        t: (e.textContent || "").replace(/\s/g, ""),
        x: Math.round(r.x + r.width / 2),
        y: Math.round(r.y + r.height / 2),
        disabled: e.disabled,
      };
    });
  const dlg = [...document.querySelectorAll("[role=dialog],.antd5-modal,.ant-modal")].find((e) => e.getClientRects().length);
  const dlgRect = dlg ? dlg.getBoundingClientRect() : null;
  return {
    btns,
    dlg: dlgRect ? { top: Math.round(dlgRect.top), h: Math.round(dlgRect.height) } : null,
    viewport: { w: innerWidth, h: innerHeight },
  };
});
console.log(JSON.stringify(info, null, 1));

// 把弹窗滚到底
await page.evaluate(() => {
  const dlg = [...document.querySelectorAll("[role=dialog],.antd5-modal,.ant-modal")].find((e) => e.getClientRects().length);
  const scroller = dlg?.querySelector(".antd5-modal-body, .ant-modal-body") || dlg;
  if (scroller) scroller.scrollTop = scroller.scrollHeight;
  window.scrollTo(0, document.body.scrollHeight);
});
await page.waitForTimeout(1200);

const after = await page.evaluate(() => {
  const btns = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .filter((b) => b.t === "上传文件");
  return btns;
});
console.log("AFTER_SCROLL=" + JSON.stringify(after));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-scrolled.png` });

const target = after.sort((a, b) => b.y - a.y)[0];
if (target && target.y < info.viewport.h) {
  await page.mouse.click(target.x, target.y);
  await page.waitForTimeout(20000);
  console.log("CLICKED_AFTER=" + (await page.url()));
}

const names = await page.evaluate(() =>
  [...document.querySelectorAll("td")].map((e) => (e.textContent || "").trim()).filter((t) => /\.(jpg|md|json)$/.test(t)),
);
console.log("ON_PAGE=" + JSON.stringify(names));
await task.finish({ keep: [] });
