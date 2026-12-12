"""Fase 3: mudo, "Jarvis, pare", microfone escolhido e 3D. Áudio sintético e STT falso: não substitui o teste com voz real."""
import unittest
from unittest import mock

import numpy as np

from tests.test_voice import CFG, E, S, FakeAudio, Harness, silence, speech  # também configura QT_QPA_PLATFORM e o sys.path

from app.core.config import VoiceConfig
from app.services import audio_service
from app.services.audio_service import AudioService, InputDevice, MicrophoneUnavailable
from app.services.voice_service import VoiceService
from app.services.wakeword_service import WakeWordService


def utterance(sec=1.0):
    return np.concatenate([silence(0.6), speech(sec), silence(1.2)])


class TestStopPhrase(unittest.TestCase):
    wake = WakeWordService(lambda a: "", CFG)

    def test_accepts_the_command(self):
        for text in ("Jarvis, pare.", "Ei Jarvis, pare!", "jarvis para", "Ok Jarvis, parar."):
            self.assertTrue(self.wake.is_stop(text), text)

    def test_ignores_other_phrases(self):
        for text in ("pare", "Jarvis, para de tocar a música", "o Jarvis para de funcionar", "Jarvis, abra o Spotify", "eu disse Jarvis pare"):
            self.assertFalse(self.wake.is_stop(text), text)

    def test_while_speaking_the_pair_may_be_mixed_with_other_words(self):
        self.assertTrue(self.wake.is_stop("a previsão de hoje Jarvis pare", loose=True))
        self.assertFalse(self.wake.is_stop("a previsão de hoje é de chuva, pare", loose=True))


class TestStopByVoice(unittest.TestCase):
    def run_speaking(self, texts, cfg=CFG):
        h = Harness(texts=texts, cfg=cfg).start()
        self.addCleanup(h.stop)
        self.assertTrue(h.wait(lambda: h.pipeline.state is S.WAITING_WAKEWORD))
        h.pipeline.suspend()
        time_to_pause = h.wait(lambda: h.pipeline._paused)
        self.assertTrue(time_to_pause)
        h.audio.feed(utterance())
        h.settle()
        return h

    def test_stop_is_heard_while_jarvis_speaks(self):
        h = self.run_speaking(["Jarvis, pare."])
        self.assertEqual(h.count(E.STOP_REQUESTED), 1)
        self.assertEqual(h.texts(), [])

    def test_nothing_else_heard_while_speaking_becomes_a_request(self):
        h = self.run_speaking(["Ei Jarvis, abra o Spotify"])
        self.assertEqual(h.count(E.STOP_REQUESTED), 0)
        self.assertEqual(h.count(E.WAKE_WORD_DETECTED), 0)
        self.assertEqual(h.texts(), [])

    def test_can_be_turned_off(self):
        h = self.run_speaking(["Jarvis, pare."], cfg=VoiceConfig(retry_s=0.1, stall_timeout_s=60.0, barge_in=False))
        self.assertEqual(h.stt.calls, 0)

    def test_stop_without_speech_is_not_sent_to_the_assistant(self):
        h = Harness(utterance(), texts=["Jarvis, pare."]).start()
        self.addCleanup(h.stop)
        h.settle()
        self.assertEqual((h.count(E.STOP_REQUESTED), h.count(E.WAKE_WORD_DETECTED), h.texts()), (1, 0, []))


class TestMute(unittest.TestCase):
    def test_mute_closes_the_microphone_and_unmute_reopens_it(self):
        h = Harness(texts=["Ei Jarvis"]).start()
        self.addCleanup(h.stop)
        self.assertTrue(h.wait(lambda: h.pipeline.state is S.WAITING_WAKEWORD))
        h.pipeline.set_muted(True)
        self.assertTrue(h.audio.discard)  # descarta já, antes de a thread de voz fechar o stream
        self.assertTrue(h.wait(lambda: not h.audio.active and h.pipeline.state is S.IDLE))
        h.audio.feed(utterance())
        h.pipeline.trigger_manual()
        h.wait(lambda: False, 0.5)
        self.assertEqual((h.stt.calls, h.count(E.WAKE_WORD_DETECTED), h.pipeline.state), (0, 0, S.IDLE))
        h.audio._frames.clear()
        h.pipeline.set_muted(False)
        self.assertTrue(h.wait(lambda: h.audio.active and h.pipeline.state is S.WAITING_WAKEWORD))
        h.audio.feed(utterance())
        self.assertTrue(h.wait(lambda: h.count(E.WAKE_WORD_DETECTED) == 1))

    def test_starting_muted_never_opens_the_microphone(self):
        h = Harness(texts=[])
        h.pipeline.set_muted(True)
        h.start()
        self.addCleanup(h.stop)
        self.assertTrue(h.wait(lambda: h.has(E.MODEL_READY)))
        h.wait(lambda: False, 0.3)
        self.assertEqual((h.audio.starts, h.has(E.MICROPHONE_STARTED)), (0, False))

    def test_service_is_the_single_source_of_the_state(self):
        voice, seen = VoiceService(CFG), []
        voice.muted_changed.connect(seen.append)
        voice.toggle_mute()
        voice.set_muted(True)
        voice.toggle_mute()
        self.assertEqual((seen, voice.muted), ([True, False], False))


DEVICES = [InputDevice(0, "Microfone do notebook", 48000.0, True), InputDevice(1, "Headset (HAYLOU S30)", 16000.0, False)]


class TestMicrophoneChoice(unittest.TestCase):
    def test_chosen_headset_is_found_by_name_even_with_another_index(self):
        svc = AudioService(VoiceConfig(device="HAYLOU"))
        self.assertEqual(svc._pick(DEVICES).index, 1)
        self.assertEqual(svc._pick([InputDevice(7, "Headset (HAYLOU S30)", 16000.0, False)]).index, 7)

    def test_missing_chosen_headset_does_not_fall_back_to_the_laptop(self):
        with self.assertRaises(MicrophoneUnavailable):
            AudioService(VoiceConfig(device="HAYLOU"))._pick(DEVICES[:1])

    def test_system_default_is_pinned_after_first_use(self):
        headset_default = [InputDevice(1, "Headset (HAYLOU S30)", 16000.0, True)]
        svc = AudioService(VoiceConfig(device=""))
        fake = mock.MagicMock()
        fake.PortAudioError = OSError
        with mock.patch.object(audio_service, "_portaudio", return_value=fake), \
                mock.patch.object(audio_service, "list_input_devices", return_value=headset_default):
            svc.start()
            svc.stop()
        with self.assertRaises(MicrophoneUnavailable):
            svc._pick(DEVICES[:1])  # o notebook virou o "padrão": não é usado calado


class TestDeviceLabel(unittest.TestCase):
    def test_driver_noise_is_removed(self):
        from app.ui.settings_dialog import device_label
        raw = "Headset (@System32\\drivers\\bthhfenum.sys,#2;%1 Hands-Free%0\n;(HAYLOU S30))"
        self.assertEqual(device_label(raw), "Headset (HAYLOU S30)")
        self.assertEqual(device_label("Microfone (Realtek)"), "Microfone (Realtek)")


if __name__ == "__main__":
    unittest.main()
