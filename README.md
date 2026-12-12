<div align="center">

<img src="docs/img/robo-ouvindo.png" alt="Robô 3D do Jarvis" width="220">

# J A R V I S

**Um assistente de voz para o seu PC, com um robô 3D que você pode girar.**
Fala com você, entende o que você diz, conversa com a IA da Anthropic e cuida da sua rotina, com você sempre no controle.

`Python 3.12` · `PySide6 / Qt Quick 3D` · `Windows` · `Voz local (Whisper + Kokoro)`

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

## Instalador para Windows

O repositório inclui os scripts para gerar um instalador (`packaging\build.cmd`: PyInstaller + Inno Setup, em português). Os instaladores prontos não ficam no Git; veja `packaging/LEIA-ME.md`.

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
