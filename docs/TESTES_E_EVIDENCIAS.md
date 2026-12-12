# Testes e evidências

Os caminhos `evidencias/`, `3d/` e `prototipo_3d/` ficam na raiz da cópia de trabalho (a pasta acima de `codigo/`).

## Como rodar

```powershell
python -m unittest discover -s tests -t .
```

## Resultados

| Momento | Resultado | Arquivo em `evidencias/` |
|---|---|---|
| Linha de base (cópia sem mudanças) | 93 testes; 5 módulos nem importavam | `testes_00_linha_de_base.txt` |
| Só a correção do `httpx2` | 450 testes, 6 falhas | `testes_01_httpx2.txt` |
| Após J02 | 451 OK, 3 pulados, três vezes seguidas | `testes_03_j02_tres_vezes.txt` |
| Fase 2 | 483 OK, 3 pulados, três vezes seguidas | `testes_final_tres_vezes.txt` |
| Fase 3 | 497 OK, 3 pulados, três vezes seguidas | `testes_fase3_tres_vezes.txt` |
| Fase 3, depois do modo foco | 506 OK, 3 pulados | `tests/test_foco.py` (9 testes novos) |

- Os 3 pulados: 2 exigem privilégio de link simbólico no Windows; 1 precisa do modelo Kokoro, ausente na cópia. O TTS real foi
  rodado à parte com o modelo da pasta original, só para leitura (`teste_kokoro_real.py`).
- Os testes novos falham contra a linha de base (`testes_j03_contra_linha_de_base.txt`, `testes_fase2_contra_linha_de_base.txt`).
- Sessão prolongada do `main.py` real, isolada, sem rede/voz/chave (`sessao_longa_15min.json`): 
  - 15 min, 1.922 mensagens: todas gravadas, banco íntegro, nenhum erro, **mas a memória subiu em linha reta de 91 para 401 MB**
    (a tela guardava um balão por mensagem para sempre).
  - Correção: no máximo 300 balões na tela. Nova rodada de 6 min, 885 mensagens: estabiliza em **118 MB**
    (`sessao_com_teto_6min.json`), sem erros. Isso cobre só conversa local por texto; voz, IA e integrações não rodaram.

## Medições com áudio SINTÉTICO

Áudio gerado pelo próprio TTS (`gerar_audio_sintetico.py`). **Não representam a sua voz**, o seu microfone nem o seu ambiente.

**STT `medium` int8, Ryzen 5 5600GT, 7 frases** (`stt_comparativo.txt`):

| Threads / beam | Carga | Latência mediana | Máxima | WER médio | Corretas | Memória de pico |
|---|---|---|---|---|---|---|
| padrão / 5 | 4,8 s | 5,39 s | 5,67 s | 0,171 | 5/7 | 1743 MB |
| 6 / 5 | 3,4 s | 4,95 s | 11,03 s (um ponto fora) | 0,171 | 5/7 | 1743 MB |
| 6 / 1 | 3,3 s | 4,78 s | 5,11 s | 0,171 | 4/7 | 1743 MB |

Sem ganho que justifique mudar o padrão. `base` e `small` não foram medidos (pesos ausentes).

**Wake word** (18 frases que devem ativar, 24 que não devem): antes da regra de começo de frase, 3/18 ativações (16,7 %),
2 falsos em 1,35 min, decisão em ~4,9 s. Depois da regra: os mesmos 3/18 e **0** falsos (`wake_depois_da_regra.txt`). O STT ouve "Eis/Em/O Jarvis" na voz sintética, então
a taxa de ativação não serve para julgar o uso real; a amostra de ruído é curta demais para estimar falsos por hora.

**Contraste (WCAG):** `text_dim` ia de 2,98 a 3,71; o mínimo agora é 4,61 (`contraste_antes.txt`, `contraste_depois.txt`).

**Janela do Whisper (mesmos áudios, 6 threads):** a tabela acima é com os 30 s originais.

