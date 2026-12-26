import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { createRequire } from "node:module";
import path from "node:path";

const root = process.cwd();
const frontend = path.join(root,"frontend");
const backend = path.join(root,"admin-system","backend");
const require = createRequire(path.join(frontend,"package.json"));
const { chromium } = require("playwright");

async function freePort() {
  const listener = createServer();
  await new Promise((resolve) => listener.listen(0,"127.0.0.1",resolve));
  const port = listener.address().port;
  await new Promise((resolve,reject) => listener.close((failure) => failure ? reject(failure) : resolve()));
  return port;
}

const backendPort = await freePort();
const frontendPort = await freePort();
const ui = "http://127.0.0.1:" + frontendPort;
const api = "http://127.0.0.1:" + backendPort + "/api/v1";
const processes = [];

function start(executable, args, cwd, env = {}, input) {
  const child = spawn(executable,args,{cwd,env:{...process.env,...env},stdio:["pipe","pipe","pipe"],windowsHide:true});
  processes.push(child);
  let output = "";
  for (const stream of [child.stdout,child.stderr]) stream.on("data", (data) => { output += data; });
  child.stdin.end(input);
  return {child,get output(){return output;}};
}

async function waitForServer(url, process) {
  for (let step=0; step<120; step++) {
    if (process.child.exitCode !== null) throw new Error(process.output);
    try {
      if ((await fetch(url)).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve,100));
  }
  throw new Error("Server startup timed out.\n"+process.output);
}

let token;
async function request(endpoint, method="GET", body) {
  const headers = new Headers();
  if (token) headers.set("Authorization", "Bearer " + token);
  if (body && !(body instanceof FormData)) headers.set("Content-Type","application/json");
  const data = body && !(body instanceof FormData) ? JSON.stringify(body) : body;
  const response = await fetch(api + endpoint,{method,headers,body:data});
  const payload = await response.json();
  assert.ok(response.ok, method + " " + endpoint + ": " + JSON.stringify(payload));
  return payload;
}

let browser;
try {
  const apiProcess = start(path.join(backend,".venv","Scripts","python.exe"),["-B","-"],backend,{}, 
  "from pathlib import Path\nfrom tempfile import TemporaryDirectory\nfrom app.config import Settings\nfrom app.main import create_app\nfrom scripts.admin_demo import demo_database\nimport uvicorn\nwith TemporaryDirectory() as directory:\n db=demo_database(Path(directory)/'smoke.db')\n try:\n  settings=Settings(ai_api_key='',ai_model='',ai_base_url='',demo_enabled=True,cors_origins=['"+ui+"'])\n  uvicorn.run(create_app(settings,database=db),host='127.0.0.1',port="+backendPort+",log_level='warning')\n finally:\n  db.close()\n");
  const uiProcess = start(process.execPath,["node_modules/vite/bin/vite.js","--host","127.0.0.1","--port",String(frontendPort),"--strictPort"],frontend,{VITE_API_BASE_URL:api});
  await Promise.all([waitForServer(api + "/health",apiProcess),waitForServer(ui,uiProcess)]);
  const login=await request("/auth/demo","POST");
  token=login.accessToken;
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.ZHIXU_SMOKE_CHROMIUM,
  });
  const page = await browser.newPage({ reducedMotion: "reduce" });
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.addInitScript(({ token, userId }) => {
    sessionStorage.setItem("zhixu-api-token", token);
    localStorage.setItem("zhixu-workspace-guide:" + userId, JSON.stringify({
      seen: true, active: false, step: 0, courseId: "",
    }));
  }, { token, userId: login.user.id });
  await page.goto(ui + "/#/app/settings");
  await page.getByRole("button", { name: "更换头像", exact: true }).waitFor();
  await page.locator("#user-name").fill("只编辑还没保存的昵称");
  const images = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 32;
    const context = canvas.getContext("2d");
    return ["#e45169", "#287aed"].map((color) => {
      context.fillStyle = color;
      context.fillRect(0, 0, 32, 32);
      return canvas.toDataURL("image/png").split(",")[1];
    });
  });
  const [firstAvatar, secondAvatar] = images.map((image, index) => ({
    name: `avatar-${index}.png`,
    mimeType: "image/png",
    buffer: Buffer.from(image, "base64"),
  }));
  const fileInput = page.locator('input[type="file"]');
  const topAvatar = page.locator(".topbar .user-avatar img");
  const profileAvatar = page.locator(".profile-editor .user-avatar img");
  let avatarCommitted = false;
  let checkedBeforeSave = false;
  await page.route("**/api/v1/auth/me", (route) => {
    checkedBeforeSave ||= !avatarCommitted;
    return route.continue();
  }, { times: 1 });
  await page.route("**/api/v1/profile", async (route) => {
    assert.equal(route.request().method(), "PATCH");
    await new Promise((resolve) => setTimeout(resolve, 500));
    const response = await route.fetch();
    avatarCommitted = response.ok();
    await route.fulfill({ response });
  }, { times: 1 });

  await fileInput.setInputFiles(firstAvatar);
  await page.locator(".settings-tabs").getByRole("link", { name: "作答历史" }).click();
  await page.waitForURL(/\/app\/history$/);
  assert.equal(checkedBeforeSave, false, "Navigation read the account before the avatar was saved");
  await topAvatar.waitFor({ timeout: 3500 });
  const avatar = await topAvatar.getAttribute("src");
  assert.match(avatar, /^data:image\/jpeg;base64,/);
  const saved = await request("/profile");
  assert.equal(saved.avatar, avatar);
  assert.equal(saved.name, login.user.profile.name);

  await page.reload();
  await topAvatar.waitFor();
  assert.equal(await topAvatar.getAttribute("src"), avatar);
  await page.getByRole("link", { name: "打开个人设置" }).click();
  await profileAvatar.waitFor();
  assert.equal(await profileAvatar.getAttribute("src"), avatar);

  await page.route("**/api/v1/profile", async (route) => {
    assert.equal(route.request().method(), "PATCH");
    await route.fulfill({
      status: 503,
      headers: { "Access-Control-Allow-Origin": ui },
      json: { error: { message: "暂时无法保存头像，请重试。" } },
    });
  }, { times: 1 });
  await fileInput.setInputFiles(secondAvatar);
  await page.locator(".profile-editor").getByRole("alert")
    .filter({ hasText: "暂时无法保存头像，请重试。" }).waitFor();
  assert.equal(await topAvatar.getAttribute("src"), avatar);
  assert.equal(await profileAvatar.getAttribute("src"), avatar);
  assert.equal((await request("/profile")).avatar, avatar);

  await page.getByRole("button", { name: "恢复默认" }).click();
  await page.locator(".settings-tabs").getByRole("link", { name: "作答历史" }).click();
  await page.waitForURL(/\/app\/history$/);
  await topAvatar.waitFor({ state: "hidden" });
  assert.equal((await request("/profile")).avatar, "");
  assert.deepEqual(errors, []);
  console.log("Browser passed delayed upload, immediate navigation, reload, failed save, and reset.");
} finally {
  await browser?.close();
  for (const process of processes) process.kill();
}
