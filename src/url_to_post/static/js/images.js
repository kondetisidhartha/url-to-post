// Images tab. A free model describes the picture, and a paid one draws it after a click.

import { $, postJson, readUrl, request, show, startTimer } from "./dom.js";
import { checkStatus, isBlocked, state, updateButtons, whenButtonsChange } from "./status.js";

let hasKey = false;
let imageAddress = "";

const updateCreateButton = () => {
  const hasDescription = $("image-description").value.trim() !== "";
  $("create-image").disabled = state.busy || state.switching || !hasKey || !hasDescription;
};

export async function loadImageStatus() {
  if (state.isPublic) return;
  try {
    const status = await request("/api/images");
    hasKey = !status.key_missing;
    $("image-key").hidden = hasKey;
    show($("image-price"), hasKey ? `Paid with your key: ${status.price}. Model: ${status.model}.` : "");
  } catch (error) {
    if (error.status !== 404) show($("create-message"), error.message);
  }
  updateCreateButton();
}

export function showDescription({ main_idea, description }) {
  show($("image-idea"), `Main idea: ${main_idea}`);
  $("image-description").value = description;
  updateCreateButton();
}

export function showPublicImages(example) {
  $("image-form").hidden = true;
  $("create-image").hidden = true;
  $("image-price").hidden = true;
  $("image-key").hidden = false;
  $("image-description").readOnly = true;
  $("draw-title").textContent = "Example description";
  showDescription(example);
}

async function run(progress, text, message, action) {
  state.busy = true;
  updateButtons();
  show(message, "");
  const stopTimer = startTimer(progress, text);
  try {
    await action();
  } catch (error) {
    show(message, error.message);
  } finally {
    stopTimer();
    state.busy = false;
    await checkStatus();
  }
}

async function describe(event) {
  event.preventDefault();
  if (isBlocked()) return;
  const url = readUrl($("image-url"));
  if (!url) {
    show($("image-message"), "Enter an article URL.");
    $("image-url").focus();
    return;
  }
  await run(
    $("image-progress"),
    "Reading the article and describing a picture",
    $("image-message"),
    async () => showDescription(await postJson("/api/images/description", { url })),
  );
}

async function create() {
  if ($("create-image").disabled) return;
  const description = $("image-description").value.trim();
  await run($("create-progress"), "Creating the image", $("create-message"), async () => {
    const image = await postJson("/api/images", { description });
    URL.revokeObjectURL(imageAddress);
    imageAddress = URL.createObjectURL(image);
    $("image").src = imageAddress;
    $("image").alt = description;
    $("download-image").href = imageAddress;
    $("download-image").download = `thumbnail.${image.type.split("/")[1]}`;
    $("image-result").hidden = false;
  });
}

whenButtonsChange(updateCreateButton);
$("image-form").addEventListener("submit", describe);
$("image-description").addEventListener("input", updateCreateButton);
$("create-image").addEventListener("click", create);
