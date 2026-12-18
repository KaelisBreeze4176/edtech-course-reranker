from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class Course:
    course_id: str
    title: str
    summary: str
    delivery: str
    deadline: date
    educator_report: str


@dataclass(frozen=True)
class RerankRequest:
    query: str
    learner_deadline: date
    courses: tuple[Course, ...]
    top_k: int = 3


def active_courses(request: RerankRequest, today: date) -> tuple[Course, ...]:
    return tuple(course for course in request.courses if course.deadline >= today)


class InfraiReranker:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = "https://api.infrai.cc/v1"

    def embed(self, text: str) -> list[float]:
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")
        result = client.embeddings.create(model="text-embedding-3-small", input=text)
        return list(result.data[0].embedding)

    def rerank(self, query: str, candidates: list[str], top_k: int) -> list[int]:
        payload = {
            "query": query,
            "candidates": candidates,
            "top_k": top_k,
            "model": "auto",
            "vendor": "cohere",
        }
        envelope = self._request("POST", "/v1/ai/rerank", payload)
        data = envelope.get("data", {})
        results = data.get("results", data) if isinstance(data, dict) else data
        if not isinstance(results, list):
            raise ValueError("rerank response data must contain a results list")
        indexes: list[int] = []
        for item in results:
            index = item.get("index") if isinstance(item, dict) else item
            if isinstance(index, int):
                indexes.append(index)
        return indexes

    def _request(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = urllib.request.Request(
                self.base_url.removesuffix("/v1") + path,
                data=body,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read()
                retry_after = error.headers.get("Retry-After")
            except urllib.error.URLError:
                raise
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if status == 429 and attempt < 2:
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("request retry budget exhausted")


def rank_courses(request: RerankRequest, client: InfraiReranker, today: date) -> list[Course]:
    eligible = active_courses(request, today)
    if not eligible:
        return []
    candidates = [f"{course.title}. {course.summary}. Delivery: {course.delivery}." for course in eligible]
    ordered_indexes = client.rerank(request.query, candidates, min(request.top_k, len(candidates)))
    return [eligible[index] for index in ordered_indexes if 0 <= index < len(eligible)]
