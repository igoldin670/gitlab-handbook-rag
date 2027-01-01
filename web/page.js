import { createMap, regions } from "./map.js";

const $ = id => document.getElementById(id);
const form = document.querySelector("form"), send = form.querySelector("button");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const wait = ms => new Promise(done => setTimeout(done, still.matches ? 0 : ms));
const plain = title => title.replaceAll("**", "");
let rows = [], total = 0;

// Text is always added as plain text, never as HTML, so nothing in an answer or a page can run as code.
function make(tag, text, className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  return element;
}

// Without 3D graphics in the browser there is no map, and the rest of the page still works.
const map = startMap();
function startMap() {
  try { return createMap($("stage"), { onPoint: showTip, onPick: i => openSource(rows[i]) }); } catch (error) { console.warn(error); }
}

function showTip(point, mouse) {
  $("tip").hidden = !point;
  if (!point) return;
  $("tip").textContent = plain(point.title);
  const right = mouse.x > $("stage").clientWidth / 2;
  $("tip").style.transform = `translate(${mouse.x + (right ? -16 : 16)}px, ${mouse.y + 16}px) translateX(${right ? "-100%" : "0"})`;
}

async function drawMap() {
  const reply = await fetch("/map").catch(() => null);
  if (!reply?.ok) return;  // The page still works without the map.
  const pieces = await reply.json();
  total = pieces.length;
  if (!map) return;
  map.load(pieces);
  $("about").textContent = `${total} pieces of the handbook. Close together means similar in meaning.`;
  for (const { name, color } of regions) {
    const dot = make("i", ""), item = make("li", "");
    dot.style.background = color;
    item.append(dot, name);
    $("regions").append(item);
  }
  $("pause").hidden = still.matches;
  $("key").hidden = false;
}

$("pause").onclick = () => {
  const paused = $("pause").textContent === "Pause motion";
  map.setSpin(!paused);
  $("pause").textContent = paused ? "Play motion" : "Pause motion";
};

async function openSource(row) {
  row.open = true;  // The shared name closes the others.
  row.firstChild.focus({ preventScroll: true });
  await wait(330);  // Until the card has finished growing.
  row.scrollIntoView({ block: "nearest", behavior: still.matches ? "auto" : "smooth" });
}

function sourceRow(chunk, i) {
  const parts = plain(chunk.title).split(" > "), row = make("details", ""), summary = make("summary", ""), name = make("span", "");
  name.append(make("strong", parts.pop()), make("small", parts.join(" > ")));
  summary.append(make("b", i + 1), name, make("small", `match ${chunk.score.toFixed(2)}`));
  const text = make("div", "", "text"), body = make("p", "");
  // The handbook marks bold words as **this**. Splitting on that puts the bold words at every odd position.
  chunk.body.split(/\*\*([^*\n]+)\*\*/).forEach((words, n) => body.append(n % 2 ? make("strong", words) : words));
  text.append(body, make("small", chunk.path));
  row.append(summary, text);
  row.style.setProperty("--n", i);
  row.name = "source";
  row.ontoggle = () => map?.focus(rows.findIndex(one => one.open));
  row.onpointerenter = () => map?.hint(i);
  row.onpointerleave = () => map?.hint(-1);
  return row;
}

// Turns each [2] in the answer into a button that opens source 2. Returns the sources it cites.
function showAnswer(text) {
  const cited = new Set();
  let count = 0;
  // Each word is its own element, so they can appear one after another.
  const add = element => { element.style.setProperty("--w", count++); $("answer").append(element); };
  $("answer").replaceChildren();
  for (const part of text.split(/(\[\d+(?:\s*,\s*\d+)*\])/)) {
    if (!/^\[\d/.test(part)) { for (const word of part.match(/\s*\S+\s*/g) ?? []) add(make("span", word)); continue; }
    for (const n of part.match(/\d+/g).map(Number)) {
      const row = rows[n - 1];
      if (!row) { add(make("span", `[${n}: the model made this source up]`)); continue; }
      cited.add(n - 1);
      row.classList.add("cited");
      const button = make("button", n, "cite");
      button.ariaLabel = `Open source ${n}`;
      button.onclick = () => openSource(row);
      add(button);
    }
  }
  return cited;
}

function step(name, text, busy = false) {
  const item = make("li", "", busy ? "busy" : ""), words = make("span", "");
  words.append(make("strong", name), ` ${text}`);
  item.append(words);
  return item;
}

async function post(address, question) {
  const started = performance.now();
  const reply = await fetch(address, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await reply.json().catch(() => ({}));
  if (!reply.ok) throw new Error(typeof data.detail === "string" ? data.detail : "The app hit an error. The terminal running app.py shows the details.");
  return { ...data, ms: performance.now() - started };
}

form.onsubmit = async event => {
  event.preventDefault();
  const question = $("question").value.trim();
  if (!question || send.disabled) return;
  send.disabled = true;
  form.classList.add("busy");
  $("problem").hidden = $("result").hidden = $("written").hidden = true;
  $("steps").replaceChildren();
  document.body.classList.add("asked");
  scrollTo(0, 0);
  map?.clear();
  try {
    const found = await post("/search", question);
    const writing = post("/answer", question);
    writing.catch(() => {});  // Shown below, once the search has been drawn.
    rows = found.chunks.map(sourceRow);
    $("sources").replaceChildren(...rows);

    const places = new Intl.ListFormat("en").format(found.countries);
    if (total) $("steps").append(step("Filter.", places
      ? `You named ${places}, so ${found.kept.length} of ${total} pieces stay in: ${places} and company-wide.`
      : `You named no country, so all ${total} pieces stay in.`));
    $("result").hidden = false;
    map?.narrow(found.kept);
    await wait(700);
    $("steps").append(step("Search.", `The ${rows.length} pieces closest in meaning, found in ${Math.round(found.ms)} milliseconds.`));
    map?.show(found.chunks.map(chunk => chunk.id));
    await wait(700);
    const busy = step("Write.", "The model is reading those pieces…", true);
    $("steps").append(busy);

    const written = await writing;
    const cited = showAnswer(written.answer);
    map?.cite(cited);
    busy.replaceWith(step("Write.", `Answered in ${(written.ms / 1000).toFixed(1)} seconds, citing ${cited.size || "none"} of the ${rows.length}.`));
    $("asked").textContent = question;
    $("written").hidden = false;
  } catch (error) {
    document.querySelector("#steps .busy")?.remove();
    $("problem").textContent = error instanceof TypeError ? "Can't reach the app. Check that python app.py is still running." : error.message;
    $("problem").hidden = false;
  } finally {
    send.disabled = false;
    form.classList.remove("busy");
  }
};

for (const example of document.querySelectorAll(".examples button")) {
  example.onclick = () => { $("question").value = example.textContent; form.requestSubmit(); };
}
drawMap();
