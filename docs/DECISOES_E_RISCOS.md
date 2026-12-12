# Decisões e riscos

## Matriz de autonomia

| Nível | Exemplos | Regra |
|---|---|---|
| Executa sozinho | correções, testes, documentação, medições locais, cópias de trabalho, variantes para comparação | fazer e registrar |
| Executa e avisa | mudança de comportamento pequena e reversível (janela de 12 s, wake word só no começo da frase) | registrar aqui |
| Exige aprovação | Git e commits; substituir arquivos originais; downloads; chamadas pagas; mudar LOCAL → EQUILIBRADO; serviços e credenciais; escolher variante visual; identidade ou escopo; migração destrutiva; distribuição; ampliar permissões | não fazer sem um "sim"; silêncio não é aprovação |

## Decisões pendentes (suas)

| # | Item | Pergunta |
|---|---|---|
| 1 | J01 | Criar repositório Git local e o primeiro commit? |
| 2 | J04 | Autorizar o download de `small` e/ou `base` e gravar frases reais? |
| 3 | J06 | Manter o modo LOCAL ou passar para EQUILIBRADO (mensagens saem do computador e custam dinheiro)? |
| 4 | J11 | Autorizar uma chamada real, paga, à Anthropic? |
| 5 | J12 | Configurar quais integrações (agenda, Gmail, notícias, tempo)? |
| 6 | J13 | Fazer a validação com o seu microfone e caixa de som? |
| 7 | J14 | Fazer o roteiro de ações e atalho no Windows? |
| 8 | J16 | Testar mudo e “Jarvis, pare” com o headset: a demora de 2 a 3 s é aceitável? |
| 9 | J19 | Haverá distribuição? Se sim, em que licença? |
| 10 | M03 | **Decidido em 11/12/2026: B.** |
| 11 | M04 | **Decidido em 11/12/2026: C.** |
| 12 | M06 | **Decidido em 11/12/2026: grafite com correções.** Falta decidir se a pasta original recebe a cópia. |

## Decisões técnicas tomadas

| Decisão | Motivo |
|---|---|
| Dependência real `httpx2` nos testes; `anthropic>=1.17,<2` | é o que o SDK instalado usa |
| Janela de wake word de 12 s (`wake_window_s`), separada do limite do comando | frase longa era cortada antes de chegar ao STT |
| Wake word só no começo da frase (interjeições permitidas) | "Eu disse ei Jarvis ontem" ativava; a regra **não** foi ajustada para a voz sintética |
| `settings.json`: temporário na mesma pasta + `fsync` + `os.replace`, com cópia `.bak` | queda no meio da gravação não pode perder preferências |
| Log por lista de permissão: texto livre vira `<omitido>` | o arquivo pode ser anexado a um pedido de ajuda |
| Robô 3D no app como avatar padrão, com giro livre | pedido do usuário; usa a malha de alta (a leve ficava facetada) e os materiais e emissor atuais (M03/M04 seguem abertos) |
| Whisper processa 15 s em vez de 30 s (8 s ao procurar o “pare”) | mesmo erro nos áudios sintéticos e menos da metade do tempo |
| Pista “Ei Jarvis” / “Jarvis pare” só nas checagens curtas | sem ela o “pare” não era reconhecido; o texto do comando não usa pista |
| Mudo fecha o microfone e descarta o que chegar | o indicador nunca pode dizer “mudo” com captura ligada |
| Durante a fala só existe “Jarvis, pare” | a voz do próprio Jarvis nunca vira pedido |
| Microfone: o escolhido, ou o primeiro usado na sessão | headset caído não pode virar microfone do notebook sem aviso |
| Atalho do mudo `Ctrl+Alt+M`, configurável em ⚙ | não conflita com `Ctrl+Alt+J` |
| "abro", "abram" e "apera" valem como "abra" | foi o que o STT escreveu no uso real; só abre destinos já autorizados |
| Tela mostra no máximo 300 balões; o histórico completo fica no banco | memória crescia sem limite em sessão longa |
| Comportamento do app (`medium`, `fp32`) é a referência dos scripts | evitar baixar um modelo que o app não carrega |
| `text_dim` e estado offline: `#7a8aa2` | menor clareamento no mesmo matiz que atinge 4,5:1 |
| Removidos `app/ui/demo.py`, os atalhos Ctrl+1–6 e as promessas de "etapas futuras" | resíduo comprovado de demonstração |
| Suportes laterais novos e dutos/hub ajustados à esfera, em cópia | peças flutuavam ou atravessavam a carcaça; pivôs e Ø24 mm mantidos |
| Versão leve reduz só modificadores (subdivisão e chanfro) | reversível; a malha base não muda |

