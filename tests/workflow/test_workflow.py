"""Control flow tab. Only the LLM is faked, so the order of the real steps is tested."""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from url_to_post import main
from url_to_post.core.config import Settings, get_settings
from url_to_post.core.llm import get_llm_client
from url_to_post.workflow import steps as step_module
from url_to_post.workflow.flow import run_workflow
from url_to_post.workflow.progress import Progress
from url_to_post.workflow.steps import Steps, remove_code_fence, split_outline

OUTLINE = "- Bees dance to share directions\n- Flowers need bees"
FIRST = "Bees dance to tell others the way."
SECOND = "Many flowers cannot grow without bees."
DRAFT = f"# Bees\n\n{FIRST} {SECOND} " + "They work all day long. " * 30
# One answer for each of the two outline points.
COVERED = [{"covered": True}, {"covered": True}]
INCOMPLETE = [{"covered": True}, {"covered": False}]
PICTURE = {
    "main_idea": "Bees help.",
    "description": "A golden bee flies over a green field with red flowers, in soft watercolor.",
}
ERROR = httpx.Response(500, json={"error": {"message": "x"}})


def kind_of(body):
    system = body["messages"][0]["content"]
    if system == step_module.EVALUATOR:
        return "review"
    if system == step_module.LINKEDIN_WRITER:
        return "linkedin"
    return "draft" if system == step_module.WRITER else "picture"


class FakeLLM:
    def __init__(self, reviews=(COVERED,), draft=DRAFT, linkedin="Bees matter.", picture=PICTURE):
        self.reviews = [answer for review in reviews for answer in review]
        self.answers = {"draft": draft, "linkedin": linkedin, "picture": picture}
        self.calls, self.bodies = [], []

    async def __call__(self, request):
        body = json.loads(request.content)
        kind = kind_of(body)
        self.calls.append(kind)
        self.bodies.append(body)
        answer = self.reviews.pop(0) if kind == "review" else self.answers[kind]
        if isinstance(answer, httpx.Response):
            return answer
        content = answer if isinstance(answer, str) else json.dumps(answer)
        message = {"role": "assistant", "content": content}
        return httpx.Response(200, json={"choices": [{"index": 0, "message": message}]})

    def client(self):
        return AsyncOpenAI(
            base_url="http://llm.test/v1",
            api_key="test",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(self)),
        )


@pytest.fixture
def run(monkeypatch):
    def send(llm, outline=OUTLINE):
        overrides = main.app.dependency_overrides
        monkeypatch.setitem(overrides, get_settings, lambda: Settings(_env_file=None))
        monkeypatch.setitem(overrides, get_llm_client, llm.client)
        response = TestClient(main.app).post("/api/workflow", json={"outline": outline})
        assert response.status_code == 200, response.text
        return [json.loads(line) for line in response.text.splitlines()]

    return send


def titles(events):
    return [event["title"] for event in events if event["type"] == "started"]


def test_a_good_first_draft_skips_the_rewrite(run):
    llm = FakeLLM()
    events = run(llm)
    assert titles(events) == [
        "Write draft 1",
        "Evaluate draft 1",
        "Is the draft good enough?",
        "Write LinkedIn post",
        "Describe picture",
    ]
    assert events[-1]["type"] == "result"
    assert events[-1]["article"] == DRAFT.strip()
    assert events[-1]["linkedin_post"] == "Bees matter."
    assert events[-1]["picture"] == PICTURE["description"]


def test_a_missing_point_leads_to_a_rewrite_with_the_reason(run):
    llm = FakeLLM(reviews=[INCOMPLETE, COVERED])
    run(llm)
    assert llm.calls[:5] == ["draft", "review", "review", "draft", "review"]
    rewrite = llm.bodies[3]["messages"][1]["content"]
    feedback = rewrite.split("<feedback>")[1]
    assert "Flowers need bees" in feedback
    assert "Bees dance" not in feedback


def test_the_loop_stops_at_the_limit(run):
    llm = FakeLLM(reviews=[INCOMPLETE] * 5)
    events = run(llm)
    assert llm.calls.count("draft") == 3
    assert llm.calls.count("review") == 3 * 2
    assert any("limit" in event.get("text", "") for event in events)
    assert events[-1]["type"] == "result"


def test_a_draft_with_a_wrong_length_is_rejected_without_asking_the_model(run):
    llm = FakeLLM(draft="Too short.")
    events = run(llm)
    assert "review" not in llm.calls
    assert any("2 words" in event.get("text", "") for event in events)


async def test_the_last_two_steps_run_at_the_same_time():
    """Each step waits for the other to start, so this only ends when they overlap."""
    llm = FakeLLM()
    started = {"linkedin": asyncio.Event(), "picture": asyncio.Event()}

    async def handler(request):
        kind = kind_of(json.loads(request.content))
        if kind in started:
            started[kind].set()
            await asyncio.gather(*(event.wait() for event in started.values()))
        return await llm(request)

    transport = httpx.MockTransport(handler)
    client = AsyncOpenAI(
        base_url="http://llm.test/v1",
        api_key="test",
        http_client=httpx.AsyncClient(transport=transport),
    )
    progress = Progress()
    async with asyncio.timeout(5):
        work = run_workflow(Steps(client, "fake", None), progress, OUTLINE)
        events = [event async for event in progress.follow(work)]
    assert events[-1].type == "result"


def test_a_failed_parallel_step_keeps_the_other_results(run):
    events = run(FakeLLM(linkedin=ERROR))
    assert [event["type"] for event in events].count("failed") == 1
    assert "linkedin_post" not in events[-1]
    assert events[-1]["article"] and events[-1]["picture"]


@pytest.mark.parametrize(
    "llm", [FakeLLM(draft=ERROR), FakeLLM(draft=" "), FakeLLM(reviews=[["not json"]])]
)
def test_an_earlier_failure_ends_the_workflow_with_a_reason(run, llm):
    events = run(llm)
    assert events[-1]["type"] == "failed"
    assert events[-1]["text"]
    assert "step" not in events[-1]
    assert "linkedin" not in llm.calls


async def test_leaving_the_page_cancels_the_workflow():
    cancelled = asyncio.Event()

    async def work():
        progress.send("started")
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    progress = Progress()
    events = progress.follow(work())
    await anext(events)
    await events.aclose()
    async with asyncio.timeout(1):
        await cancelled.wait()


@pytest.mark.parametrize("outline", ["", "too short", "x" * 2001])
def test_refuses_an_unusable_outline(outline):
    assert TestClient(main.app).post("/api/workflow", json={"outline": outline}).status_code == 422


def test_reads_the_outline_line_by_line():
    assert split_outline("- One\n\n  * Two\n3. Three\n4) Four\n2026 was good") == [
        "One",
        "Two",
        "Three",
        "Four",
        "2026 was good",
    ]


def test_asks_about_one_point_at_a_time_and_without_randomness(run):
    llm = FakeLLM()
    run(llm)
    reviews = [body for body in llm.bodies if kind_of(body) == "review"]
    points = [body["messages"][1]["content"].split("Point: ")[1] for body in reviews]
    assert points == ["Bees dance to share directions", "Flowers need bees"]
    assert {body["temperature"] for body in reviews} == {0}


def test_removes_a_code_fence_around_the_text():
    assert remove_code_fence("```markdown\n# Bees\n```") == "# Bees"
    assert remove_code_fence("Use ```code``` here") == "Use ```code``` here"
