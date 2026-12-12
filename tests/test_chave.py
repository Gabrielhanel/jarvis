"""Campo da chave de API: formato, DPAPI, prioridade, remoção, nada em texto claro. Usa chaves FALSAS; nenhuma chamada de rede."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.test_voice import CFG  # noqa: F401  (define QT_QPA_PLATFORM e o sys.path)

from PySide6.QtWidgets import QApplication

from app.core import secret_store
from app.core.config import Config
from app.ui.key_manager import KeyManager

app = QApplication.instance() or QApplication([])
FAKE = "sk-ant-" + "teste" * 8  # falsa, montada em tempo de execução


class TestFormat(unittest.TestCase):
    def test_accepts_clean_and_quoted_keys(self):
        self.assertEqual(secret_store.validate_format(f'  "{FAKE}" '), FAKE)

    def test_rejects_bad_formats_without_echoing_the_value(self):
        for bad in ("", "abc", "sk-ant-curta", "sk-ant-" + "a b" * 15, "sk-xxx" + "a" * 40):
            with self.assertRaises(secret_store.SecretError) as cm:
                secret_store.validate_format(bad)
            self.assertNotIn(bad.strip() or "\0", str(cm.exception))


@unittest.skipUnless(sys.platform == "win32", "DPAPI só no Windows")
class TestStore(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.dir = Path(self._dir.name)
        self.cfg = Config(data_dir=self.dir, env_file=self.dir / ".env")
        patch = mock.patch.dict(os.environ, {}, clear=False)
        patch.start()
        os.environ.pop("ANTHROPIC_API_KEY", None)
        self.addCleanup(patch.stop)

    def test_saved_key_is_not_plain_text_anywhere(self):
        self.cfg.save_api_key(FAKE)
        self.assertEqual(self.cfg.api_key, FAKE)
        for p in self.dir.rglob("*"):
            if p.is_file():
                self.assertNotIn(FAKE.encode(), p.read_bytes(), p.name)
                self.assertNotIn(b"teste" * 8, p.read_bytes(), p.name)
        self.cfg.save()
        self.assertNotIn(FAKE, (self.dir / "settings.json").read_text(encoding="utf-8"))

    def test_priority_app_then_environment_then_env_file(self):
        (self.dir / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-" + "env" * 12, encoding="utf-8")
        self.assertEqual(self.cfg.api_key_source, "ambiente")
        self.cfg.save_api_key(FAKE)
        self.assertEqual((self.cfg.api_key, self.cfg.api_key_source), (FAKE, "app"))
        self.cfg.clear_api_key()
        self.assertTrue(self.cfg.api_key.startswith("sk-ant-env"))
        self.assertEqual(self.cfg.api_key_source, "ambiente")

    def test_remove_then_nothing_left(self):
        self.cfg.save_api_key(FAKE)
        self.assertTrue(self.cfg.clear_api_key())
        self.assertFalse(self.cfg.clear_api_key())
        self.assertEqual((self.cfg.api_key, self.cfg.api_key_source), (None, ""))

    def test_corrupted_file_falls_back_instead_of_crashing(self):
        self.cfg.key_path.write_bytes("isto não é um blob válido".encode("utf-8"))
        self.assertIsNone(self.cfg.api_key)

    def test_manager_returns_messages_without_the_value(self):
        km = KeyManager(self.cfg)
        error = km.save("sk-ant-curta")
        self.assertTrue(error and "sk-ant-curta" not in error)
        self.assertEqual(km.save(FAKE), "")
        self.assertEqual(km.source(), "app")
        km.clear()
        self.assertEqual(km.source(), "")

    def test_dialog_field_is_masked_toggles_saves_and_removes(self):
        from app.services.settings_service import SettingsService
        from app.ui.settings_dialog import SettingsDialog
        from PySide6.QtWidgets import QLineEdit
        settings = SettingsService(self.cfg)
        dlg = SettingsDialog(settings, None, ai_configured=lambda: bool(self.cfg.api_key), key_manager=KeyManager(self.cfg))
        self.assertEqual(dlg.key_edit.echoMode(), QLineEdit.EchoMode.Password)
        dlg.key_show.click()
        self.assertEqual(dlg.key_edit.echoMode(), QLineEdit.EchoMode.Normal)
        dlg.key_show.click()
        self.assertEqual(dlg.key_edit.echoMode(), QLineEdit.EchoMode.Password)
        self.assertFalse(dlg.key_remove.isEnabled())
        dlg.key_edit.setText("lixo")
        dlg.key_save.click()
        self.assertEqual(self.cfg.api_key_source, "")
        self.assertNotIn("lixo", dlg.key_status.text())
        dlg.key_edit.setText(FAKE)
        dlg.key_save.click()
        self.assertEqual((self.cfg.api_key, dlg.key_edit.text()), (FAKE, ""))  # o campo é limpo depois de salvar
        self.assertNotIn(FAKE, dlg.key_status.text())
        self.assertTrue(dlg.key_remove.isEnabled())
        dlg.key_remove.click()
        self.assertIsNone(self.cfg.api_key)


if __name__ == "__main__":
    unittest.main()
