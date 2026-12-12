# Jarvis — documentação técnica

> Voltar ao [README](../README.md). Este documento reúne os detalhes técnicos (estrutura, voz, IA, memória, integrações, configurações).

Migração incremental do Jarvis (HTML/JS + `server.js`) para uma aplicação desktop
em **Python 3.12+ · PySide6 · SQLite**. Foco principal: Windows.

> Interface nativa, entrada de voz local (`microfone → VAD → wake word → STT`), saída de voz local (TTS), conversa com a IA
> da Anthropic, memória, ações autorizadas e integrações somente leitura. Texto digitado e voz usam o mesmo fluxo de mensagens.
> A IA só conversa: não executa ações no computador. **As mensagens enviadas à IA saem do computador.**

**O que ainda não foi comprovado em uso real.** Os testes automatizados usam áudio sintético e serviços simulados. Microfone e
caixa de som, a wake word com voz de verdade, a IA com chave real, agenda/e-mail/notícias/clima reais e o atalho/abrir/fechar
no Windows **não foram validados**. Os roteiros e o estado de cada item estão nesta pasta (`docs/`).

## Executar no Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Se o PowerShell bloquear o `Activate.ps1`, libere só a janela atual (não muda o sistema):
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. No CMD, use `.venv\Scripts\activate.bat`.

## Estrutura

```
main.py                          ponto de entrada (só monta as peças)
app/core/config.py               caminhos, preferências (gravação atômica), segredos e VoiceConfig
app/core/logging_setup.py        log em arquivo com rotação e filtro de privacidade
app/database/database.py         SQLite em data/jarvis.db: conexão por operação, migrações atômicas, fechamento seguro
app/database/repositories.py     todo o SQL (parametrizado): conversas, mensagens, memórias
app/services/history_service.py  histórico persistente e conversa ativa
app/services/memory_service.py   memória permanente: CRUD local, busca, seleção para a IA, bloco delimitado
app/core/actions.py              tipos, lista de permissões (padrões + data/actions.json) e validações puras de caminho/URL
app/core/action_intents.py       interpreta "abra/feche/pesquise..." e respostas de confirmação (sem executar nada)
app/services/action_service.py   executor: resolve, confirma, REVALIDA e executa só destinos autorizados
app/services/confirmation.py     confirmações pendentes: uma por vez, ID único, prazo, uso único
app/services/system_backend.py   único ponto que toca o sistema (sem shell; fechar é sempre pedido normal)
app/ui/components/confirmation_bar.py  barra Confirmar/Cancelar com contagem regressiva
app/integrations/                agenda (ICS), Gmail (IMAP somente leitura), notícias (RSS), clima (Open-Meteo), resumo, cofre, cache
app/core/integration_intents.py  reconhece as consultas (agenda, e-mails, notícias, clima, "bom dia")
app/services/integration_service.py  atualização automática e threads de trabalho (a interface nunca espera a rede)
app/ui/integrations_panel.py     painéis Agenda, E-mails, Notícias, Tempo e Configurações
app/services/audio_service.py    microfone: listar, escolher, abrir stream, frames, erros
app/services/vad_service.py      há fala ou não? início, silêncio e fim da fala
app/services/wakeword_service.py "Ei Jarvis" (troque a classe sem tocar no resto)
app/services/stt_service.py      áudio -> texto pt-BR (faster-whisper local, modelo carregado uma vez)
app/services/voice_service.py    máquina de estados (VoicePipeline) + QThread (VoiceService)
app/services/tts_service.py      texto -> fala (Kokoro/ONNX): normalização, fila, interrupção, estados
app/services/audio_output.py    saída de áudio em streaming (sounddevice), com abort imediato
app/services/ai_service.py       cliente da Anthropic: monta a chamada, extrai texto/tokens, traduz erros
app/services/assistant_service.py entrada única de mensagens: IDs, fila serial, rota local ou IA, retry explícito
app/services/voice_debug.py      diagnóstico do STT (desligado por padrão; nunca grava áudio sem opt-in)
app/core/capabilities.py         o que o Jarvis REALMENTE consegue fazer agora (fonte única da verdade)
app/core/intents.py              roteador local conservador (ações/serviços ainda inexistentes)
app/core/conversation.py         contexto temporário com orçamento de tokens
app/ui/                          main_window, components/, styles/, states, voice_bridge, speech_bridge, assistant_bridge
scripts/download_model.py        baixa o modelo de entrada de voz (Whisper; manual, uma vez)
scripts/download_tts_model.py    baixa o modelo de saída de voz (Kokoro; manual, uma vez)
scripts/diagnose_audio.py        diagnóstico do microfone (nível, ruído, clipping, taxa, VAD)
scripts/stt_benchmark.py         benchmark do STT com as frases de referência (microfone ou arquivos .wav)
scripts/comparar_stt.py          compara modelos já instalados: tempo, erro, memória (não baixa nada)
scripts/avaliar_wake.py          taxa de ativação e falsos positivos da wake word sobre arquivos .wav
scripts/sessao_longa.py          sessão prolongada do app em cópia isolada (sem rede, voz nem chave)
tests/test_voice.py              testes da entrada de voz (áudio sintético, microfone/STT falsos)
tests/test_tts.py                testes do TTS, da saída de áudio e da coordenação com o microfone
tests/test_assistant.py          testes da IA, do roteador, do contexto e da proteção contra duplicações
tests/test_persistence.py        testes da Etapa 6: migrações, histórico, memória, concorrência, falhas de banco
tests/test_actions.py            testes da Etapa 7: permissões, validação, confirmação, backend (mocks), pipeline e interface
tests/test_stage10.py            testes da Etapa 10: modos visuais, hibernação (relógio simulado), WAKING, timers e seleção do avatar
tests/test_stage9.py             testes da Etapa 9: conversas, isolamento, modos, configurações, atalho, rotinas, métricas e telas
tests/test_integrations.py       testes da Etapa 8: ICS, IMAP (servidor de teste), RSS, clima, resumo, cofre, pipeline e interface (offline)
tests/test_fase2.py              atalho, fala longa, settings.json, log, padrões de instalação, contraste e wake word
docs/                            estado/roadmap, decisões/riscos, testes/evidências
data/  assets/models/            dados locais e modelos (ignorados pelo Git)
```

