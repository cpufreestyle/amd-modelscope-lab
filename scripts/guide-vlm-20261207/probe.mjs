// 探针：确认魔搭令牌可用、列出可用的视觉模型。绝不打印令牌本身。
const task = await taskSpace("guide-vlm-probe");
const page = (await task.pages())[0];

await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
console.log("URL=" + (await page.url()));

const token = await page.evaluate(() => {
  const cands = [...document.querySelectorAll("input,textarea")].filter((el) => {
    const v = el.value || "";
    return v.startsWith("ms-") && v.length > 20;
  });
  if (cands.length) return cands[0].value;
  const text = document.body.innerText || "";
  const m = text.match(/ms-[A-Za-z0-9-]{20,}/);
  return m ? m[0] : "";
});

if (!token) {
  console.log("TOKEN_NOT_FOUND_IN_PAGE");
  const labels = await page.evaluate(() =>
    [...document.querySelectorAll("button,a,span")]
      .map((e) => (e.textContent || "").trim())
      .filter((t) => t && t.length < 12)
      .slice(0, 40),
  );
  console.log("LABELS=" + JSON.stringify(labels));
} else {
  const crypto = await import("node:crypto");
  const fp = crypto.createHash("sha256").update(token).digest("hex").slice(0, 12);
  console.log("TOKEN_OK len=" + token.length + " sha256:" + fp);

  const res = await fetch("https://api-inference.modelscope.cn/v1/models", {
    headers: { Authorization: "Bearer " + token },
  });
  console.log("MODELS_STATUS=" + res.status);
  const body = await res.text();
  try {
    const json = JSON.parse(body);
    const ids = (json.data || []).map((m) => m.id);
    console.log("MODEL_COUNT=" + ids.length);
    console.log("ALL_MODELS=" + JSON.stringify(ids));
  } catch {
    console.log("MODELS_BODY=" + body.slice(0, 300));
  }
}

await task.finish({ keep: [] });