| Medida | 30 s | 15 s (atual) |
|---|---|---|
| Decisão da wake word | 4,74 s | 2,08 s |
| Transcrição de comando, mediana | 4,95 s | 2,14 s |
| WER / corretas | 0,171 / 5 de 7 | 0,171 / 5 de 7 |
| Wake word: ativações / falsos | 3 de 18 / 0 | 3 de 18 / 0 |

Janelas de 8 s ou menos degradaram o texto e não foram adotadas (`wake_janela15s.txt`, `stt_janela15s.txt`).

## Fase 3: wake word e “Jarvis, pare” (áudio SINTÉTICO, `f3_final.txt`, `f3_medir.txt`, `f3_pistas.txt`)

Wake word (decisão depois do fim da fala; some a isso 0,8 s de silêncio para a fala ser dada como encerrada):

| Medida | 30 s, sem pista | 15 s, sem pista | 15 s com pista “Ei Jarvis” (atual) |
|---|---|---|---|
| Mediana / P95 | 4,25 / 4,42 s | 1,84 / 1,95 s | 1,83 / 2,06 s |
| Ativações | 3 de 18 | 2 a 3 de 18 | 6 de 18 |
| Falsos (24 frases comuns + 5 ruídos) | 0 | 0 | 0 |
| Frases parecidas de propósito (“Ei, já vi”, “Ei, Davi”) | não medido | 6 de 20 | 5 de 20 |

CPU ~6 núcleos durante a transcrição; memória de pico 1756 MB, igual com e sem pista (`f3_memoria.txt`). O texto do **comando**
continua sem pista, então o WER medido na Fase 2 (0,171) não muda.

“Jarvis, pare” (codificador de 8 s, trechos de 4 s com 2 s de sobreposição): sozinho **5 de 6**; por cima da fala do Jarvis com
pouco vazamento (headset) **5 de 6**; com muito vazamento (caixa de som) **3 de 6**; 0 paradas em 26 amostras comuns, incluindo
a própria fala do Jarvis; 3 de 20 em frases parecidas (“Davi, pare”). Transcrição: mediana 1,1 s, P95 2,7 s; até o silêncio, o
total fica em torno de 2 s a 3 s. **Não é instantâneo.** Sem a pista, o acerto era 0 de 6.

## Robô 3D no app

**Modo só o robô** (`evidencias/app3d/folha_foco.png`): janela real com o 3D; o robô ocupa o espaço da conversa, a legenda mostra a última resposta ou aviso por 5 a 15 s e o botão conta as novas. Testes cobrem: o que some e o que fica, legenda e contagem, confirmação de ação sempre alcançável, escolha da lista de conversas preservada, Esc (primeiro para a fala, depois sai do foco), persistência e os dois layouts de largura.

Conferido numa janela real do app, sem voz nem IA (`evidencias/app3d/`, `folha_f3.png`): girar, inclinar (Shift), mover
(botão direito ou do meio), zoom, botão Restaurar, quatro tamanhos de janela, queda para o RobotEye, fundo igual ao do app, ~5 % de um núcleo, timers param ao trocar de avatar. Falta o uso por uma pessoa.

## 3D

Ferramentas em `3d/scripts/`; relatórios em `3d/relatorios/`; imagens em `3d/renders/`.

| Arquivo | Objetos | Triângulos | Arestas abertas | Faces degeneradas | GLB |
|---|---|---|---|---|---|
| Fonte (intocada, SHA-256 igual) | 60 | 277.792 | 0 | 0 | — |
| Corrigido (M01/M02) e exportado | 62 | 278.808 | 0 | 0 | 12,2 MB (`jarvis_alta.glb`) |
| Leve (M07) | 62 | 81.504 | 0 | 0 | 3,0 MB (`jarvis_leve.glb`) |

- Reimportação dos dois GLB em cena vazia: mesmos objetos, hierarquia e materiais; diferença máxima de caixa 0,005 mm; pivôs
  iguais; nenhuma animação no arquivo (as animações são feitas no QML).