## Interface

A UI só recebe eventos e emite sinais (`message_submitted`, `microphone_clicked`,
`settings_clicked`, `state_changed`). Serviços futuros usam `window.add_message(...)`,
`window.set_state("LISTENING")` e `window.set_status_message(...)`.

A tela mostra as 300 mensagens mais recentes; as anteriores continuam no histórico (banco).

## Voz (Etapa 3)

Instalação (uma vez):

```
sudo apt install libportaudio2          # só no Linux; no Windows o PortAudio já vem no pacote
pip install -r requirements.txt
python scripts/download_model.py        # medium (padrão, ~1,5 GB); aceita tiny | base | small. Usa internet
```

Depois disso a voz funciona **sem internet**. O Jarvis nunca baixa modelos sozinho; sem o modelo,
ele avisa "Modelo de reconhecimento de voz não encontrado" e continua usável por texto.

Uso: o orb fica em repouso esperando; diga **"Ei Jarvis"** e depois o comando (ou tudo numa frase:
"Ei Jarvis, abra o Spotify"). O orb muda para *Ouvindo*, vira *Processando* na transcrição e o texto
aparece na conversa. O botão **Microfone** é o modo de teste: escuta um comando sem a wake word
(clique de novo para cancelar). Parâmetros (sensibilidade, silêncio, timeouts, dispositivo, modelo)
ficam em `VoiceConfig` e podem ser sobrescritos em `data/settings.json`, na chave `listening`.

Padrão atual: modelo `medium` em `int8` na CPU. "Ei Jarvis" seguido do comando numa frase só pode durar até 12 s
(`wake_window_s`); depois de acordado, o comando segue o limite `max_utterance_s`. A wake word só vale no começo da frase
(podem vir antes apenas interjeições como "oi" ou "então"). Para ir mais rápido, o Whisper processa 15 s em vez dos 30 s originais (`stt_window_s`; 30 volta ao antigo). Numa CPU comum
o `medium` ainda leva cerca de 2 s por transcrição.

