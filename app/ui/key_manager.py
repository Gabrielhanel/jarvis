"""Ponte entre o campo de chave das Configurações e a Config. Nunca devolve nem registra o valor da chave."""
from __future__ import annotations

from app.core import secret_store


class KeyManager:
    def __init__(self, config) -> None:
        self._config = config

    def source(self) -> str:
        return self._config.api_key_source

    def save(self, text: str) -> str:
        """Devolve '' se salvou, ou a mensagem de erro (sem o valor da chave)."""
        try:
            self._config.save_api_key(text)
        except secret_store.SecretError as exc:
            return str(exc)
        except OSError:
            return "Não consegui gravar a chave na pasta de dados do Jarvis."
        return ""

    def clear(self) -> None:
        self._config.clear_api_key()
