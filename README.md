# URL to Post

A Python API and web page that turn an article URL into X (Twitter) posts using an LLM.

You send a URL. The service downloads the page safely, extracts the article text, asks an LLM for
posts, and checks the answer before returning it. It works with a free local model or a hosted one.

**Built with:** Python, FastAPI, Pydantic, httpx, trafilatura, OpenAI SDK, Pytest

**Status:** in development. It works end to end with a local Llama 3.2 3B model.

## How it works

```
URL -> safe download -> article text -> LLM (structured JSON) -> validation -> posts
                                             ^                       |
                                             +--- retry with feedback +
```

## Run it

You need [uv](https://docs.astral.sh/uv/) and access to an LLM (next section).

```bash
uv sync
cp .env.example .env
uv run uvicorn url_to_post.main:app --reload
```

Open <http://localhost:8000>. The button at the top starts Ollama, or stops it
when it is running. Then paste an
article URL and click **Generate**. Each post is shown with the sentence it is based on.

**Stop Ollama** also stops one you started yourself, so other programs using it lose access. Closing
the app only stops an Ollama that the page started. The API documentation is at <http://localhost:8000/docs>.

## API

`POST /api/posts`

```bash
curl http://localhost:8000/api/posts \
  -H "Content-Type: application/json" \
  -d '{"url": "http://paulgraham.com/greatwork.html", "variants": 2}'
```

`variants` is the number of posts to write, from 1 to 3. The response has this shape:

```json
{
  "source_title": "Title of the article",
  "posts": [
    {"text": "The post", "length": 8, "source_quote": "The sentence it is based on"}
  ],
  "model": "llama3.2:3b",
  "attempts": 1,
  "usage": {"input_tokens": 0, "output_tokens": 0}
}
```

| Status | Meaning |
|---|---|
| 400 | The URL is invalid or points to a private address |
| 422 | The request is invalid, or the page has no readable article |
| 502 | The website could not be downloaded, or the LLM gave no usable post |
| 503 | The LLM is unreachable, or rejected the request |

Other endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /api/llm` | Shows whether the LLM is running and the model is downloaded |
| `POST /api/llm/start` | Starts Ollama. Returns 403 unless called from the same computer |
| `POST /api/llm/stop` | Stops Ollama, with the same restriction |
| `GET /health` | Returns `{"status": "ok"}` |

## Connect an LLM

An LLM is just a server that you send text to over HTTP. This project works with any server
that speaks the OpenAI chat format and supports JSON-schema output, so changing provider means
changing three values in `.env`, not code.

| Option | Cost | API key |
|---|---|---|
| [Ollama](https://ollama.com), runs on your computer (default) | Free | None |
| OpenAI | Paid per use | From platform.openai.com |

For Ollama, install it, start it from the web page or with `ollama serve`, then download the
default model (about 2 GB):

```bash
ollama pull llama3.2:3b
```

An API key is a password that is billed to you. Keep it in `.env`, which git ignores.

## Project structure

```
src/url_to_post/
  main.py        API endpoints
  fetcher.py     Safe page download
  extractor.py   Article text extraction
  generator.py   LLM prompt, validation and retries
  grounding.py   Checks posts against the article
  x_length.py    Character counting by X's rules
  schemas.py     Request, response and LLM output models
  ollama.py      LLM status, and starting or stopping a local Ollama
  static/        Web page (plain HTML, CSS and JavaScript)
  config.py      Settings from environment variables
  errors.py      Errors mapped to HTTP responses
tests/           API, download, source check, web page and character count tests
```

## Design decisions

- **Article text is extracted with trafilatura, not an LLM.** This costs no tokens and is repeatable.
- **The LLM's answer is never trusted.** It must match a schema, and post length is counted by
  X's rules (links are 23, emoji are 2). Good posts are kept, and only bad ones are retried, with
  the reason.
- **Every post needs a source.** The model must quote a sentence first, then write about it. Code
  checks that the quote is really in the article, that the post adds no new numbers, and that it is
  not just a copy.
- **Private addresses are blocked**, including through redirects and DNS changes, because users
  choose which URL the server opens.
- **Only this computer can start or stop Ollama.** The endpoints refuse other machines, public host
  names and requests sent by other websites. Stop checks that the program really is Ollama.
- **Pages are treated as untrusted input.** The prompt tells the model to ignore instructions
  inside an article. This lowers the risk of prompt injection but cannot remove it.

## What testing with a real model changed

The first version passed all its tests with a simulated LLM. Llama 3.2 3B then showed problems the
simulation had hidden:

| Problem | Fix |
|---|---|
| Returned the example post from the prompt as its own answer | Removed the example |
| Returned 5 posts when asked for 2 | The JSON schema now sets the exact number |
| Joined two separate facts into a false claim | One quote per post, checked against the article |
| Added numbers that were not in its quote | Every number is checked against the quote |
| Copied sentences, or wrote as "I" | Both are rejected and retried |

In a small check (three articles, two runs each, on an 8 GB M1 Mac), all six runs then returned both
posts, in 6 to 17 seconds and 1 to 3 attempts. This is a sanity check, not a quality benchmark.

## Limits

The source check catches invented quotes and numbers, but a post can still misread a real quote.
Read each post next to its `source_quote` before publishing. Only the first 8,000 characters of an
article are used, to fit a small model's memory.

Some websites (Wikipedia, for example) refuse automated requests, and pages that need JavaScript
or a login have no readable text. The API returns a clear error in both cases.

## Tests

```bash
uv run pytest
uv run ruff check .
```

Tests fake the website and the LLM, so they need no network or API key.

## Roadmap

- [x] Test and tune with a real LLM
- [ ] Rate limiting and authentication (required before a public deployment)
- [ ] Evaluation set for post quality
- [ ] Saved history
- [x] Web UI
