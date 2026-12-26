import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { mkdir } from "node:fs/promises";
import { createServer } from "node:net";
import { createRequire } from "node:module";
import path from "node:path";

const require = createRequire(path.resolve("../frontend/package.json"));
const { chromium } = require("playwright");
const password = "Preview-" + randomBytes(24).toString("base64url");
const reader = createServer();
await new Promise((resolve) => reader.listen(0, "127.0.0.1", resolve));
const port = reader.address().port;
await new Promise((resolve, reject) => reader.close((error) => error ? reject(error) : resolve()));
const base = "http://127.0.0.1:" + port;
const api = base + "/api/v1/admin";
const python = process.env.ZHIXU_ADMIN_TEST_PYTHON || path.resolve("backend/.venv/Scripts/python.exe");
const backend = spawn(python, ["-B", "-m", "scripts.admin_demo", "--serve-ui", "--port", String(port)],
  { cwd:path.resolve("backend"), windowsHide:true, env:{...process.env,ZHIXU_ADMIN_PASSWORD:password},
    stdio:["ignore","pipe","pipe"] });
const stopped = once(backend, "exit");
let logs = "";
backend.stdout.on("data", (data) => { logs += data; });
backend.stderr.on("data", (data) => { logs += data; });
let browser;

async function ready() {
  for (let retry = 0; retry < 120; retry++) {
    if (backend.exitCode !== null) throw new Error(logs || "Launch failed.");
    try {
      const response = await fetch(base + "/api/v1/health");
      if (response.ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("Timed out waiting for backend.\n" + logs);
}

const request = (resource, init) => fetch(api + resource, init);
async function loginUI(page, screenshot) {
  await page.goto(base + "/#/courses");
  await page.waitForURL(/#\/login/);
  if (screenshot) await page.screenshot({path:screenshot,animations:"disabled"});
  await page.locator('input:visible').first().fill("demo-admin");
  await page.locator('input[type=password]').fill(password);
  const loginResponse = page.waitForResponse((response) => response.url().endsWith("/api/v1/admin/auth/login"));
  await page.getByRole("button", {name:/登录/}).click();
  const response = await loginResponse;
  assert.equal(response.status(), 200);
  return (await response.json()).accessToken;
}

try {
  await ready();
  assert.equal((await request("/overview")).status,401);
  const studentResponse = await fetch(base + "/api/v1/auth/demo",{method:"POST"});
  assert.equal(studentResponse.status,201);
  const studentToken = (await studentResponse.json()).accessToken;
  assert.equal((await request("/overview", {headers:{Authorization:"Bearer " + studentToken}})).status,401);
  browser = await chromium.launch({ executablePath:process.env.ZHIXU_SMOKE_CHROMIUM });
  const page = await browser.newPage({ viewport:{width:1440,height:960} });
  const failures=[];
  page.on("pageerror", (error) => failures.push(String(error)));
  await mkdir(path.resolve("verification/screenshots"),{recursive:true});
  const token = await loginUI(page, "verification/screenshots/login.png");
  const headers={Authorization:"Bearer " + token};
  const overview = await (await request("/overview",{headers})).json();
  assert.ok(overview.courses >= 3 && overview.registeredUsers >= 1);
  const guests=await (await request("/users?kind=guest",{headers})).json();
  assert.ok(guests.items.length && guests.items.every((user) => user.isGuest && user.email === ""));

  await page.getByRole("navigation",{name:"后台导航"}).getByRole("link",{name:"总览",exact:true}).click();
  await page.getByText("注册用户",{exact:false}).first().waitFor();
  await page.screenshot({path:"verification/screenshots/dashboard.png",animations:"disabled"});
  await page.getByRole("navigation",{name:"后台导航"}).getByRole("link",{name:"用户管理",exact:true}).click();
  await page.getByText("林同学",{exact:true}).first().waitFor();
  await page.screenshot({path:"verification/screenshots/users.png",animations:"disabled"});
  await page.getByPlaceholder(/姓名|邮箱/).fill("林同学");
  const filtered = page.waitForResponse((response) => response.url().includes("/api/v1/admin/users?") && new URL(response.url()).searchParams.get("q") === "林同学");
  await page.getByRole("button",{name:"搜索",exact:true}).click();
  assert.equal((await (await filtered).json()).total,1);

  await page.getByRole("navigation",{name:"后台导航"}).getByRole("link",{name:"课程管理",exact:true}).click();
  const row = page.getByRole("row").filter({hasText:"线性代数（体验）"});
  await row.getByRole("button",{name:"恢复",exact:false}).click();
  const action = page.waitForResponse((response) => response.request().method() === "PATCH" && response.url().includes("/api/v1/admin/courses/"));
  await page.locator(".el-message-box").getByRole("button",{name:"确认恢复",exact:true}).click();
  assert.equal((await action).status(),200);
  await row.getByRole("button",{name:"归档",exact:false}).waitFor();
  const log=await (await request("/audit",{headers})).json();
  assert.equal(log.items[0].action,"course.restore");
  assert.equal(log.items[0].courseName,"线性代数（体验）");
  assert.equal(log.items[0].courseId,"linear");
  assert.ok(log.items[0].ownerId);
  await page.screenshot({path:"verification/screenshots/courses.png",animations:"disabled"});
  await page.getByRole("navigation",{name:"后台导航"}).getByRole("link",{name:"操作日志",exact:true}).click();
  await page.getByText("线性代数（体验）",{exact:true}).first().waitFor();
  await page.screenshot({path:"verification/screenshots/audit.png",animations:"disabled"});
  assert.deepEqual(failures,[]);

  const mobile = await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  await loginUI(mobile);
  await mobile.goto(base + "/#/dashboard");
  await mobile.getByText("注册用户",{exact:false}).first().waitFor();
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
  const itemTops = await mobile.getByRole("navigation",{name:"后台导航"}).getByRole("link").evaluateAll((links) => links.map((item) => item.getBoundingClientRect().top));
  assert.equal(itemTops.length,4);
  assert.equal(new Set(itemTops).size,1,"mobile navigation should fit in a single row");
  await mobile.screenshot({path:"verification/screenshots/mobile-dashboard.png",animations:"disabled"});
  assert.equal((await request("/auth/logout",{method:"POST",headers})).status,204);
  assert.equal((await request("/auth/me",{headers})).status,401);
  console.log("Passed real API authorization, desktop/mobile login, dashboard, user listing, course restore, audit and revoked session.");
} finally {
  await browser?.close();
  backend.kill();
  await stopped;
}