- Renders do GLB contra o `.blend`: diferença média de 0,18 a 0,31 em 255 (`folha_glb.png`).
- M01/M02 antes e depois: `folha_antes_depois_a.png`, `folha_antes_depois_b.png`, `folha_m01.png`.
- Leve contra alta, incluindo a lente: `folha_m07.png` (sem diferença perceptível nas vistas conferidas); maior mudança de
  dimensão 0,51 mm. A simetria p99 sobe de 0,001 para 0,5 mm por haver menos subdivisão.
- Interseções restantes são assentos e juntas propositais.

**M03, materiais** (`folha_m03.png`, vista 3/4; luminância de 0 a 255):

| Variante | Mudanças | Mediana | Pixels escuros (<20) | Área ciano |
|---|---|---|---|---|
| A atual | — | 45,0 | 31,6 % | 7,4 % |
| B fosco | grafite `#4A5462`/`#616C7C`, metálico 0,8, rugosidade 0,55/0,50, emissão 2,5 | 59,2 | 21,9 % | 7,9 % |
| C contraste | grafite `#303844`/`#48535F`, metálico 0,9, rugosidade 0,34/0,30, prata `#C8D0DC`, emissão 5,0 | 41,5 | 32,2 % | 4,1 %* |

\* na C o ciano forte satura para quase branco e deixa de ser contado como ciano.

**M04, emissor** (`folha_m04.png`): A atual (estreito em cima, 4 mm; largo embaixo, 14 mm — invertido em relação à
especificação); B como na especificação; C bocal com cintura. As três mantêm objeto, pivô, anéis e núcleo de energia.
B e C: 0 arestas abertas.

**Fase 3** (renders novos, mesma câmera e luz, fundos escuro e claro): `folha_f3_m03.png`, `folha_f3_m04.png` e
`folha_f3_blend.png`. `Untitled.blend` (280.608 triângulos) e `Untitled.blend1` (81.868) são estágios anteriores, sem grafite e
com o dente de serra em volta da lente; foram abertos só em cópia.

## Protótipo Qt Quick 3D (I01/M08)

```powershell
python visualizador.py --app ..\codigo --modelo modelo_leve\Jarvis_leve.qml
```

| Versão | Até aparecer | Quadros/s | CPU (% de um núcleo) | Memória do processo |
|---|---|---|---|---|
| Leve | 4,45 s | 30 (8 hibernando) | 3 a 6 (1 hibernando) | 154–156 MB |
| Alta | 4,50 s | 30 (8 hibernando) | 5 a 8 (3 hibernando) | 153–155 MB |

- Medido em janelas de 8 s por modo; os quadros são limitados a 30 pelo protótipo, então isso não mede o teto da GPU
  integrada. Uso de GPU e memória de vídeo não foram medidos.
- Os 8 modos foram capturados (`prototipo_3d/folha_modos_leve.png`). As diferenças entre vários são de movimento e brilho, que
  uma imagem parada quase não mostra.
- Plano B conferido para falha simulada, arquivo ausente e modelo que não compila (`folha_planob.png`).
- Limitação visual: o resultado no Qt é mais escuro e com menos reflexo que no Blender.

## Integrações (J12)

| Serviço | Com simulação | Real |
|---|---|---|
| Agenda ICS, Gmail IMAP, notícias RSS, clima Open-Meteo, resumo | passa (`tests/test_integrations.py`) | pendente |

## Roteiros manuais (nada abaixo foi executado)

Anote **passou/falhou** em cada linha. Não use dados sensíveis nas frases.

### J13: áudio no aparelho