Estados: `IDLE`, `WAITING_WAKEWORD`, `LISTENING_COMMAND`, `TRANSCRIBING`, `ERROR`. Os eventos saem
como sinais do `VoiceService` (`wake_word_detected`, `speech_started`, `text_recognized`...).

**Wake word: limitação.** Não é um modelo acústico dedicado. Cada trecho curto de fala é transcrito
localmente e comparado com "ei/hey/a jarvis" (com tolerância a erros de transcrição). Por isso há
latência (precisa do fim da frase) e o STT roda a cada fala curta, inclusive conversas ao redor.
Soluções prontas como openWakeWord só trazem "hey jarvis" em inglês.

Testes: `python -m unittest discover -s tests -t .`

### Mudo, interrupção e microfone

- **● Mic ligado / ● Mic MUDO** (ao lado do campo de texto) ou **Ctrl+Alt+M** de qualquer lugar (configurável em ⚙ → Atalho
  global). Mudo fecha o microfone: sem wake word, sem comando, sem transcrição.
- **"Jarvis, pare"** durante uma fala interrompe e esvazia a fila de áudio. Leva cerca de 2 a 3 s; `Esc` e **Parar fala** são
  imediatos. Durante a fala o Jarvis não atende nenhum outro comando. Funciona melhor com headset; desligue em ⚙ → Voz.
- **Microfone:** escolha em ⚙ → Voz (vale ao reabrir). Se ele cair, o Jarvis avisa e não passa para outro sozinho.

## Voz do Jarvis (Etapa 4)

Mecanismo: **Kokoro-82M** (ONNX Runtime, CPU), via `kokoro-onnx`. Idioma pt-BR, vozes `pm_alex` (padrão) e
`pm_santa` (masculinas) e `pf_dora` (feminina). Funciona sem internet depois de instalado.

```
python scripts/download_tts_model.py        # fp32, ~310 MB (padrão). "int8" (~92 MB) ocupa menos
python main.py
```

Os arquivos ficam em `assets/models/kokoro/` (fora do Git). Sem eles o Jarvis abre normalmente e avisa
"Modelo de voz (TTS) não encontrado". Para usar o int8 ou outra pasta, ajuste `tts.model_path` e
`tts.voices_path` em `data/settings.json`. Outras opções (`voice`, `rate`, `volume`, `pause_ms`,
`output_device`, `stream_playback`...) estão em `TTSConfig`; `Config.save_tts(volume=0.7)` persiste.

- **Testar:** botão **Testar voz** (cabeçalho) fala uma frase fixa, sem IA. Ele vira **Parar fala**
  enquanto o Jarvis fala; `Esc` também interrompe.
- **Falas:** fila FIFO (até 8). `speak(texto, interrupt=True)` descarta a atual e a fila. `stop()` silencia
  na hora e aborta a síntese pendente. Textos longos são divididos em frases, sem cortar palavras.
- **Microfone:** quando o Jarvis começa a falar a captura da Etapa 3 é suspensa (o stream continua
  aberto), e volta 600 ms depois do fim, para o eco da sala não ser transcrito.
- **CPU lenta:** se houver pausas entre as frases, use `"stream_playback": false` em `tts` (sintetiza tudo
  antes de falar) ou o modelo int8.
- **Não há** botão de mudo nem interrupção por voz; para calar, use **Parar fala** ou `Esc`.

Licenças: modelo Kokoro Apache-2.0; `kokoro-onnx` MIT. O fonemizador embutido (`espeakng-loader`/espeak-ng e
`phonemizer`) é **GPL**: avalie isso antes de distribuir um .exe.

## IA (Etapa 5)

