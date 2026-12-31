"""Model output is read aloud: hidden reasoning must never reach the caller."""

from types import SimpleNamespace

import pytest

pytest.importorskip("dotenv")
from advisory import generator  # noqa: E402


def _speak(monkeypatch, replies):
    it = iter(replies)
    monkeypatch.setattr(generator.groq_pool, "chat", lambda *a, **k: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=next(it)))]))
    return generator.generate_advisory("Okhla", "Okhla", 280, "Poor", 120.0, None, None, "pm25")


def test_reasoning_is_not_spoken(monkeypatch):
    assert _speak(monkeypatch, ["<think>\nThe user wants 3 sentences.\n</think>\n\nStay indoors."]) == "Stay indoors."


def test_unfinished_reasoning_moves_to_the_next_model(monkeypatch):
    assert _speak(monkeypatch, ["<think>The user wants", "Stay indoors."]) == "Stay indoors."