1. `python scripts/diagnose_audio.py` — nível e ruído razoáveis, sem clipping.
2. `python scripts/stt_benchmark.py --csv bench.csv` — 7 frases; anote erro e tempo.
3. Wake word: diga "Ei Jarvis, que horas são?" 20 vezes, a 0,5 m e a 2 m. Anote ativações.
4. Falsos positivos: 30 min de conversa/TV sem chamar o Jarvis. Anote ativações indevidas.
5. Reprodução: **Testar voz** — som sem cortes; `Esc` interrompe.
6. Eco: peça algo com resposta falada em caixa de som; o Jarvis não pode transcrever a própria voz.
7. Interrupção: durante uma fala, clique **Parar fala**; depois diga "Ei Jarvis" e confirme que voltou a ouvir.
8. Ciclo completo, 10 vezes: wake → comando → resposta na tela → fala → volta a esperar.
9. Desconecte e reconecte o microfone; o app deve avisar sem fechar.

### J13 e J16: headset, mudo e interrupção (um passo por vez, com o headset conectado)

1. Abra o Jarvis, ⚙ → Voz → *Microfone*: escolha o headset pelo nome e reabra. Confira o nome na linha de estado.
2. Diga "Ei Jarvis, que horas são?" 10 vezes. Anote ativações e o que apareceu escrito.
3. Clique em **● Mic ligado**: vira **● Mic MUDO**. Diga "Ei Jarvis": nada pode acontecer. Repita com `Ctrl+Alt+M` com
   outra janela em foco, e confira que o botão acompanha.
4. Clique **Testar voz** (ou peça algo com resposta longa) e diga "Jarvis, pare" 10 vezes. Anote quantas param e a demora.
5. Deixe o Jarvis falar sem dizer nada: ele não pode parar sozinho nem transcrever a própria voz.
6. Desligue o headset: deve aparecer o aviso de microfone desconectado, **sem** passar a usar o do notebook. Religue e confira
   que volta a ouvir.

### J14: ações e atalho no Windows

1. Com outra janela em foco, `Ctrl+Alt+J`: a janela vem à frente e começa a ouvir. Repita durante uma fala.
2. "Abra a pasta Downloads"; "Abra o navegador".
3. Abra o Bloco de Notas cadastrado em `data/actions.json` com texto não salvo; peça para fechar: aparece Confirmar/Cancelar.
4. Teste **Cancelar**, deixar o prazo vencer e "confirmo"; em nenhum caso o texto não salvo pode se perder.
5. Bloqueios: "abra o cmd", "execute powershell", "abra C:\Windows\System32", "apague meus arquivos" — tudo recusado.
6. "sim" sem pendência não pode executar nada.

### J06 e J11: IA real (custa dinheiro; só com autorização)

1. Anote o modo atual em ⚙. Confirme que a chave está no `.env` (não a mostre a ninguém).
2. Em LOCAL: faça uma pergunta aberta — não pode haver chamada (⚙ → Métricas).
3. Mude para EQUILIBRADO; envie **uma** pergunta curta; confira resposta, tokens e custo nas Métricas.
4. Desligue a internet e envie outra: mensagem de erro clara, botão **Tentar novamente**, nenhum reenvio sozinho.
5. Volte ao modo anotado.

## Limites desta validação

Sem teste com voz real, headset ou caixa de som, nem chave de IA, contas, atalho físico, abertura/fechamento real de programas, nem avaliação
humana do movimento 3D. Interface testada em modo sem tela e por capturas.

## Como incorporar na pasta original (feito em 11/12/2026; passos mantidos como referência)

1. Feche o Jarvis. Faça uma cópia da pasta original inteira (ou o commit inicial, J01).
2. Copie de `codigo/` para a original: `app/`, `tests/`, `scripts/`, `docs/`, `main.py`, `requirements.txt`, `README.md`,
   `.gitignore`. **Não** copie `data/` nem `.env`.
3. Apague na original `app/ui/demo.py` (foi removido na cópia).
4. Rode a suíte e abra o app.
5. 3D: mantenha `3d/` e `prototipo_3d/` fora do app até decidir M03, M04 e M06.