## Recomendações visuais (a escolha é sua)

- **Material B (fosco, mais claro):** é o que mais mostra a forma sobre o fundo escuro do app e mantém o ciano visível; em fundo
  claro as três se leem bem. Contra: perde um pouco do ar metálico polido. C dá mais contraste, mas o ciano forte fica quase
  branco e a carcaça escurece.
- **Emissor C (bocal):** silhueta mais clara, e lê como propulsor de um robô flutuante. Contra: não é o desenho da
  especificação. Se a especificação mandar, escolha B, mas com material mais claro: como está, ela quase some no escuro.
- **Fonte oficial:** o `.blend` grafite (com as correções M01/M02 da cópia). Os `Untitled` são estágios anteriores.

## J19: levantamento para distribuição (não é parecer jurídico)

| Componente | Licença declarada no pacote instalado | Atenção |
|---|---|---|
| `phonemizer` 3.4.0 | GPL v3 ou posterior | usado pelo Kokoro |
| `espeakng-loader` / espeak-ng | pacote não declara; o espeak-ng é GPL-3 | idem |
| `av` 19.0.2 | BSD-3 no pacote, **mas traz FFmpeg com `libx264` (GPL)** nas DLLs | dependência do `faster-whisper`; revisar |
| PySide6 6.12 | LGPL-3 ou GPL | LGPL exige permitir a troca das bibliotecas |
| `soxr` | LGPL-2.1+ | idem |
| faster-whisper, ctranslate2, onnxruntime, anthropic, sounddevice, keyring | MIT | — |
| numpy, tzdata | BSD e outras permissivas, Apache-2.0 | manter os avisos |

Distribuir um `.exe` com esse conjunto provavelmente exige licenciar o todo como GPL ou trocar o fonemizador e revisar o `av`.
Também faltam: licenças dos pesos dos modelos, assinatura do executável, onde ficam dados e modelos, e atualização.

## M06: integridade do arquivo 3D

- `jarvis_etapa3_materiais_grafite.blend` tem o mesmo SHA-256 (`bdead45f…`) nas três cópias encontradas (Downloads, `files`
  e pasta do projeto). Todo o trabalho 3D partiu dele, em cópias.
- O relatório `VALIDACAO_MATERIAIS_GRAFITE.md` diz que ele foi gerado por `jarvis_etapa3.py` v1.0, **que não está neste
  computador**. Os scripts `jarvis_blockout*.py` presentes não recriam os materiais grafite nem a hierarquia atual.
- **Risco de sobrescrita:** rodar um script de reconstrução (ou `REBUILD_TRUE`) pode substituir a geometria e os materiais sem
  caminho de volta. Nada disso foi executado. Guarde uma cópia do `.blend` antes de rodar qualquer script antigo.
- Recomendação: adotar o `.blend` como fonte oficial e colocá-lo sob controle de versão ou backup.

## Riscos

