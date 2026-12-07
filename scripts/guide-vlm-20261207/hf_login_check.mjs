const task = await taskSpace("guide-vlm-hflogin");
const page = (await task.pages())[0];
await page.goto("https://huggingface.co/settings/tokens", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
console.log("URL=" + (await page.url()));
const info = await page.evaluate(() => ({
  loggedIn: !document.body.innerText.includes("Sign up") || document.body.innerText.includes("Log out"),
  hasLoginForm: !!document.querySelector('input[name="username"]'),
  head: document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 12),
}));
console.log(JSON.stringify(info, null, 1));
await task.finish({ keep: [] });
