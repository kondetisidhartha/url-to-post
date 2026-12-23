# URL to Post

A Python API that turns an article URL into ready-to-publish X (Twitter) posts using an LLM.

You send a URL. The service downloads the page safely, extracts the article text, asks an LLM for
posts, and checks the answer before returning it. It works with a free local model or a hosted one.

**Built with:** Python, FastAPI, Pydantic, httpx, trafilatura, OpenAI SDK, Pytest

**Status:** in development. The API is covered by automated tests that use a simulated LLM.
Testing with a real model is the next step.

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

Open <http://localhost:8000/docs>, choose `POST /api/posts`, then **Try it out**.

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
  "key_points": ["A fact from the article"],
  "posts": [{"text": "The post", "length": 8}],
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

`GET /health` returns `{"status": "ok"}`.

## Connect an LLM

An LLM is just a server that you send text to over HTTP. This project works with any server
that speaks the OpenAI chat format and supports JSON-schema output, so changing provider means
changing three values in `.env`, not code.

| Option | Cost | API key |
|---|---|---|
| [Ollama](https://ollama.com), runs on your computer (default) | Free | None |
| OpenAI | Paid per use | From platform.openai.com |

For Ollama, install and start it, then download the default model (about 2 GB):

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
  x_length.py    Character counting by X's rules
  schemas.py     Request, response and LLM output models
  config.py      Settings from environment variables
  errors.py      Errors mapped to HTTP responses
tests/           API, download and character count tests
```

## Design decisions

- **Article text is extracted with trafilatura, not an LLM.** This costs no tokens and is repeatable.
- **The LLM's answer is never trusted.** It must match a schema, and post length is counted by
  X's rules (links are 23, emoji are 2). Bad answers are retried with feedback.
- **Private addresses are blocked**, including through redirects and DNS changes, because users
  choose which URL the server opens.
- **Pages are treated as untrusted input.** The prompt tells the model to ignore instructions
  inside an article. This lowers the risk of prompt injection but cannot remove it.

## Limits

Some websites (Wikipedia, for example) refuse automated requests, and pages that need JavaScript
or a login have no readable text. The API returns a clear error in both cases.

## Tests

```bash
uv run pytest
uv run ruff check .
```

Tests fake the website and the LLM, so they need no network or API key.

## Roadmap

- [ ] Test and tune with a real LLM
- [ ] Rate limiting and authentication (required before a public deployment)
- [ ] Evaluation set for post quality
- [ ] Saved history
- [ ] Web UI