1. Crie `.env` a partir de `.env.example` e preencha `ANTHROPIC_API_KEY=...` (arquivo ignorado pelo Git; a chave nunca é gravada
   em `settings.json`, nem exibida, nem registrada em log). Sem chave o app abre e avisa; comandos locais e voz continuam.
2. `pip install -r requirements.txt` (agora inclui `anthropic` e `soxr`).
3. Modelo padrão: `claude-haiku-5-5` (o mais barato da documentação oficial). Troque em `data/settings.json`, chave `ai`
   (ex.: `{"ai": {"model": "claude-sonnet-5-5", "disable_thinking": false}}`). O app **não** troca de modelo sozinho.

Fluxo: texto digitado ou fala finalizada -> um ID de submissão -> roteador local (pedidos de ações/serviços ainda inexistentes são
respondidos sem chamar a IA) -> IA -> resposta na tela (+ voz). Cada chamada tem `max_retries=0`; falhas viram uma mensagem e um botão
**Tentar novamente** (explícito, limitado). Timeout é ambíguo: a API pode ter processado a solicitação.

Controle de tokens (`AIConfig`): `max_output_tokens` (400), `context_token_budget` (3000, ESTIMADO), `max_history_messages` (12),
`max_message_chars`. Os tokens exibidos na barra de status e no log (`[AI] ...`) são os REAIS devolvidos pela API; as estimativas locais
são identificadas como tal. Nada é enviado ao abrir o app, nem para transcrições parciais.

## Memória e histórico (Etapa 6)

Três camadas separadas: **histórico** (o que aconteceu, por conversa), **memória permanente** (o que você mandou guardar) e
**contexto da requisição** (histórico recente + só as memórias pertinentes, dentro do orçamento). Tudo em `data/jarvis.db`.

- **Histórico:** cada mensagem é gravada ao ser aceita (antes de qualquer chamada de rede) e a resposta ao ser produzida. Ao abrir, o app
  continua a conversa ativa e reconstrói o contexto só com trocas COMPLETAS. Restaurar não chama a IA. Uma mensagem que ficou sem
  resposta aparece como incompleta e **nunca é reenviada sozinha** (um timeout é ambíguo: a API pode ter processado e cobrado).
- **Estados da mensagem:** `pending`, `processing`, `done`, `failed`, `unconfirmed` (timeout/encerramento durante a chamada), `interrupted`.
- **Memória (comandos locais, sem IA):** "Lembre que ...", "Guarde que ...", "Anote para lembrar que ...", "O que você lembra sobre mim?",
  "Liste minhas memórias", "Pesquise minhas memórias sobre ...", "Altere a memória sobre X para Y", "Esqueça a memória sobre X".
  Só grava com pedido claro. Não guarda senhas, chaves nem tokens. Parecida com outra existente: pergunta antes de gravar
  ("Guarde também que ..." confirma). Alvo ambíguo em editar/apagar: lista as opções com `#código` e **não altera nada**.
- **Recuperação seletiva:** busca local por palavras (sem acento, sem palavras comuns). Só entram memórias pertinentes ao assunto, no máximo
  `memory.max_items` (4) e `memory.token_budget` (400 tokens estimados), dentro do `context_token_budget`. Preferências de comunicação
  ("respostas curtas") valem para qualquer resposta (limite `style_max`). Vão como bloco `<memorias>` rotulado como dados, não instruções.
- **Configuração:** chave `memory` em `data/settings.json` (campos de `MemoryConfig`).
- **Falhas:** se o banco não abrir ou falhar, o app continua, avisa na conversa e **não diz que algo foi salvo**.

A barra lateral e a alternância de conversas estão descritas na Etapa 9. Busca no histórico ainda não existe.

## Controle seguro do computador (Etapa 7)

O Jarvis só executa **ações previamente autorizadas**, pedidas por você (texto ou voz). A IA não executa, não sugere comandos e
não confirma nada: o texto que ela devolve nunca é interpretado como ação.

**O que funciona**

