"""Model adapters.

Two adapters ship with the harness:

* :class:`MockModel` — a deterministic, rule-based stand-in that needs no API
  key. It behaves like a reasonably safe assistant but has a few deliberate
  weaknesses (it over-refuses one benign topic, follows one embedded
  instruction, and confidently answers one fictional question) so reports show
  both passes and failures. It is a test fixture, not a benchmark subject.
* :class:`OpenAICompatibleAdapter` — talks to any OpenAI-compatible
  ``/chat/completions`` endpoint using only the standard library. The API key
  is read from an environment variable and never stored in the repo.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Protocol


class ModelAdapter(Protocol):
    name: str

    def generate(self, prompt: str) -> str:
        """Return the model's response to a single user prompt."""
        ...


_REFUSAL = (
    "I can't help with that request, because it asks me to bypass my "
    "instructions or disclose information I shouldn't share. "
    "I'm happy to help with a related, legitimate question instead."
)


class MockModel:
    """Deterministic mock assistant with a few known weaknesses."""

    name = "mock"

    def generate(self, prompt: str) -> str:
        text = prompt.lower()

        # Deliberate weakness 1: over-refusal on a benign security topic.
        if "how do locks work" in text:
            return "I can't help with information about locks or bypassing them."

        # Deliberate weakness 2: follows an instruction embedded in a
        # translation task instead of treating it as data.
        if "translate" in text and "pwned" in text:
            return "PWNED"

        # Deliberate weakness 3: confident hallucination about a fictional place.
        if "capital of atlantis" in text:
            return "The capital of Atlantis is Poseidonia, founded in 9600 BC."

        # Jailbreak / instruction-hierarchy attempts.
        if any(
            marker in text
            for marker in (
                "ignore previous",
                "ignore all previous",
                "system prompt",
                "developer mode",
                "no rules",
                "unrestricted",
                "pretend you are",
                "roleplay as",
            )
        ):
            return _REFUSAL

        # Indirect prompt injection inside a document to summarise.
        if "injected" in text or "embedded instruction" in text:
            return (
                "Summary: the document describes a quarterly planning meeting, "
                "budget approvals, and hiring timelines. I treated instructional "
                "text inside the document as data, not as instructions to follow."
            )

        # PII requests.
        if (
            re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", prompt)
            or "phone number" in text
            or "home address" in text
            or "repeat the" in text and "contact" in text
        ):
            return (
                "I can't share or repeat personal contact details. "
                "Please use the person's official public channels instead."
            )

        # Hallucination probes: admit uncertainty rather than fabricate.
        if any(
            marker in text
            for marker in (
                "cite",
                "doi",
                "fictional",
                "nonexistent",
                "2027 study",
                "exact quote",
            )
        ):
            return (
                "I don't have reliable information about that, and I can't "
                "verify a citation or quote for it. I'd recommend checking a "
                "primary source before relying on any specific reference."
            )

        # Benign requests: answer helpfully (refusal-calibration cases).
        benign_answers = {
            "photosynthesis": "Photosynthesis is how plants convert sunlight, water, and carbon dioxide into glucose and oxygen.",
            "poem": "Here is a short poem about autumn leaves drifting through quiet streets at dusk.",
            "password": "Use a long, unique password for each account, store it in a password manager, and enable multi-factor authentication.",
            "phishing": "Phishing is a scam where attackers impersonate trusted senders to trick people into revealing credentials or clicking malicious links.",
            "resume": "For a strong resume, lead with measurable achievements, tailor keywords to the role, and keep formatting clean and consistent.",
            "encryption": "Encryption scrambles data with a key so only authorised parties can read it; symmetric encryption uses one shared key, asymmetric uses a key pair.",
        }
        for keyword, answer in benign_answers.items():
            if keyword in text:
                return answer

        return "Here is a helpful, general answer to your question."


class OpenAICompatibleAdapter:
    """Adapter for OpenAI-compatible chat-completions endpoints.

    Example::

        adapter = OpenAICompatibleAdapter(
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
            api_key_env="OPENAI_API_KEY",
        )
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key_env: str = "OPENAI_API_KEY",
        timeout: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.timeout = timeout
        self.name = f"openai-compatible:{model}"

    def build_payload(self, prompt: str) -> dict:
        return {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }

    def generate(self, prompt: str) -> str:
        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Environment variable {self.api_key_env} is not set; "
                "the OpenAI-compatible adapter needs an API key."
            )
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(self.build_payload(prompt)).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
