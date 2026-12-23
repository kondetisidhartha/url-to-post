# URL to Post

A practice project with practical LLM features, each in its own tab with an explanation of how it
works. It runs with a free local LLM, or a hosted one with your own API key.

| Tab | What it does | What it shows |
|---|---|---|
| Posts | Turns an article URL into posts for X | Checking LLM output against its source |
| Invoices: JSON Schema | Reads PDF invoices | Structured output by hand, over plain HTTP |
| Invoices: Pydantic | Reads PDF invoices | Structured output with a class and the OpenAI SDK |
| Images | Turns an article into a picture | A workflow with two models and human approval |
| Control flow | Turns an outline into an article, a LinkedIn post and a picture description | Sequential, repeated, conditional and parallel steps |

**Built with:** Python, FastAPI, Pydantic, Ollama, Pytest

## Setup

The app runs on your computer. There are two ways to connect an LLM.

### Option 1: Ollama (free, no account)

1. Install [Ollama](https://ollama.com) and [uv](https://docs.astral.sh/uv/). On a Mac with
   Homebrew:

   ```bash
   brew install ollama uv
   ```

2. Start it:

   ```bash
   ollama serve
   ```

3. In a second terminal, download the model (about 2 GB, only needed once):

   ```bash
   ollama pull llama3.2:3b
   ```

4. Get the code:

   ```bash
   git clone https://github.com/kondetisidhartha/url-to-post.git
   ```

5. Start the app:

   ```bash
   cd url-to-post && uv run uvicorn url_to_post.main:app
   ```

6. Open <http://localhost:8000>, paste an article URL and click **Generate**.

After the first setup you only need steps 5 and 6, because the page has a button to start and stop
Ollama.

### Option 2: API key (paid per use, no model to download)

1. Install [uv](https://docs.astral.sh/uv/), then get the code:

   ```bash
   git clone https://github.com/kondetisidhartha/url-to-post.git
   ```

2. Create your settings file:

   ```bash
   cd url-to-post && cp .env.example .env
   ```

3. Create a key at [platform.openai.com](https://platform.openai.com/api-keys), then open `.env`
   and replace `your-key-here`:

   ```
   LLM_API_KEY=your-key-here
   LLM_BASE_URL=https://api.openai.com/v1
   LLM_MODEL=gpt-6-luna
   ```

4. Start the app and open <http://localhost:8000>:

   ```bash
   uv run uvicorn url_to_post.main:app
   ```

The key is billed to you, and article text is sent to the provider. Git ignores `.env`, so never
share or commit it. Delete `.env` to go back to Ollama. Other providers with an OpenAI-compatible
API work too: change the address and model.

## Invoices

Both invoice tabs read PDF invoices and return the vendor, customer, date, subtotal, tax and
total as structured data. Try them with the sample files in `samples/invoices`. They do the same job
in two ways:

| | JSON Schema | Pydantic |
|---|---|---|
| Schema | Written by hand | Created from a Python class |
| Request | Plain HTTP with httpx | OpenAI SDK, `responses.parse` |
| Answer | JSON text, parsed in code | A typed `Invoice` object |
| Code | `invoices/with_json_schema.py` | `invoices/with_pydantic.py` |

Values are checked against the PDF, and subtotal + tax must equal the total. Anything that fails is
marked so you can check it. Results are saved in `invoices.db` on your computer. With an API key,
the invoice text is sent to the provider. Scanned PDFs without text are not supported.

## Images

1. The text model reads an article and describes a picture. This is free with Ollama.
2. You read the description and change it if you like.
3. The image model draws it. **This step needs an API key** and costs about $0.005 per image, because
   image models are too large for most laptops.

Without a key, steps 1 and 2 still work, and the page explains what is missing. To add one, create it
at [platform.openai.com](https://platform.openai.com/api-keys), add this line to `.env` in the project
folder (create the file if needed), and restart the app:

```
IMAGE_API_KEY=your-key-here
```

The key is separate from `LLM_API_KEY`, so text can stay free with Ollama. The image step has only
been tested with a fake image service, not with a real key.

## Control flow

One workflow that uses all four patterns, shown as a live timeline:

| Pattern | Step |
|---|---|
| Sequential | Write the first draft |
| Repeat | Review and rewrite, up to three drafts |
| Conditional | Leave the loop early when every outline point is covered |
| Parallel | Write a LinkedIn post and describe a picture |

For the review, the model answers one yes or no question for each outline point, and code turns the
missing points into feedback. There is a sample outline in `samples/outlines`. With Ollama on one
computer, the parallel steps overlap but did not finish sooner in testing.

## How posts are checked

1. Downloads the page and extracts the article text.
2. Asks the model to quote a sentence from the article and write a post about it.
3. Checks each post: the quote must be in the article, the numbers must match the quote, and the
   post must fit X's 280 characters.
4. Asks again for any post that fails.

A post can still misread a real quote, so compare the two before publishing.

## API

```bash
curl http://localhost:8000/api/posts \
  -H "Content-Type: application/json" \
  -d '{"url": "http://paulgraham.com/greatwork.html", "variants": 2}'
```

All endpoints are documented at <http://localhost:8000/docs>.

## Folder structure

```
src/url_to_post/
  main.py          Puts the app together
  core/            Shared: settings, errors, LLM access, access rules
  ollama_server/   LLM status, and starting or stopping Ollama
  articles/        Shared: download a page safely, extract its text
  posts/           Posts tab: generate and check
  invoices/        Both invoice tabs: read PDF, extract, check, save
  images/          Images tab: describe, approve, draw
  workflow/        Control flow tab: steps, order, live progress
  static/          Web page, with one JavaScript file per tab
samples/           Files to try the app with
tests/             Same folders as the code
```

## Tests

```bash
uv run pytest
```