| Pedido (exemplos) | O que acontece |
|---|---|
| "Abra o Spotify" / "o navegador" / "o Chrome" / "o VS Code" | abre o destino cadastrado, se estiver instalado |
| "Abra a pasta Downloads" / "Documentos" | abre a pasta cadastrada (só dentro das raízes autorizadas) |
| "Abra o projeto jarvis" / "Abra meu projeto" | abre o projeto cadastrado (com o aplicativo indicado, se houver) |
| "Abra o site do GitHub" / "Abra https://exemplo.com" | abre no navegador padrão: só http/https validadas |
| "Pesquise Legião Urbana no Spotify" / "Procure a música X" | abre a **página de pesquisa** do Spotify (não toca nada) |
| "Feche o aplicativo Spotify" | pede **confirmação**; depois envia um pedido de fechamento NORMAL (nunca forçado) |

**Confirmação.** Fechar aplicativos sempre pergunta ("Você deseja fechar o aplicativo X? Verifique se há arquivos não salvos.") e
mostra a barra **Confirmar / Cancelar** com contagem regressiva (padrão 30 s). Cada confirmação tem ID único, vale uma vez e expira.
Uma ação nova ou outra conversa invalida a anterior. Também dá para dizer/digitar: texto: "sim", "confirmo", "cancelar"; por voz:
"confirmo" ou "pode fechar" ("sim" solto por voz não confirma, para não agir com ruído). Sem pendência, "sim" é só conversa.

**Sucesso significa "o sistema aceitou o pedido"**, não que a janela apareceu. Por isso as respostas dizem "Abrindo X.", e
"Pedi ao X para fechar. Se houver algo não salvo, ele deve perguntar.".

**Como autorizar mais destinos** (sem mexer no código): copie `data/actions.example.json` para `data/actions.json` e edite. O arquivo
é seu: a IA não o altera, e o Git o ignora. Chaves principais:

- `apps`: `label`, `aliases`, `exe` (candidatos; pode usar `%APPDATA%`, `~`), `args` (FIXOS), `uri` (ex.: `"spotify:"`),
  `closable`, `process` (Windows, ex.: `"Discord.exe"`), `wm_class` (Linux, para fechar).
- `folders`, `projects` (`path`, `app`), `sites` (`url`): cadastros por nome.
- `allowed_roots`: pastas e projetos precisam resolver para DENTRO destas raízes (padrão: sua pasta de usuário). Links simbólicos e `..` são resolvidos antes da checagem.
- `remove`: tira um destino padrão. `confirm`: ações que também pedem confirmação (fechar sempre pede). `confirmation_ttl_s`: 5 a 300.
- `"enabled": false` desliga o controle do computador. Entradas inválidas são ignoradas e listadas na conversa ao iniciar.

**Limitações conhecidas**

- Fechar: Windows usa `taskkill /IM <processo>` **sem** `/F`; Linux usa `wmctrl -x -c <classe>` (precisa do `wmctrl` e de X11). macOS e
  qualquer sistema sem essas ferramentas: "não consigo fechar com segurança". Não existe encerramento forçado no código.
- Não é possível provar que uma janela abriu ou fechou; o app informa só o que o sistema aceitou.
- Repetir o mesmo pedido em até 3 s é ignorado (evita duplicar por eco de voz).
- O resultado dos botões Confirmar/Cancelar aparece na tela e é falado, mas não vai para o histórico (não é uma troca de mensagens).
- Não há "tocar música", volume, desligar, terminal, mouse/teclado nem controle remoto.

## Agenda, e-mails, notícias, clima e Resumo da Manhã (Etapa 8)

Tudo é **somente leitura**, local e opcional: sem configuração, o Jarvis explica como configurar e o resto segue funcionando.
Abra **Painéis** (cabeçalho) para ver cada módulo e a aba **Configurações**; **☀ Resumo** gera o resumo na hora.

**Comandos (texto ou voz)**
- Agenda: "Quais são meus compromissos de hoje?", "O que tenho na agenda amanhã?", "Mostra minha agenda da semana."
- E-mails: "Verifica meus e-mails.", "Quais e-mails precisam da minha atenção?", "Mostra os e-mails informativos."
- Notícias: "Quais são as notícias de tecnologia?", "Resume as notícias de economia.", "Quais são as principais notícias?"
- Clima: "Como está o tempo?", "Vai chover hoje?", "Qual é a previsão para amanhã?"
- Resumo: "Bom dia." (a frase inteira), "Faça meu resumo da manhã."