| Risco | Efeito | Mitigação |
|---|---|---|
| `medium` na CPU (~2 s; "Ei Jarvis, comando" numa frase faz duas passadas) | ainda há espera perceptível | J04 (modelo menor só para a wake word) |
| Janela de 12 s em ambiente com conversa contínua | a wake word só é avaliada quando há silêncio ou aos 12 s | medir na J13; reduzir `wake_window_s` se incomodar |
| Wake word por STT | taxa e falsos positivos desconhecidos com voz real | J10 |
| “Jarvis, pare” depende do STT | demora 2 a 3 s e pode falhar com caixa de som; frases como “Davi, pare” podem parar a fala | usar headset; `Esc` e **Parar fala** continuam imediatos |
| Pasta original sem Git | sem histórico nem retorno fácil | J01 |
| Mudanças só na cópia | divergem se a original for editada | incorporar logo (instruções em Testes) |
| Fonte 3D sem script gerador | não dá para reconstruir | M06 |
| Licenças GPL | restringe distribuição | J19 |
| Robô 3D | lê nomes dos pivôs do modelo; reexportar renomeando quebra a animação | conferir após cada exportação |
| Janela curta do Whisper | usa um ponto interno do `faster-whisper`; atualização da biblioteca pode removê-lo | há teste; sem ele o app só fica mais lento |

## Histórico

- **Fase 1:** auditoria somente leitura.
- **Fase 2 (11/12/2026):** execução em cópia. Surgiram na pasta original, antes do início, `VALIDACAO_MATERIAIS_GRAFITE.md`,
  `robot_grafite_preview.glb` e o `.blend` grafite; foram preservados e usados como evidência.

- **Escolhas visuais (11/12/2026):** material B + emissor C + fonte grafite com correções. Aplicadas só na cópia: `3d/escolha/jarvis_B_C.blend`
  (validação: 62 objetos, 0 arestas abertas, simetria p99 0,001 mm) e `jarvis_alta_B_C.glb`; o app usa `app/ui/robot3d/modelo/` regenerado dele
  (o anterior está em `3d/escolha/modelo_anterior_A/`). A estrutura de nós é idêntica; só mudam dois materiais, o ciano e a malha do emissor.
- **Incorporação (11/12/2026):** app, testes, scripts, docs, README, `main.py`, `requirements.txt` e `.gitignore` copiados para a original após backup completo conferido por hash; suíte na original: 497 OK, 2 pulados. `app/ui/demo.py` continua lá (resíduo sem uso, não apagado).
- **Modo só o robô (11/12/2026, pedido do usuário):** atalho `Ctrl+Alt+H` é local (só com o Jarvis em foco), para não disputar teclas globais; `Esc` primeiro interrompe a fala e só depois sai do modo. Aplicado só na cópia de trabalho: a pasta original **não** recebeu esta mudança nem a do contador de mensagens.

## Fase 3 — pacote: decisões e pendências
- **Empacotamento PENDENTE de autorização.** O venv não tem PyInstaller, Nuitka, cx_Freeze, Inno Setup nem NSIS. Nada foi baixado. Opção proposta ao usuário: PyInstaller (~1,5 MB + ~0,5 MB de hooks), instalado isolado na cópia de trabalho; build estimado em 0,8–1,5 GB sem modelos (valores aproximados). Instalador via IExpress (já vem no Windows). Sem resposta até agora.
- **Pastas quando empacotado:** programa somente leitura; dados em `%APPDATA%\Jarvis\data`, `.env` em `%APPDATA%\Jarvis\.env`; modelos de voz: caminho nas configurações, senão `<programa>\assets\models`, senão `%APPDATA%\Jarvis\models`. Modelos não são copiados. Não entram no pacote: `.env`, banco, settings pessoais, logs.
- **Voz não desmuta:** com mudo o microfone é fechado; "Jarvis, silêncio/mudo" só liga o mudo. Desmutar: botão ou Ctrl+Alt+M.
- **Comandos de voz por transcrição:** latência ~2–3 s e taxa de acerto parcial (ver medições da Fase 3); frases parecidas podem disparar por engano.
- **Interface:** três layouts propostos (A atual, B trilho de ícones, C palco) em `evidencias/app3d/folha_propostas_ui.png`; nada aplicado até o usuário escolher.
- **Bandeja:** ligada por padrão; "fechar só esconde" desligado por padrão.

