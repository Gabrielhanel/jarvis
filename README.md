<div align="center">

<img src="docs/img/robo-ouvindo.png" alt="Robô 3D do Jarvis" width="220">

# J A R V I S

**Um assistente de voz para o seu PC, com um robô 3D que você pode girar.**
Fala com você, entende o que você diz, conversa com a IA da Anthropic e cuida da sua rotina, com você sempre no controle.

`Python 3.12` · `PySide6 / Qt Quick 3D` · `Windows` · `Voz local (Whisper + Kokoro)`

[![Baixar para Windows](https://img.shields.io/badge/%E2%AC%87%20Baixar%20para%20Windows-Jarvis--Setup.exe-2ea44f?style=for-the-badge)](https://github.com/Gabrielhanel/jarvis/releases/latest)
[![Última versão](https://img.shields.io/github/v/release/Gabrielhanel/jarvis?label=vers%C3%A3o&style=for-the-badge)](https://github.com/Gabrielhanel/jarvis/releases/latest)

</div>

---

## O que ele faz

- 🤖 **Robô 3D interativo**: gire, aproxime e veja o robô reagir ao que o Jarvis está fazendo (ouvindo, pensando, falando).
- 🎙️ **Fala natural**: diga *"Ei Jarvis…"*. O reconhecimento e a voz rodam **no seu computador**; só o texto da conversa vai à IA.
- 🧠 **Conversa com IA** (Anthropic) com memória e histórico de conversas.
- 🗓️ **Resumo da manhã**: agenda, e-mails, notícias e clima (integrações somente de leitura).
- 🛡️ **Você no controle**: a IA só conversa. Abrir ou fechar programas exige a sua confirmação, e há um botão de mudo para o microfone.
- 🖥️ **Três jeitos de usar**: robô com chat ao lado, tela cheia imersiva ou um mini flutuante.

## Como ele é

<p align="center"><img src="docs/img/layouts.png" alt="Layouts do Jarvis: padrão, imersivo, mini e paleta de comandos" width="820"></p>

<p align="center"><img src="docs/img/robo-imersivo.png" alt="Modo imersivo: só o robô" width="620"></p>

## Começando

Você precisa do **Windows**, do **Python 3.12** e de uma chave da API da Anthropic.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # abra o .env e coloque sua chave em ANTHROPIC_API_KEY
python main.py
```

A chave também pode ser salva dentro do app, em **⚙ Configurações**, e fica protegida pelo Windows.

**Voz (opcional, baixada uma única vez):**

```powershell
python scripts/download_model.py        # reconhecimento de fala (Whisper, ~1,5 GB)
python scripts/download_tts_model.py    # voz do Jarvis (Kokoro, ~310 MB)
```

Sem os modelos o Jarvis abre normalmente: você conversa digitando e o app avisa como instalar a voz.

## Atalhos

| Tecla | O que faz |
|---|---|
| `Ctrl+1` / `Ctrl+2` / `Ctrl+3` | Layout padrão · imersivo (tela cheia) · mini flutuante |
| `F11` | Tela cheia (`Esc` sai) |
| `Ctrl+K` | Paleta de comandos |
| `Ctrl+Alt+M` | Silenciar ou religar o microfone |
| `Ctrl+Alt+J` | Chamar o Jarvis de qualquer lugar |
| `Esc` | Interrompe a fala |

Também dá para falar: *"Jarvis, pare"*, *"Jarvis, silêncio"*.

## Privacidade e segurança

- O áudio é processado localmente e **não é gravado**.
- As mensagens de texto enviadas à IA **saem do computador**.
- `.env`, banco de dados, configurações e modelos **nunca vão para o Git** (estão no `.gitignore`).
- O app instalado começa no modo **LOCAL**; trocar para outro modo é decisão sua.

## Instalar sem Python (instalador)

1. Baixe o `Jarvis-Setup.exe` na [última Release](https://github.com/Gabrielhanel/jarvis/releases/latest) (junto vem o `Jarvis-Setup.exe.sha256`, para conferir o arquivo) e rode. Não precisa de administrador.
   Para conferir: `certutil -hashfile Jarvis-Setup.exe SHA256` e compare com o conteúdo do `.sha256`.
2. O Windows pode avisar (SmartScreen), porque o instalador ainda não tem assinatura digital: **Mais informações → Executar assim mesmo**.
3. Abra o Jarvis. Na primeira vez ele começa no modo **LOCAL**; coloque a sua chave da Anthropic em **⚙ Configurações** para conversar com a IA.

**E a voz?** Os modelos de voz são grandes (~1,8 GB) e **não vêm no instalador**. Sem eles o Jarvis funciona digitando, e o app mostra um aviso com dois botões:

- **Escolher pasta dos modelos**: aponta para uma pasta que você já tem (nada é copiado);
- **Copiar para a pasta do Jarvis**: copia os modelos para `%APPDATA%\Jarvis\models`.

Se ainda não tem os modelos, baixe uma vez (o instalador nunca baixa nada sozinho):

| Modelo | Onde baixar | Pasta de destino |
|---|---|---|
| Reconhecimento de fala (Whisper medium, ~1,5 GB) | [Systran/faster-whisper-medium](https://huggingface.co/Systran/faster-whisper-medium) (todos os arquivos) | `models\faster-whisper-medium\` |
| Voz do Jarvis (Kokoro, ~310 MB) | [kokoro-v1.0.onnx e voices-v1.0.bin](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) | `models\kokoro\` |

Quem tem o Python pode usar os scripts `scripts/download_model.py` e `scripts/download_tts_model.py`, que fazem isso sozinhos. Para atualizar o Jarvis, rode o instalador novo por cima: seus dados, chave e modelos são mantidos (o desinstalador também não os apaga).

Para gerar o instalador você mesmo: `packaging\build.cmd` (veja `packaging/LEIA-ME.md`).

## Documentação

| | |
|---|---|
| [`docs/TECNICO.md`](docs/TECNICO.md) | Arquitetura, estrutura de pastas, voz, IA, memória, integrações e configurações em detalhe |
| [`docs/ESTADO_E_ROADMAP.md`](docs/ESTADO_E_ROADMAP.md) | O que está pronto e o que vem a seguir |
| [`docs/DECISOES_E_RISCOS.md`](docs/DECISOES_E_RISCOS.md) | Decisões de projeto e riscos conhecidos |
| [`docs/TESTES_E_EVIDENCIAS.md`](docs/TESTES_E_EVIDENCIAS.md) | Testes automatizados e evidências |
| [`packaging/LEIA-ME.md`](packaging/LEIA-ME.md) | Como gerar e distribuir o instalador |

## Estado do projeto

Em desenvolvimento ativo. Os testes automatizados (`python -m unittest discover -s tests`) usam áudio sintético e serviços simulados, então **microfone, caixa de som, IA com chave real e as integrações reais ainda dependem de validação no uso do dia a dia**. O detalhe de cada item está em `docs/`.

## Licença

Licença MIT. Veja o arquivo [LICENSE](LICENSE).