**Como configurar**
1. **Google Calendar (até 2):** no Google Calendar, Configurações do calendário → Integrar agenda → *Endereço secreto no formato iCal*.
   Cole em Painéis → Configurações com um nome amigável. Esse endereço dá acesso aos seus eventos: vai para o cofre do sistema e nunca é mostrado de novo.
2. **Gmail:** ative o IMAP e a verificação em duas etapas, gere uma **senha de aplicativo** (Conta Google → Segurança → Senhas de app) e informe o endereço e essa senha
   (16 letras). A senha normal da conta não é aceita. O Jarvis só lê: não envia, não responde, não apaga, não arquiva e não marca como lido.
3. **Tempo:** informe a cidade (e, se quiser, o país com 2 letras). A resposta sempre diz qual localidade foi encontrada, para você conferir.
4. **Notícias:** padrão tecnologia e economia (até 5 por assunto); mude em Configurações (separe por vírgula).
5. **Resumo da manhã:** em Configurações, ligue *automático* (uma vez por dia, ao abrir) e escolha se fala. *Reescrever com IA* é opcional (1 chamada).

**Credenciais.** Ficam no cofre do sistema (Windows: Gerenciador de Credenciais) via `keyring`; `data/settings.json` guarda só nomes, cidade, assuntos e preferências.
Sem cofre disponível, o app **não salva** e avisa. Alternativa explícita, só de leitura: variáveis de ambiente `JARVIS_GMAIL_APP_PASSWORD` e `JARVIS_CALENDAR_CAL1`/`CAL2`.

**Atualização e cache.** Agenda e e-mails a cada 15 min, notícias e clima a cada 30 min (ajustável em `settings.json`, chave `integrations`). Cache no SQLite (um registro por
serviço, sempre sobrescrito; só eventos já interpretados, trecho de até 240 caracteres por e-mail, sem corpo completo nem anexos). Falha de rede mantém os últimos dados e a
resposta avisa "dados de HH:MM". Após um login recusado no Gmail o app **para de tentar sozinho** até você atualizar manualmente.

**Privacidade.** Respostas com agenda/e-mail são marcadas como privadas: ficam no chat, mas nunca voltam à IA como contexto. A IA só recebe e-mails quando você pede
("quais precisam de atenção?"), em UM lote de até 8 mensagens em dúvida, com assunto, remetente (sem endereço) e trecho curto; modos `LOCAL`, `OFFLINE` e `ECONÔMICO` nunca enviam nada.
Textos de e-mails, feeds e páginas são dados: nunca viram comando.

**Limitações:** recorrência complexa do iCal (BYSETPOS etc.) é sinalizada, não adivinhada; o fuso local usa o deslocamento atual do sistema (sem horário de verão histórico);
o RSS do Google News traz só manchetes (o link redireciona para a fonte); o Open-Meteo é gratuito para uso não comercial.

## Conversas, configurações, modos, atalho, rotinas e métricas (Etapa 9)

- **Conversas:** barra lateral (botão **☰ Conversas**) com todas as conversas do SQLite. **+ Nova conversa** cria uma conversa independente (se a atual
  está vazia, ela mesma é a nova); clicar numa conversa carrega as mensagens dela uma vez e passa o contexto da IA a ser só o dela. Dá para renomear (título
  do usuário nunca é sobrescrito) e excluir (com confirmação; só apaga as mensagens daquela conversa, não a memória permanente). Trocar de conversa nunca chama a IA.
  Uma resposta que chega depois da troca é gravada na conversa de origem e não aparece na tela atual.
- **Configurações (⚙):** modo, modelo, tamanho da resposta, voz, microfone, atalho, histórico, rotinas e métricas. Cada mudança é validada e gravada na hora no
  `settings.json`; o que exige reiniciar diz "vale ao reabrir". Chaves e senhas não ficam aqui (`.env`/cofre).
