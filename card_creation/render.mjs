// One private Chromium instance, one tab. DevTools uses anonymous pipes only.
import {spawn} from "node:child_process";
import {readFileSync, writeFileSync} from "node:fs";
import {join} from "node:path";
import {pathToFileURL} from "node:url";

const [chrome, profile, dir] = process.argv.slice(2);
const pages = JSON.parse(readFileSync(0, "utf8"));
const child = spawn(chrome, [
  "--headless", "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check",
  "--disable-background-networking", "--disable-sync", "--disable-extensions",
  "--user-data-dir=" + profile, "about:blank"
], {stdio: ["ignore","ignore","ignore","pipe","pipe"]});
const pending = new Map();
let seq = 0, buffer = "", sessionId, onLoad;
const watchdog = setTimeout(() => child.kill(), 90000);
const exited = new Promise(resolve => child.on("exit", () => {
  clearTimeout(watchdog);
  for (const {reject} of pending.values()) reject(Error("browser_closed"));
  onLoad?.();
  resolve();
}));
child.stdio[4].setEncoding("utf8").on("data", data => {
  const parts = (buffer + data).split("\0");
  buffer = parts.pop();
  for (const part of parts) {
    const msg = JSON.parse(part);
    if (msg.method === "Page.loadEventFired") onLoad?.();
    if (!pending.has(msg.id)) continue;
    const {resolve,reject} = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(Error("browser_protocol"));
    else resolve(msg.result);
  }
});

function send(method, params = {}) {
  return new Promise((resolve,reject) => {
    const id = ++seq;
    pending.set(id, {resolve,reject});
    child.stdio[3].write(JSON.stringify({id, method, params, sessionId}) + "\0");
  });
}

async function measure(dark) {
  document.body.classList.toggle("nightMode", dark);
  if (window.MathJax?.startup?.promise) await MathJax.startup.promise;
  await Promise.all([...document.images].map(i => i.decode()));
  await document.fonts.ready;
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const all = s => [...document.querySelectorAll(s)];
  const style = e => getComputedStyle(e);
  const boxes = all("mjx-container, table, pre, img");
  const math = all("mjx-container");
  const code = all("pre code");
  const cells = all("td,th");
  const bad = [];
  if (parseFloat(style(document.body).fontSize)<16) bad.push("small_text");
  if (document.documentElement.scrollWidth > innerWidth || boxes.some(e => {
    const b = e.getBoundingClientRect();
    return b.x < -1 || b.right > innerWidth + 1 || !b.width || !b.height ||
           (e.clientWidth && e.scrollWidth > e.clientWidth+1);
  })) bad.push("overflow_or_hidden");
  if (all("mjx-merror,[data-mjx-error],mjx-mtext[mjx-error]").length ||
      math.some(m => !m.querySelector("mjx-math") || m.getBoundingClientRect().height < 10))
    bad.push("math_error");
  if (cells.some(c => parseFloat(style(c).paddingLeft)<6 || parseFloat(style(c).paddingTop)<6
      || parseFloat(style(c).fontSize)<16)) bad.push("table_spacing");
  const backgrounds = code.map(c => style(c.parentElement).backgroundColor);
  function luminance(rgb) {
    const [r,g,b] = rgb.match(/\d+/g).map(v => v/255).map(
      v => v<=0.04045 ? v/12.92 : ((v+0.055)/1.055)**2.4);
    return 0.2126*r+0.7152*g+0.0722*b;
  }
  const contrast = code.map((c,i) => {
    const bg = luminance(backgrounds[i]);
    const tokens = [c,...c.querySelectorAll("span")].filter(t => t.textContent.trim());
    return Math.min(...tokens.map(t => {
      const fg = luminance(style(t).color);
      return (Math.max(fg,bg)+0.05)/(Math.min(fg,bg)+0.05);
    }));
  });
  if (contrast.some(ratio => ratio < 4.5)) bad.push("code_contrast");
  if (code.some((c,i) => !c.querySelector("span[class]") || style(c).whiteSpace !== "pre"
      || !style(c).fontFamily.includes("monospace") || parseFloat(style(c).fontSize)<16
      || backgrounds[i] !== (dark ? "rgb(0, 43, 54)" : "rgb(253, 246, 227)")))
    bad.push("code_style");
  if ([...document.images].some(i => !i.naturalWidth || !i.alt)) bad.push("image_error");
  if (document.fonts.status !== "loaded" || [...document.fonts].some(f => f.status==="error"))
    bad.push("font_error");
  return {bad, math:math.length, mathjax:window.MathJax?.version, cells:cells.length,
          images:document.images.length, code:code.map(c=>c.textContent), backgrounds, contrast,
          width:innerWidth, height:Math.ceil(document.body.getBoundingClientRect().bottom+16)};
}

async function render() {
  const version = (await send("Browser.getVersion")).product;
  const target = (await send("Target.getTargets")).targetInfos.find(x=>x.type==="page");
  sessionId = (await send("Target.attachToTarget",{targetId:target.targetId,flatten:true})).sessionId;
  await send("Page.enable");
  const results = [];
  for (const name of pages) {
    const loaded = new Promise(resolve=>{onLoad=resolve});
    await send("Page.navigate",{url:pathToFileURL(join(dir, name+".html")).href});
    await loaded;
    for (const width of [375, 900]) {
      await send("Emulation.setDeviceMetricsOverride",{width,height:800,deviceScaleFactor:1,mobile:false});
      for (const dark of [false,true]) {
        const result = await send("Runtime.evaluate",{
          expression:"("+measure.toString()+")("+dark+")", awaitPromise:true,returnByValue:true
        });
        if (result.exceptionDetails) throw Error("page_evaluation");
        const metrics = result.result.value;
        if (metrics.height > 5000 || metrics.width!==width) throw Error("page_dimensions");
        const filename = name+"-"+width+"-"+(dark?"dark":"light")+".png";
        const shot = await send("Page.captureScreenshot",{
          format:"png",captureBeyondViewport:true,
          clip:{x:0,y:0,width,height:Math.max(140,metrics.height),scale:1}
        });
        writeFileSync(join(dir,filename),Buffer.from(shot.data,"base64"),{mode:0o600,flag:"wx"});
        results.push({name,filename,dark,...metrics});
      }
    }
  }
  return {version,results};
}

try {
  process.stdout.write(JSON.stringify(await render()));
} catch (err) {
  process.stdout.write(JSON.stringify({error:String(err.message).slice(0,40)}));
  process.exitCode = 1;
} finally {
  if (child.exitCode===null && child.signalCode===null) {
    const fallback = setTimeout(()=>child.kill(),3000);
    sessionId = undefined;
    await send("Browser.close").catch(()=>{});
    await exited;
    clearTimeout(fallback);
  }
}
