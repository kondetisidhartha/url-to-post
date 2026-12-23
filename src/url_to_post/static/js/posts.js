// Posts tab.

import { $, copy, postJson, readUrl, show, startTimer } from "./dom.js";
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
  const url = readUrl($("url"));
  if (!url) {
    show($("message"), "Enter an article URL.");
    $("url").focus();
    return;
  }

  const variants = Number($("variants").value);
  state.busy = true;
  updateButtons();
  $("results").hidden = true;
  show($("message"), "");
  const stopTimer = startTimer($("progress"), "Reading the article and writing posts");
  try {
    const result = await postJson("/api/posts", { url, variants });
    showResults(result, variants, stopTimer());
  } catch (error) {
    show($("message"), error.message);
  } finally {
    stopTimer();
    state.busy = false;
    await checkStatus();
  }
}

$("form").addEventListener("submit", generate);