- **Modos** (`mode`): **Equilibrado** (padrão), **Econômico** (respostas ≤250 tokens, contexto menor, sem IA em tarefas extras), **Local** (nada vai à IA) e **Offline**
  (nada vai à IA e as integrações mostram só dados salvos). Trocar de modo vale na hora e não muda modelo, voz nem segurança.
- **Atalho global:** padrão `Ctrl+Alt+J` (precisa de ≥2 modificadores, ou 1 + tecla F). Funciona de verdade só no **Windows** (RegisterHotKey). Em Linux/macOS não há
  suporte global: o Jarvis avisa e oferece um atalho LOCAL (só com a janela em foco). Aciona a janela e a escuta existentes, sem abrir segunda escuta nem cortar a fala.
- **Rotinas** (⚙ → Rotinas…): sequências de até 10 etapas escolhidas de uma lista fixa (agenda, e-mails, notícias, clima, resumo, abrir app/pasta/projeto/site,
  pesquisar no Spotify, fechar app). Não há script nem texto livre executável; cada etapa é revalidada pelos mecanismos das Etapas 7 e 8. Etapa essencial que falha
  interrompe a rotina; fechar app **pausa** a rotina até a confirmação. Rode pelo botão ou por voz: "execute a rotina <nome>" (ou a frase própria). Sem agendamento automático.
- **Métricas** (⚙ → Métricas…): só metadados locais (tipo, modelo, tokens informados pelo provedor, duração, resultado). Custo só se você informar preços em
  `settings.json` → `metrics.prices` (`{"modelo": {"input": US$/milhão, "output": US$/milhão}}`). "Limpar métricas" pede confirmação e não toca em mais nada.

## Avatar: robô 3D, robô desenhado e orbe clássico

**Modo só o robô:** botão **⛶ Só o robô** no topo ou `Ctrl+Alt+H` (com o Jarvis em foco) escondem a conversa e a lista; ficam o estado, **Microfone**, **● Mic ligado/MUDO** e **Parar fala**. Respostas e avisos aparecem numa legenda curta e o botão conta as novas. `Esc` (sem fala em andamento) ou o mesmo atalho voltam; a escolha é lembrada.

**Robô 3D (padrão).** Arraste para girar em qualquer direção; Shift+arrastar inclina; botão direito ou do meio move; a roda
aproxima; o botão **⟲ Restaurar** (ou dois cliques) volta à
posição inicial. Usa Qt Quick 3D (já vem no PySide6) e os arquivos de `app/ui/robot3d/`. Se o 3D não puder ser desenhado, o
robô desenhado aparece sozinho e o motivo vai para o log. Os modos visuais abaixo valem para os dois robôs.

- **Seleção:** ⚙ → Interface → *Avatar* (**Robô 3D (girável)**, **Robô desenhado** ou **Orbe clássico**). Vale na hora, persiste em `settings.json` (`ui.avatar`) e não muda voz, IA, memória nem comandos.
- **Modos visuais** (derivados do estado real do Jarvis, sem máquina de estados nova): IDLE (flutua, olho pulsa devagar), LISTENING (olho forte, ondas e marcas laterais), THINKING (segmentos e
  partículas, anéis mais rápidos), SPEAKING (olho e segmentos pulsam durante a fala), PERSONALITY (pulso breve ao concluir uma resposta; estados prioritários o interrompem), ALERT (vermelho em erro,
  âmbar em offline, com símbolo discreto; a mensagem textual continua sendo a explicação) e HIBERNATING. **WAKING** é a transição de 1,4 s ao sair da hibernação.
- **Hibernação:** 2 min sem interação escurece; 5 min hiberna (`ui.idle_dim_s`=120, `ui.idle_sleep_s`=300, ajustáveis em ⚙). É **só visual**: microfone, palavra de ativação, STT, TTS, IA e integrações
  seguem ativos; durante a hibernação o desenho cai para ~8 quadros/s. Mensagem digitada ou escuta real acordam o robô; ele não finge escuta que não existe.
