#!/usr/bin/env python3
"""CLI simples para testar o cliente OpenAI.

Uso:
    export OPENAI_API_KEY=sk-...
    python scripts/chat_cli.py

Digite seu prompt e pressione Enter. Para sair, CTRL+C ou linha vazia.
"""

from __future__ import annotations

import os
import sys

# Permitir execução sem instalação como pacote
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from openai_client import OpenAIChatClient  # noqa: E402


def main() -> int:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("[ERRO] Defina a variável de ambiente OPENAI_API_KEY antes de executar.")
        return 1

    client = OpenAIChatClient(api_key=api_key)
    print("Megera Chat CLI - digite seu prompt (linha vazia para sair)\n")
    try:
        while True:
            prompt = input("Você: ").strip()
            if not prompt:
                print("Saindo.")
                break
            try:
                resposta = client.chat(prompt)
                print("Megera:\n" + resposta + "\n")
            except Exception as exc:  # noqa: BLE001
                print(f"[ERRO] {exc}")
    except KeyboardInterrupt:
        print("\nInterrompido.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