## Fase 3 — chave de API e empacotamento
- Chave: guardada com DPAPI (ctypes, sem dependência nova) em `data\api_key.dpapi`, válida só para a conta e o PC; nunca em texto claro, log ou erro. Prioridade: chave do app, senão variável/.env. Só o formato é validado. A chave só é usada fora do modo LOCAL; o app avisa, mas não troca o modo. Risco: ao mudar de PC/conta a chave salva não abre e o app cai para o .env.
- Empacotamento: `packaging\jarvis.spec` e `packaging\jarvis.iss` escritos, NÃO executados. PyInstaller e Inno Setup só serão obtidos após confirmação do próprio usuário nesta conversa (mensagens de outra sessão não valem). Modelos de voz (vários GB) ficam fora do pacote; o app os acha por caminho nas Configurações, `<programa>\assets\models` ou `%APPDATA%\Jarvis\models`.
- Layouts A/E/D (relatados por outra sessão): ainda não implementados.

## Fase 3 — empacotamento organizado (pedido do usuário: "Sim, organizar")
- `VERSION` é a fonte única (app, `.spec`, `.iss`). `packaging\build.cmd` descobre raiz, Python do venv e `ferramentas_build` sozinho (ou por `JARVIS_PY`/`JARVIS_TOOLS`), falha com mensagem clara se faltar algo e nunca baixa nada. Saída em `releases\<versão>\` (instalador, `.sha256`, `NOTA.txt`); `release.py` bloqueia a versão se houver arquivo pessoal, modelo ou cópia idêntica (hash) de algo de `data\`/`.env`.
- Instalador em pt-BR (`BrazilianPortuguese.isl` já existia na instalação local do Inno): atalho na área de trabalho e "Iniciar com o Windows" desmarcados por padrão; "Abrir o Jarvis" ao final.
- Modelos de voz em computador sem eles: o app abre e funciona por texto; ao usar a voz mostra aviso com a pasta exata (`%APPDATA%\Jarvis\models`) e a paleta Ctrl+K abre essa pasta. Não há assistente nem download automático (decisão: nada é baixado sem pergunta).
- Limitações: sem assinatura (SmartScreen avisa), possíveis alertas de antivírus, 249 MB de instalador e ~725 MB instalado, não testado em máquina limpa.
- A pasta ORIGINAL ainda não tem `packaging\` atualizado nem `VERSION`: copiar exige nova aprovação e backup.

## Fase 3 — versão 0.1.1 (primeiro uso sem modelos)
- Motivo: o usuário instalou a 0.1.0 e viu só o erro "Modelo de reconhecimento de voz não encontrado". Agora: etapa "Modelos de voz" no instalador (copiar de pasta escolhida/detectada ou pular; nunca baixa), faixa no app com **Escolher pasta dos modelos** / **Copiar para a pasta do Jarvis** / **Depois**, e **modo LOCAL por padrão na instalação nova** (trocar para EQUILIBRADO é decisão do usuário).
- Correção durante o teste: o modo silencioso do instalador aceitava a pasta detectada e copiava 1,8 GB sozinho; agora só copia se `/ModelsDir` for informado. Os arquivos copiados para uma pasta de teste foram apagados.
- Risco: quem já abriu a 0.1.0 tem `settings.json` gravado em EQUILIBRADO e o mantém.

## Fase 3 — versão 0.1.2 (tela cheia real)
- F11 liga/desliga tela cheia de verdade (sem barra de título nem de tarefas) em qualquer layout; o modo imersivo (E) entra em tela cheia sozinho e sai junto. Esc (com o Jarvis em silêncio) sai; o mini (D) não tem tela cheia.
- F11 manual não acompanha o modo E: se você ligou, só F11/Esc desligam. Não validado visualmente numa janela real fora dos testes automáticos.

## Fase 3 — versão 0.1.3 (atualizar com o Jarvis aberto)
- Ao instalar a 0.1.2 por cima de uma instalação aberta, o Windows bloqueou `_internal\base_library.zip` ("DeleteFile falhou; código 32"). O Jarvis fica na bandeja ao fechar a janela, então continuava rodando.
- `jarvis.iss`: `CloseApplications=yes` (o instalador pede para fechar o Jarvis e o fecha) e `RestartApplications=no`. Não testado com o assistente real; testado só a compilação.
