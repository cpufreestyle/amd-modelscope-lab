const task = await taskSpace("guide-vlm-tokencheck");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

const info = await page.evaluate(() => {
  const txt = document.body.innerText || "";
  const masked = txt.match(/ms-[A-Za-z0-9*-]{10,}/g) || [];
  const rows = [...document.querySelectorAll("tr")].map((r) =>
    [...r.children].map((c) => (c.innerText || "").trim()).join(" | "),
  );
  const buttons = [...document.querySelectorAll("button")]
    .filter((b) => b.getClientRects().length)
    .map((b) => (b.textContent || "").trim())
    .filter(Boolean);
  return {
    masked: masked.slice(0, 5),
    rows: rows.filter((r) => r).slice(0, 10),
    buttons,
    hasExpired: /过期|expired/i.test(txt),
  };
});
console.log(JSON.stringify(info, null, 1));

await task.finish({ keep: [] });
