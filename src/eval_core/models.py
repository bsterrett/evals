from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RateCard:
    input_usd_per_million: Decimal
    output_usd_per_million: Decimal
    max_input_tokens: int
    verified_at: date
    source: str
    cached_input_usd_per_million: Decimal | None = None
    cache_write_usd_per_million: Decimal | None = None
    # Charge for one hosted container session, needed for requests with `code_tool`.
    container_session_usd: Decimal | None = None

    def highest_input_rate(self) -> Decimal:
        return max(
            rate
            for rate in (
                self.input_usd_per_million,
                self.cached_input_usd_per_million,
                self.cache_write_usd_per_million,
            )
            if rate is not None
        )

    def reserve_cost(self, input_tokens: int, max_output_tokens: int) -> Decimal:
        if input_tokens < 0 or max_output_tokens < 1:
            raise ValueError("Token counts must be nonnegative and output must be positive")
        return (
            Decimal(input_tokens) * self.highest_input_rate()
            + Decimal(max_output_tokens) * self.output_usd_per_million
        ) / Decimal(1_000_000)

    def actual_cost(self, usage: "TokenUsage") -> Decimal:
        cached_rate = self.cached_input_usd_per_million or self.input_usd_per_million
        write_rate = self.cache_write_usd_per_million or self.input_usd_per_million
        return (
            Decimal(usage.input_tokens) * self.input_usd_per_million
            + Decimal(usage.cached_input_tokens) * cached_rate
            + Decimal(usage.cache_write_input_tokens) * write_rate
            + Decimal(usage.output_tokens) * self.output_usd_per_million
        ) / Decimal(1_000_000)


@dataclass(frozen=True)
class ModelConfig:
    id: str
    provider: str
    model: str
    rate: RateCard
    enabled: bool = True
    reasoning_effort: str | None = None
    thinking_type: str | None = None


@dataclass(frozen=True)
class BudgetSettings:
    campaign_usd: Decimal
    ledger: Path
    pricing_max_age_days: int


@dataclass(frozen=True)
class GenerationRequest:
    stage: str
    prompt: str
    max_output_tokens: int
    metadata: dict[str, Any] = field(default_factory=dict)
    # Optional system-level instructions (OpenAI `instructions`, Anthropic `system`).
    system: str | None = None
    image_png: bytes | None = field(default=None, repr=False)
    # Offer the provider's hosted Python sandbox, which the model may call repeatedly.
    code_tool: bool = False
    max_tool_calls: int = 8
    # Settle a reply that ran out of output tokens, or ended without text, at its
    # reported usage and return it instead of blocking the campaign. For requests
    # where an unfinished reply is an outcome the experiment scores.
    allow_unfinished: bool = False
    # Replaces the provider client's request timeout. OpenAI only. A timeout leaves
    # the charge unknown and blocks the campaign, so slow requests need a long one.
    timeout_seconds: float | None = None


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int = 0
    cache_write_input_tokens: int = 0

    @property
    def total_input_tokens(self) -> int:
        return self.input_tokens + self.cached_input_tokens + self.cache_write_input_tokens


@dataclass(frozen=True)
class GenerationResponse:
    text: str
    model: str
    usage: TokenUsage | None
    response_id: str | None
    status: str
    stop_reason: str | None
    raw: dict[str, Any]
    operational_error: str | None = None
