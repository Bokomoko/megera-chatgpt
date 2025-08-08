"""Cliente OpenAI autônomo para uso em Lambda e scripts locais.

Abstrai criação de cliente e chamada de chat completion.

Uso básico:
    from openai_client import OpenAIChatClient
    client = OpenAIChatClient(api_key="sk-...", model="gpt-5-chat")
    resposta = client.chat("Explique buracos negros em 3 linhas")

A implementação tenta carregar a chave de API na seguinte ordem:
1. Parâmetro explícito api_key no construtor
2. Variável de ambiente OPENAI_API_KEY
3. Lança ValueError se não encontrar

Ao integrar com AWS Secrets Manager, faça o fetch antes e injete no construtor.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

try:
    import openai  # type: ignore
except ImportError as exc:  # pragma: no cover - biblioteca externa
    raise ImportError(
        "Biblioteca 'openai' não instalada. Adicione ao requirements.txt"  # noqa: EM101
    ) from exc


@dataclass
class OpenAIChatClient:
    api_key: Optional[str] = None
    model: str = "gpt-5-chat"
    temperature: float = 0.7
    max_tokens: int = 400
    timeout: int = 15  # segundos
    default_system: Optional[str] = None
    _client_initialized: bool = field(init=False, default=False)

    def __post_init__(self) -> None:
        if not self.api_key:
            self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Chave de API não fornecida (param api_key ou env OPENAI_API_KEY)."
            )
        # SDK openai moderno (>=1.0) pode usar openai.OpenAI() - ajustar conforme versão real
        openai.api_key = self.api_key
        self._client_initialized = True

    def chat(self, prompt: str, messages: Optional[List[Dict[str, str]]] = None) -> str:
        if not self._client_initialized:  # pragma: no cover - sanidade
            raise RuntimeError("Cliente não inicializado corretamente")
        start = time.perf_counter()

        full_messages: List[Dict[str, str]] = []
        if self.default_system:
            full_messages.append({"role": "system", "content": self.default_system})
        if messages:
            full_messages.extend(messages)
        full_messages.append({"role": "user", "content": prompt})

        # Nota: API pode mudar — ajuste para a versão oficial
        completion = openai.chat.completions.create(
            model=self.model,
            messages=full_messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        elapsed = (time.perf_counter() - start) * 1000
        choice = completion.choices[0]
        content = choice.message.content.strip()
        # Poderíamos logar latência externamente; aqui retornamos simples
        return content + f"\n\n[latência: {elapsed:.0f} ms]"


__all__ = ["OpenAIChatClient"]