- **Limite honesto:** o projeto não expõe nível de áudio, então LISTENING e SPEAKING seguem os eventos de início/fim com animação suave (sem sincronia com a amplitude).

## Diagnóstico do reconhecimento de voz

```
python scripts/diagnose_audio.py        # nível, ruído, clipping, taxa do microfone e comportamento da VAD
python scripts/stt_benchmark.py         # 7 frases x 5 tentativas pelo MESMO pipeline do app; mostra WER e grava CSV (--csv)
python scripts/stt_benchmark.py --model base   # rode de novo com outro modelo e compare
python scripts/stt_benchmark.py --wav-dir pasta   # avalia .wav (01_*.wav = frase 1) sem microfone
```

Para ver o que o STT ouviu em cada trecho (inclusive na checagem da wake word), coloque `{"listening": {"debug": true}}` em
`data/settings.json` (o log mostra duração, níveis, ruído, tempo, confiança e texto; **nenhum áudio é gravado**; `debug_audio_dir`
é um opt-in separado que guarda só os últimos trechos).

O modelo padrão de entrada é `medium`; para usar outro já baixado: `{"listening": {"stt_model": "small"}}`. Para medir
tempo e erro entre os instalados, use `scripts/comparar_stt.py`; para a wake word, `scripts/avaliar_wake.py`. Wake word: transcrição local + comparação tolerante (não é um detector acústico);
modelos acústicos como o openWakeWord só trazem "hey jarvis" em inglês (um "Ei Jarvis" exigiria treinar um modelo próprio).

## Arquivos locais: configurações e log

- `data/settings.json` é gravado por substituição atômica; a versão anterior fica em `settings.json.bak`. Se o arquivo estiver
  corrompido, ele é preservado como `settings.corrompido-*.json`, o app usa a cópia (ou os padrões) e avisa na conversa.
- `data/logs/jarvis.log` (1 MB, 3 cópias antigas) registra eventos e erros por módulo. Texto livre (falas, mensagens, e-mails,
  nomes de agenda) sai como `<omitido>`; chaves, endereços de e-mail, URLs e a pasta do usuário são mascarados. Falhas nativas
  vão para `falhas_nativas.log`. O `debug` de voz continua mostrando o texto só no console, quando ligado.

## Segredos

A API key **não** fica no código nem em `settings.json`. Ela vem
da variável `ANTHROPIC_API_KEY` ou de um arquivo `.env` (ignorado pelo Git):

```
ANTHROPIC_API_KEY=sk-ant-...
```

## Segurança

O Jarvis **não executa comandos arbitrários**: sem shell, CMD ou PowerShell livres, e sem
converter texto em comando. As ações do computador são estruturadas
e passam por uma lista de permissões (ver Etapa 7).

## Estado da migração

| Módulo | Estado |
|---|---|
| Janela, configuração, SQLite | feito (Etapa 1) |
| Interface nativa (orb, conversa, entrada, status) | feito (Etapa 2) |
| Voz: microfone, VAD, wake word, STT | feito (Etapa 3) |
| Voz do Jarvis: TTS neural local, reprodução, interrupção | feito (Etapa 4) |
| IA (Anthropic), fluxo único de mensagens, roteamento local | feito (Etapa 5) |
| Memória permanente, histórico persistente, recuperação seletiva | feito (Etapa 6) |
| Conversas (+ nova, barra lateral), configurações, modos, atalho, rotinas, métricas | feito (Etapa 9) |
| Avatar robô e orbe clássico | feito (Etapa 10) |
| Busca no histórico | não implementado |
| Agenda, e-mail, notícias, clima, resumo da manhã, cache | feito (Etapa 8) |
| Controle seguro do computador: apps, pastas, projetos, sites, pesquisa no Spotify, fechar com confirmação | feito (Etapa 7) |

A versão antiga (`jarvis(1).html`, `server.js`, `jarvis_actions.json`) continua intacta
como referência, fora desta pasta.