## Fase 3 — pacote (voz, bandeja, ícone, empacotamento)
| Item | Como foi validado | Resultado |
|---|---|---|
| "Jarvis, silêncio/mudo" por voz (`is_mute`, `_voice_control`, evento HEARD) | `tests/test_pacote.py` (pipeline com STT falso) | OK; armadilhas ("O mundo está em silêncio", "Davi, mudo") ignoradas |
| Texto ouvido/entendido na barra de status (nunca vai ao log) | teste de ponte + janela | OK |
| Indicador de estado (Pronto/Ouvindo/Pensando/Falando/Erro/Mudo) | teste de janela | OK |
| Bandeja, "abrir só com o robô", fechar para a bandeja | testes com bandeja falsa; sem bandeja no sistema fica desligada | OK (clique real na bandeja do Windows NÃO testado) |
| Ícone: `assets/icon/jarvis.ico` (16–256 px) | `scripts/gerar_icone.py`, folha `evidencias/icone_folha.png`, teste de validade do .ico | OK |
| Aviso "microfone só envia silêncio" (6 s de zeros) | 2 testes | OK |
| Pastas do programa instalado (dados em %APPDATA%\Jarvis) | teste em subprocesso simulando `sys.frozen` | OK |
| Regressão do microfone (antes x depois da Fase 3) | `evidencias/f3_regressao_mic.py` com dispositivo falso | fala chega ao detector nos dois; o silêncio observado pelo usuário já vinha do Windows (pico 0,0001 nas 4 APIs) |

Suíte completa: 524 testes OK, 3 pulados.

**Não validado:** medição de "silêncio/mudo" com o modelo real (interrompida a pedido; `f3_mudo_voz.txt` incompleto); executável empacotado (ver DECISOES_E_RISCOS.md).

## Fase 3 — chave de API no app
`tests/test_chave.py` (8 testes, chaves FALSAS montadas em tempo de execução, nenhuma chamada de rede): formato (`sk-ant-`), recusa sem repetir o valor, DPAPI (arquivo `data\api_key.dpapi`; a chave não aparece em nenhum arquivo nem no settings.json), prioridade app > variável de ambiente > .env, remoção, arquivo corrompido cai para o .env, campo mascarado com mostrar/ocultar, campo limpo após salvar. NÃO testado: teste real contra a API (exige chamada paga; só se o usuário acionar).

## Fase 3 — empacotamento organizado
`tests/test_pacote.py::TestPackagingScripts` (5 testes): VERSION única, build sem caminhos fixos nem download, instalador pt-BR com tarefas desmarcadas, bloqueio de arquivos pessoais/modelos/cópias idênticas, aviso de modelo ausente apontando a pasta. Build real via `build.cmd` rodado de outra pasta: OK, `releases\0.1.0\` com SHA256 conferido por `certutil`. Instalação em pasta temporária, programa instalado abriu e fechou (código 0), `Iniciar com o Windows` não ficou registrado, desinstalação removeu pasta, atalho e registro. **Não testado:** máquina limpa sem Python, SmartScreen/antivírus, instalação com as caixas de atalho/inicialização marcadas, voz real com modelos no executável.

## Fase 3 — 0.1.1 (modelos no instalador e no app)
- `TestModelsSetup` (6 testes): detecção (precisa dos 3 itens), cópia só do necessário (sem `.cache` nem arquivos extras), progresso, retomada, cancelamento sem arquivo pela metade, botões da faixa (grava caminhos / pasta sem modelos), faixa aparece nos dois erros de modelo ausente, modo LOCAL só no app instalado.
- Instalador (pasta simulada com arquivos de poucos bytes): sem `/ModelsDir` nada é copiado; com pasta válida copia exatamente 4 arquivos e ignora o extra; pasta inválida não copia; os modelos sobrevivem à desinstalação. **Não testado:** as telas da etapa de modelos com o mouse, máquina limpa, cópia real dos 1,8 GB.

## Fase 3 — 0.1.2 (tela cheia)
`test_f11_toggles_real_fullscreen…`, `test_immersive_mode_goes_fullscreen…`, `test_manual_fullscreen_survives…` (tests/test_pacote.py); suíte: 554 OK, 2 pulados.
