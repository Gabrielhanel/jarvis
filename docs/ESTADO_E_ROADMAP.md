# Estado e roadmap

Atualizado em 11/12/2026. Incorporado à pasta original em 11/12/2026 (com cópia de segurança em `jarvis_python_etapa8_backup_antes_fase3`); `data/` e `.env` não foram tocados.
Uso do app: `../README.md`. Decisões e riscos: `DECISOES_E_RISCOS.md`. Medições: `TESTES_E_EVIDENCIAS.md`.

Estados usados: **VALIDADO** · **IMPLEMENTADO, NÃO VALIDADO** · **PARCIALMENTE CONCLUÍDO** · **BLOQUEADO** · **DEPENDE DE DECISÃO HUMANA**.
"Validado" quer dizer comprovado por teste ou medição neste computador, sem microfone, chave de IA nem contas reais.

## Estado por item

| Item | Assunto | Estado | O que falta |
|---|---|---|---|
| J01 | Git local e primeiro commit | DEPENDE DE DECISÃO HUMANA | autorização; nada foi inicializado |
| J02 | Suíte de testes confiável | VALIDADO | 2 testes de link simbólico são pulados sem o privilégio do Windows; o teste com Kokoro real é pulado na cópia (sem o modelo) e foi rodado à parte |
| J03 | Atalho global inicia a escuta | IMPLEMENTADO, NÃO VALIDADO | teste automatizado passa; falta apertar o atalho no Windows (J14) |
| J04 | Comparar modelos de STT | BLOQUEADO | só o `medium` está instalado; `base` e `small` exigem download autorizado e gravações reais |
| J05 | Frase longa com wake word (até 12 s) | VALIDADO com áudio sintético | confirmar com voz real |
| J06 | Modo LOCAL x EQUILIBRADO | DEPENDE DE DECISÃO HUMANA | o modo não foi trocado; roteiro em Testes |
| J07 | `settings.json` seguro | VALIDADO | — |
| J08 | Padrões de instalação (`medium`, `fp32`) | VALIDADO | nenhum download foi executado |
| J09 | Log em arquivo sem dados privados | VALIDADO | observar o log depois de uso real |
| J10 | Qualidade da wake word | PARCIALMENTE CONCLUÍDO | mais rápida e acerta mais no áudio sintético (6/18), mas longe das metas propostas; falta voz real |
| J11 | IA real | DEPENDE DE DECISÃO HUMANA | chamada paga não feita |
| J12 | Integrações reais | PARCIALMENTE CONCLUÍDO | testadas só com simulações; cada serviço real está pendente |
| J13 | Microfone do headset | IMPLEMENTADO, NÃO VALIDADO | escolha em ⚙, sem troca silenciosa; roteiro em Testes não executado |
| J14 | Ações e atalho no Windows | PARCIALMENTE CONCLUÍDO | permissões testadas com simulações; roteiro manual pendente |
| J15 | Resíduos de demonstração | VALIDADO | — |
| J16 | Mudo (botão e Ctrl+Alt+M) e “Jarvis, pare” | IMPLEMENTADO, NÃO VALIDADO | passa em teste e áudio sintético; falta voz real |
| J17 | Contraste ≥ 4,5:1 | VALIDADO | conferir visualmente no seu monitor |
| J18 | README | VALIDADO contra o código | — |
| J19 | Distribuição | DEPENDE DE DECISÃO HUMANA | só levantamento; sem instalador |
| M01 | Módulos laterais ligados ao corpo | VALIDADO (geometria e renders) | aprovar o visual dos suportes |
| M02 | Ventilação e hub traseiros | VALIDADO (geometria e renders) | aprovar o visual |
| M03 | Materiais | DECIDIDO e aplicado na cópia (11/12/2026) | variante B (fosco, mais claro); conferir no uso |
| M04 | Orientação do emissor | DECIDIDO e aplicado na cópia (11/12/2026) | variante C (bocal); conferir no uso |
| M05 | Cópia limpa para exportação | VALIDADO | — |
| M06 | Qual `.blend` é a fonte oficial | DECIDIDO (11/12/2026) | grafite com correções M01/M02; arquivo atual: `3d/escolha/jarvis_B_C.blend`. O original não foi alterado |
| M07 | Versão leve (~80 mil triângulos) | VALIDADO | usar ou não no app |
| M08 | Animações dos 8 modos | IMPLEMENTADO, NÃO VALIDADO | no app; só imagens estáticas e quadros/s foram conferidos, falta você avaliar o movimento |
| I01 | Robô 3D no app: girar, inclinar, mover, zoom, restaurar | VALIDADO em janela de teste | confirmar no uso. RobotEye é a reserva automática |
| I02 | Modo só o robô (botão, Ctrl+Alt+H, Esc, legenda, lembrado em `ui.focus_mode`) | VALIDADO em janela de teste e em testes | confirmar no uso |
| I03 | Contador de mensagens da lista de conversas | VALIDADO em teste | a lista só era recarregada ao criar/trocar/excluir; agora também após cada resposta ou erro |

**O Jarvis não está concluído:** as validações com voz, IA, contas e ações reais continuam sem comprovação.

## Prioridades

1. Revisar as mudanças e decidir J01 (Git) antes de levá-las à pasta original.
2. Validar com o headset: J13/J16 (roteiro em Testes) e depois J14.
3. Decidir J04: baixar `small`/`base` e gravar frases suas. É o que mais afeta a sensação de uso (o `medium` leva ~5 s).
4. J06/J11: um teste curto e controlado com a IA.
5. Decisões visuais M03, M04, M06.

## Roadmap

| Fase | Conteúdo | Critério de aceitação |
|---|---|---|
| A. Base segura | J01, incorporar a cópia | suíte passando na pasta original; commit inicial sem segredos nem dados |
| B. Voz real | J13, J04, J10 | 20 comandos reais transcritos; meta de ativação e de falsos **aprovada por você** e medida; latência aceita |
| C. Uso real | J14, J06, J11, J12 | cada roteiro marcado como passou/falhou; nenhum falso "feito" |
| D. Interação | J16 | mudo e “Jarvis, pare” confirmados com o headset; a fala do Jarvis nunca vira pedido |
| E. Corpo 3D | M03, M04, M06, M08 (3D já ligado ao app) | escolha aprovada; 30 quadros/s; volta automática ao RobotEye se falhar |
| F. Distribuição | J19 | licenças resolvidas; instalação limpa em outra máquina |

