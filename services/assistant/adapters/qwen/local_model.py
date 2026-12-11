"""Optional lazy adapter for local Qwen3 fact selection."""

import json
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError
from threading import Lock
from typing import Any


class QwenLocalModel:
    """Load a cached Qwen3 model only on first eligible question.

    Transformers and model weights are optional and are never downloaded by
    this adapter. A missing local model raises an error handled by the analyser.
    """

    def __init__(
        self,
        model_name: str = "Qwen/Qwen3-0.6B",
        max_new_tokens: int = 64,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.model_name = model_name
        self.max_new_tokens = max_new_tokens
        self.timeout_seconds = timeout_seconds
        self._model: Any | None = None
        self._tokenizer: Any | None = None
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._inference_lock = Lock()
        self._inflight: Future[str] | None = None

    def select_fact_ids(self, question: str, snapshot: dict[str, Any]) -> str:
        """Generate one constrained JSON fact selection from local weights.

        Args:
            question: Sanitized text from the question guardrail.
            snapshot: Sanitized prepared evidence only.

        Returns:
            Model output text, which the analyser validates before use.

        Raises:
            TimeoutError: If local loading or generation exceeds the time bound.
            RuntimeError: If Transformers is unavailable or weights are uncached.
        """
        with self._inference_lock:
            if self._inflight is not None and not self._inflight.done():
                raise TimeoutError("local Qwen inference already in flight")
            future = self._executor.submit(self._generate, question, snapshot)
            self._inflight = future
        try:
            return future.result(timeout=self.timeout_seconds)
        except TimeoutError as error:
            raise TimeoutError("local Qwen inference timed out") from error

    def _generate(self, question: str, snapshot: dict[str, Any]) -> str:
        """Load local weights and generate one short JSON response."""
        self._load()
        messages = [
            {
                "role": "system",
                "content": (
                    "Selecione apenas IDs de fatos do snapshot que respondem à "
                    "pergunta sobre a entrega em andamento. Responda somente "
                    'com JSON: {"fact_ids": ["id"]}, ou {"fact_ids": []} se '
                    "o snapshot não contiver a resposta."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Pergunta: {question}\nSnapshot: "
                    f"{json.dumps(snapshot, ensure_ascii=False)}"
                ),
            },
        ]
        encoded = self._tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            enable_thinking=False,
            return_dict=True,
            return_tensors="pt",
        )
        generated = self._model.generate(
            **encoded,
            max_new_tokens=self.max_new_tokens,
            do_sample=False,
        )
        new_tokens = generated[0][encoded["input_ids"].shape[-1] :]
        return self._tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    def _load(self) -> None:
        """Initialize Transformers from cache without network access."""
        if self._model is not None:
            return
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as error:
            raise RuntimeError("Transformers is not installed") from error
        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            local_files_only=True,
        )
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            local_files_only=True,
        )
