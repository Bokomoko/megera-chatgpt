"""Lambda handler principal para Alexa Skill Megera.

Fluxo:
1. Recebe evento JSON do Alexa Skills Kit (IntentRequest ou LaunchRequest)
2. Extrai prompt do usuário se Intent PromptIntent
3. Chama OpenAI (stub por enquanto) e retorna resposta simplificada

Este arquivo implementa uma versão mínima focada no formato de resposta Alexa.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict

try:
    from openai_client import OpenAIChatClient
except Exception:  # noqa: BLE001
    OpenAIChatClient = None  # type: ignore

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(os.getenv("LOG_LEVEL", "INFO"))

_OPENAI_CLIENT = None


def _get_client():
    global _OPENAI_CLIENT  # noqa: PLW0603
    if _OPENAI_CLIENT is None and OpenAIChatClient is not None:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                _OPENAI_CLIENT = OpenAIChatClient(api_key=api_key)
            except Exception as exc:  # noqa: BLE001
                LOGGER.warning("Falha inicializando cliente OpenAI: %s", exc)
    return _OPENAI_CLIENT


def call_openai(prompt: str) -> str:
    client = _get_client()
    if client is None:
        return f"[Simulado] {prompt[:200]}"
    try:
        return client.chat(prompt)
    except Exception as exc:  # noqa: BLE001
        LOGGER.error("Erro na chamada OpenAI: %s", exc)
        return f"Não consegui obter resposta agora. (motivo: {exc.__class__.__name__})"


def build_speech_response(text: str, should_end_session: bool = True) -> Dict[str, Any]:
    return {
        "version": "1.0",
        "response": {
            "outputSpeech": {"type": "PlainText", "text": text[:8000]},
            "shouldEndSession": should_end_session,
        },
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:  # noqa: D401
    LOGGER.debug("Evento recebido: %s", json.dumps(event)[:2000])

    request = event.get("request", {})
    request_type = request.get("type")

    if request_type == "LaunchRequest":
        return build_speech_response(
            "Megera pronta. Diga seu pedido após dizer Megera."
        )

    if request_type == "IntentRequest":
        intent = request.get("intent", {})
        intent_name = intent.get("name")
        if intent_name == "PromptIntent":
            slots = intent.get("slots", {})
            user_slot = slots.get("userPrompt", {})
            user_prompt = user_slot.get("value")
            if not user_prompt:
                return build_speech_response(
                    "Não entendi. Repita seu pedido.", should_end_session=False
                )
            answer = call_openai(user_prompt)
            return build_speech_response(answer)
        elif intent_name in {"AMAZON.HelpIntent"}:
            return build_speech_response(
                "Diga: Megera e depois o que você deseja saber.",
                should_end_session=False,
            )
        elif intent_name in {"AMAZON.CancelIntent", "AMAZON.StopIntent"}:
            return build_speech_response("Até mais!")
        else:
            return build_speech_response(
                "Não reconheço esse pedido.", should_end_session=False
            )

    return build_speech_response("Requisição não suportada.")
