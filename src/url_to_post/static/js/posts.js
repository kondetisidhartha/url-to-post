// Posts tab.

import { $, copy, request, show } from "./dom.js";
import { checkStatus, isBlocked, state, updateButtons } from "./status.js";

export function showResults(result, requested, seconds) {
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
  if (isBlocked()) return;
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
  state.busy = true;
  updateButtons();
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
    state.busy = false;
    await checkStatus();
  }
}

$("form").addEventListener("submit", generate);
