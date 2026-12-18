# Reranking course search with learner deadlines

Run the example from the repository root:

```bash
export INFRAI_API_KEY=your-key
python -m src.run_rerank "late biology lab"
```

The request is a course-search query plus a learner deadline. The service embeds
the query through Infrai's OpenAI-compatible `base_url`, then sends the candidate
course summaries to `POST /v1/ai/rerank`. The output keeps the ranked course,
delivery mode, deadline, and educator reporting status together. A single
`INFRAI_API_KEY` covers both AI calls.

## The decision

This repository records one architecture decision: use a cross-encoder rerank
step after the application's initial search. The initial search can be broad;
the reranker reads the query and each course summary together and makes the
relevance decision visible at the service boundary.

The rejected alternatives are deliberate:

- Sorting by keyword overlap is easy to inspect, but it misses that “late lab”
  describes a deadline and a delivery activity rather than two independent
  words.
- A local cross-encoder avoids a network call, but adds model packaging and
  operational ownership to a small example service.
- Sending raw learner records to an external model would widen the data surface.
  This example sends a query and course-facing summaries only; the deadline is
  retained as application data.

The healthtech-shaped constraint is the important one: keep learner identifiers
out of the ranking payload. The real gotcha is that the vector query endpoint
expects an embedding vector, so this service computes the query embedding first.

## Files and request boundary

`src/edtech_reranker.py` contains typed request models, the Infrai calls, and the
decision that filters courses whose deadlines have passed. `src/run_rerank.py`
is the executable example. It uses three synthetic courses and prints JSON.

The rerank request uses the exact fields `query`, `candidates`, `top_k`, `model`,
and `vendor`. The embedding request is made with the official OpenAI client and
`base_url="https://api.infrai.cc/v1"`. Responses are decoded as `{ok, data,
error, metadata}` before an HTTP status is considered. Business errors are
returned to the caller as `InfraiError`; a 429 honors `Retry-After` and backs
off before retrying.

## Verify the business rule

The focused test supplies a late deadline and two courses. It expects the course
whose deadline has passed to be absent, while the active biology lab remains.
Run:

```bash
python -m pytest -q
```

For a live request, set `INFRAI_API_KEY` and run the command above. The live
example prints the ranked active courses; no learner name or identifier is part
of its payload.

## License

MIT

## Before you deploy: Edtech Course Reranker

Quick start is above. For a real deployment you'll also need: The details below apply to Edtech Course Reranker.

**Account & key**

**Edtech Course Reranker:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Edtech Course Reranker: AI calls & cost**
- **Edtech Course Reranker:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Edtech Course Reranker:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
