// The "How to run" dialog.

import { $, copy } from "./dom.js";

export function openGuide() {
  if (!$("guide").open) $("guide").showModal();
}

$("open-guide").addEventListener("click", openGuide);
$("public-guide").addEventListener("click", openGuide);
$("close-guide").addEventListener("click", () => $("guide").close());
// A click outside the dialog's content lands on the dialog element itself.
$("guide").addEventListener("click", (event) => event.target === $("guide") && $("guide").close());
for (const command of document.querySelectorAll(".command")) {
  const button = command.querySelector("button");
  button.addEventListener("click", () => copy(button, command.querySelector("code").textContent));
}
