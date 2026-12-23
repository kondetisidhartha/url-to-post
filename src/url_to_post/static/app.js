const $ = (id) => document.getElementById(id);

// Page and article text is always set with textContent, never as HTML, because it is untrusted.
const show = (element, text) => {
  element.textContent = text;
  element.hidden = !text;
};

let ready = false;
let busy = false;
let switching = false;
let isPublic = false;

// A real answer from llama3.2:3b, shown where the page is hosted without the Python app.
const EXAMPLE = {
  source_title: "How to Do Great Work, by Paul Graham",
  model: "llama3.2:3b",
  attempts: 1,
  posts: [
    {
      text: "Curiosity, delight, and the desire to do something impressive are the three most powerful motives for doing great work.",
      length: 119,
      source_quote:
        "The three most powerful motives are curiosity, delight, and the desire to do something impressive.",
    },
    {
      text: "Educational systems often pretend it's easy to choose a field, but they expect you to commit to it long before you know what it's really like.",
      length: 142,
      source_quote:
        "The educational systems in most countries pretend it's easy. They expect you to commit to a field long before you could know what it's really like.",
    },
  ],
};

async function request(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the app. Check that it is still running.");
  }
  const data = await response.json().catch(() => ({}));
  if (response.ok) return data;
  // FastAPI returns a list for invalid input, and our own errors return a sentence.
  const detail = typeof data.detail === "string" ? data.detail : "That is not a valid URL.";
  const error = new Error(
    response.status >= 500 && !data.detail ? "Something went wrong." : detail,
  );
  error.status = response.status;
  throw error;
}

function showStatus(status) {
  ready = status.running && status.model_ready && !status.key_missing;
  $("llm-dot").className = `dot ${ready ? "ready" : "off"}`;
  const action = status.can_stop ? "stop" : "start";
  $("power").dataset.action = action;
  $("power").textContent = action === "stop" ? "Stop Ollama" : "Start Ollama";
  $("power").hidden = !(status.can_start || status.can_stop);
  $("power").disabled = busy;
  $("generate").disabled = busy || !ready;
  if (ready) $("llm-text").textContent = `${status.model} is ready`;
  else if (status.key_missing) {
    $("llm-text").textContent = "API key missing. Add LLM_API_KEY to .env, then restart the app.";
  } else if (status.running) {
    $("llm-text").textContent = `Model missing. Run: ollama pull ${status.model}`;
  } else $("llm-text").textContent = "Ollama is not running";
}

async function checkStatus() {
  try {
    showStatus(await request("/api/llm"));
  } catch (error) {
    // No API at this address means only the page is hosted, for example on Vercel.
    if (error.status === 404) return showPublicPage();
    ready = false;
    $("generate").disabled = true;
    $("power").hidden = true;
    $("llm-dot").className = "dot off";
    $("llm-text").textContent = error.message;
  }
}

function showPublicPage() {
  isPublic = true;
  $("llm").hidden = true;
  $("form").hidden = true;
  $("public").hidden = false;
  $("example-label").hidden = false;
  showResults(EXAMPLE, 2, 18);
}

function openGuide() {
  if (!$("guide").open) $("guide").showModal();
}

async function togglePower() {
  const action = $("power").dataset.action;
  switching = true;
  $("power").disabled = true;
  $("generate").disabled = true;
  $("llm-text").textContent = action === "stop" ? "Stopping Ollama…" : "Starting Ollama…";
  show($("message"), "");
  let failure = "";
  try {
    await request(`/api/llm/${action}`, { method: "POST" });
  } catch (error) {
    failure = error.message;
  }
  switching = false;
  await checkStatus();
  show($("message"), failure);
}

async function copy(button, text) {
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy failed";
  }
  setTimeout(() => (button.textContent = "Copy"), 1500);
}

function showResults(result, requested, seconds) {
  $("source").textContent = result.source_title || "Generated posts";
  $("posts").replaceChildren(
    ...result.posts.map((post) => {
      const card = $("post-template").content.cloneNode(true);
      card.querySelector(".text").textContent = post.text;
      card.querySelector("blockquote").textContent = post.source_quote;
      card.querySelector(".count").textContent = `${post.length} / 280`;
      const button = card.querySelector("button");
      button.addEventListener("click", () => copy(button, post.text));
      return card;
    }),
  );
  const missing =
    result.posts.length < requested
      ? `Only ${result.posts.length} of ${requested} posts passed the checks. `
      : "";
  const attempts = result.attempts === 1 ? "1 attempt" : `${result.attempts} attempts`;
  $("details").textContent = `${missing}${result.model}, ${attempts}, ${seconds} seconds`;
  $("results").hidden = false;
}

async function generate(event) {
  event.preventDefault();
  if (busy || switching || !ready) return;
  let url = $("url").value.trim();
  if (!url) {
    show($("message"), "Enter an article URL.");
    $("url").focus();
    return;
  }
  if (!/^[a-z][a-z\d+.-]*:\/\//i.test(url)) url = `https://${url}`;

  const variants = Number($("variants").value);
  const started = Date.now();
  const elapsed = () => Math.round((Date.now() - started) / 1000);
  const tick = () => show($("progress"), `Reading the article and writing posts… ${elapsed()}s`);
  busy = true;
  $("generate").disabled = true;
  $("power").disabled = true;
  $("results").hidden = true;
  show($("message"), "");
  tick();
  const timer = setInterval(tick, 1000);
  try {
    const result = await request("/api/posts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, variants }),
    });
    showResults(result, variants, elapsed());
  } catch (error) {
    show($("message"), error.message);
  } finally {
    clearInterval(timer);
    show($("progress"), "");
    busy = false;
    await checkStatus();
  }
}

$("form").addEventListener("submit", generate);
$("power").addEventListener("click", togglePower);
$("open-guide").addEventListener("click", openGuide);
$("public-guide").addEventListener("click", openGuide);
$("close-guide").addEventListener("click", () => $("guide").close());
// A click outside the dialog's content lands on the dialog element itself.
$("guide").addEventListener("click", (event) => event.target === $("guide") && $("guide").close());
for (const command of document.querySelectorAll(".command")) {
  const button = command.querySelector("button");
  button.addEventListener("click", () => copy(button, command.querySelector("code").textContent));
}
// Lets people share a direct link to the instructions.
if (location.hash === "#run") openGuide();
// Notice when Ollama is started or stopped somewhere else.
window.addEventListener("focus", () => busy || switching || isPublic || checkStatus());
checkStatus();
