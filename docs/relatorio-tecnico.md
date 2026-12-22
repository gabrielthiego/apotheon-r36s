# Apotheon no R36S — relatório técnico

**Data do estado descrito:** 21 de dezembro de 2026  
**Plataforma alvo:** R36S, SoC RK3326, GPU Mali-G31, aproximadamente 895 MB de RAM, dArkOS  
**Resolução real de saída:** 640×360  
**Origem dos arquivos do jogo:** depot Steam 208752, fornecido pelo proprietário da cópia  
**Objetivo:** registrar arquitetura, otimizações, medições, riscos e pendências do port para revisão técnica e reprodução a partir de uma cópia legal própria do jogo.

Este relatório descreve somente o estado técnico do port. Valores de memória e textura vêm de uma sonda residente no shim gráfico e de testes em hardware. Tempos de quadro e engasgos de combate foram avaliados principalmente em teste manual, porque a sonda registra memória e textura em intervalos, não o custo de CPU de cada quadro.

---

## 1. Resumo executivo

O port está jogável no R36S e passou por uma sequência longa de redução de memória, textura, efeitos e custo de ativação de personagens. O resultado mais importante foi a descoberta de que três bancos de áudio XACT estavam sendo carregados integralmente e fixados na RAM. A conversão desses bancos para streaming removeu aproximadamente 326 MB de memória residente fixa e eliminou a pressão de swap observada nas fases mais pesadas.

Estado atual resumido:

- Executável gerenciado executado por Mono ARM64, com FNA/FNA3D/FAudio ARM64.
- Renderização interna apresentada em 640×360 por shim próprio, mantendo uma superfície lógica de 1280×720 para o jogo.
- Iluminação dinâmica desligada no estilo adotado para o port; névoa desligada; relevo mínimo; efeitos em geral a 25%.
- Texturas de cenário, atlas e minimapas reduzidos/comprimidos em ASTC, com compensação de escala nos XMLs de nível quando aplicável.
- Cinco bancos de áudio em streaming.
- Pré-aquecimento em segundo plano dos bancos de efeitos de combate e vozes de ação durante o assentamento de carregamento.
- Coleta de lixo e `malloc_trim` disparados somente após transições de sala, fora de combate.
- Apresentação limitada a 30 quadros por segundo, alinhada à tela de 60 Hz, com a lógica interna mantida.
- Tempos de procura por personagem desencontrados entre classes para evitar ativação sincronizada em massa.
- Legendas em português brasileiro arcaico instaladas para diálogos e gestos.
- Balões pequenos de fala de fundo removidos; diálogos importantes, lojas, guardas e personagens únicos preservados.
- Pacotes de fechamento aplicados em 21/12: resto da planificação de texturas, mapas do mar de Poseidon, legendas, remoção do balão de fundo, templo dos faunos, cachorros/classes esquecidas e placas do tutorial em português (17/17, md5 conferido).
- Último teste manual relatou Dion e floresta de Artemis mais leves, entrada e saída de salas quase instantâneas e lag residual menos perceptível.

Pendências principais:

1. A coleta automática de peças de armadura ainda produz um pequeno engasgo perceptível, embora o efeito visual já esteja a 25%.
2. O pacote de teste atualmente publicado não reproduz sozinho, a partir de um depot puro, todo o estado instalado no aparelho de referência. Falta fechar a receita de conversão e incluir launcher/shim/configurações atuais.
3. Poseidon, Acrópole e compatibilidade com variantes de sistema ainda precisam de prova completa em hardware.
4. Dublagem em português foi testada em amostras, mas rejeitada por falta de interpretação; não está instalada.

---

## 2. Arquitetura do port

### 2.1 Runtime

- Jogo original XNA/FNA executado com Mono 6.12 ARM64.
- Bibliotecas nativas ARM64 de FNA3D e FAudio reaproveitadas do ambiente do port de FEZ já presente no aparelho, especificamente de `fez/libs/`.
- Não são usadas as bibliotecas de `fez/gamedata/libaarch64/`, que produziram erro de `SurfaceFormat` neste jogo.
- Stub de Steamworks para satisfazer dependências de inicialização.
- Invocação do Mono com otimizações agressivas: `mono --ffast-math -O=all`.
- Launcher fecha o EmulationStation ao abrir o jogo e o restaura ao sair, liberando aproximadamente 230 MB que, de outra forma, permaneceriam residentes.

### 2.2 Shim gráfico `fake640`

Foi desenvolvido um shim nativo, atualmente na versão v12, que concentra várias funções:

- Expõe ao jogo uma superfície lógica de 1280×720 e apresenta em 640×360.
- Mantém o modo de iluminação zero aprovado em teste.
- Registra sonda de memória/textura em log.
- Limita a apresentação a 30 FPS.
- Detecta transição de sala e agenda coleta após o carregamento assentar.
- Pré-aquece bancos de áudio em thread de fundo.
- Permite desligar coleta, pré-aquecimento e trava de FPS por arquivos de configuração, sem reinstalar o shim.

A trava de 30 FPS foi escolhida em vez de 45 FPS porque 30 divide uniformemente a atualização de 60 Hz da tela. Uma trava em 45 tenderia a alternar intervalos de apresentação e produzir ritmo irregular. A lógica do jogo continua em seu passo interno; o shim espaça a apresentação e dorme entre quadros em vez de consumir CPU em espera ativa.

### 2.3 Áudio de saída

- SDL2 do sistema com `SDL_AUDIODRIVER=alsa`.
- Dispositivo ALSA `dmix`, taxa de 44.100 Hz, período 1024 e buffer 8192.
- Essa configuração foi a variante estável em teste. Período 2048 e buffers maiores quebraram a entrada ou degradaram o comportamento e foram revertidos.
- Rotas descartadas após teste: SDL dummy, shim de pacing/null, PulseAudio do sistema e SDL2 empacotado com dmix.

### 2.4 Controles

Mapeamento atual, baseado no layout usado em controle maior e aprovado em teste:

- Pulo: B
- Rolamento: A
- Interagir/falar/avançar diálogo: Y
- Néctar/cura: X
- Ataque: R2
- Escudo/defesa: L2
- Item de mão secundária/tocha: L1
- Lançar: R1
- Loja: A compra, B sai
- Escolha de diálogo: A

Placas do tutorial foram corrigidas para refletir esses botões e traduzidas em 21/12: 17 placas `tutorial-*-gamepad` em português (MOVER, DESCER, ABRIR, APANHAR, ATACAR, ESCUDO, SUBIR, PREPARAR, ITENS, OLHAR, MAPA, CURAR, TOCHA, ROLAR, INVESTIR, ATIRAR; secundários SEGURA/APERTA/OU), títulos recompostos com as letras das próprias placas originais, ASTC 8×8 no mesmo tamanho, botões intactos, instalador com pré-checagem de md5 da base, backup por arquivo e restaurador byte a byte.

---

## 3. Gráficos, iluminação e efeitos

### 3.1 Iluminação

A iluminação dinâmica completa foi desligada. Em teste, ela não corrigiu a cintilação observada e piorou áreas com fogo. O modo sem luz, inspirado na solução usada em outro port FNA, tornou o jogo substancialmente mais legível e leve e foi mantido como decisão de projeto.

Consequências conhecidas:

- Em alguns ambientes fechados, a tocha produz claridade, mas a chama pode não aparecer visivelmente.
- Perto de paredes, pode aparecer uma luz opaca acompanhando o personagem mesmo sem tocha. Origem e custo ainda não foram isolados.
- Esses dois itens foram classificados como acabamento visual, depois de desempenho de combate.

### 3.2 Efeitos

- Efeitos essenciais restaurados após diagnóstico, em geral a 25% do orçamento original.
- Névoa zerada.
- Fumaça, poeira, sangue, fumaça de morte e papel de alerta foram zerados ou fortemente reduzidos em etapas anteriores.
- Fogo foi mantido como chama pura, com fluxo leve de fumaça em pacote posterior.
- Explosão e fogo ficaram aceitáveis em teste após o custo de estreia.
- Um filtro de pré-processamento para junções de cenário corrigiu linhas que desapareciam, mas foi removido porque produziu sensação de peso/engasgo. A regra adotada foi não manter otimização visual que piore a fluidez percebida.

### 3.3 Linhas e costuras

Linhas e costuras do cenário podem pulsar ou desaparecer em alguns trechos. Parte desse comportamento também existe na versão de referência em hardware maior. A correção por prefilter foi testada e revertida pelo custo percebido, conforme acima.

---

## 4. Texturas e planificação do jogo inteiro

### 4.1 Censo

Censo offline completo dos níveis:

- 112 níveis no total:
  - Dion: 12
  - Ágora: 14
  - Floresta de Artemis: 6
  - Poseidon/mar: 25
  - Acrópole: 10
  - Apolo: 8
  - Ares: 5
  - Atena: 3
  - Hades: 6
  - Zeus: 2
  - Arena/multiplayer: 16
  - Teste/vazio: 5
- 572 texturas de cenário referenciadas.
- 454 texturas vivem em atlas `packed_*` já convertidos para ASTC 8×8.
- 118 texturas soltas eram alcançáveis pela receita de metade da dimensão mais compensação de escala.
- 113 minimapas foram reduzidos para 1/8 e convertidos para ASTC 8×8.
- Fundos do mapa-múndi foram reduzidos.
- Telas de menu/splash menores foram instaladas em 21/12, 19/19 arquivos conferidos.

### 4.2 Receita de cenário

A receita principal para texturas soltas de cenário é:

1. Reduzir a dimensão à metade.
2. Converter para ASTC 8×8.
3. Multiplicar por dois a escala das entidades que usam a textura em todos os XMLs de nível afetados.

A compensação em todos os níveis é obrigatória. Como as texturas são globais, editar somente o nível de teste faria a mesma textura aparecer quadruplicada ou deslocada em outra fase.

A família planificada inicial caiu de aproximadamente 21,33 MB para 5,36 MB de payload, redução de 15,97 MB. O ganho residente por fase é menor, porque somente o subconjunto do nível atual fica na memória.

Em 21/12 entrou também o “resto planificado”: 12 texturas pequenas seguras de fases posteriores, 34 arquivos no total, com base 22/22 e md5 pós-instalação 34/34. Com isso, a receita de metade foi fechada para as texturas soltas consideradas seguras.

### 4.3 O que não foi reduzido da mesma forma

- 17 placas do tutorial com texto: metade da dimensão borra o texto; mantidas em dimensão completa e traduzidas em 21/12 (ver seção 2).
- Duas texturas referenciadas por GameObjects, `statue-poseidon` e `pediment-small-relief01`: reduzir a dimensão altera tamanho/física porque o objeto deriva dimensões da textura.
- Atlas de personagens e criaturas: ASTC 8×8 com dimensão preservada. Reduzir dimensão quebra posicionamento por pixel.
- Texturas de interface/menu com arte por pixel: exigem dimensão completa ou compensação comprovada.
- Amostra de cenário a 1/4 da dimensão original foi preparada para Dion e floresta, mas não instalada. O ganho estimado é inferior a 1 MB residente por fase e não ataca o gargalo de CPU; depende de julgamento visual de borrão.

### 4.4 ASTC e GameObjects

Códigos ASTC usados no ambiente:

- 25 = 4×4
- 26 = 5×5
- 27 = 6×6
- 28 = 8×8

A família GameObjects foi investigada. Encolher a textura faz mesas e objetos nascerem menores e quebra física/quebra de objetos. Além disso, `GetData` sobre textura ASTC falha antes da camada nativa interceptável pelo shim. Interceptar apenas `FNA3D_GetTextureData2D` não resolve, porque a exceção nasce no FNA gerenciado. A rota provável seria interceptação gerenciada de `GetData<UInt32>`, por exemplo via MonoMod, convertendo ASTC para RGBA sob demanda. Não havia compilador C# disponível no ambiente de construção para validar essa rota offline, portanto nenhum pacote foi instalado. O ganho estimado da família é de aproximadamente 11 MB, pequeno diante dos ganhos já obtidos.

### 4.5 Poseidon e mapas do mar

Os mapas do mar formam uma grade de arquivos 5×5, totalizando 25 níveis, e não uma grade menor lembrada inicialmente. O pacote de seamaps, com 27 arquivos, foi instalado em 21/12 com md5 27/27.

Esquema offline da fase:

- A água em si é barata: um pincel grande por nível, com superfície desenhada por cima.
- O custo está nos objetos sólidos que boiam e acordam dentro dela.
- Um templo que enche tem aproximadamente 125 objetos sólidos flutuantes.
- Uma cidade que afunda tem aproximadamente 160 objetos sólidos.
- O barco do jogador tem duas peças principais, casco e bússola/timão.
- A prova completa continua pendente: barco, carregamento, mapa do mar, ilha do cavalo, castelo que enche por válvulas e cena do gigante.

---

## 5. Áudio: streaming e pré-aquecimento

### 5.1 Descoberta principal

A investigação do IL e dos construtores de bancos XACT mostrou:

- `Voices.xwb` já era streaming.
- `Music.xwb` já era streaming.
- Três bancos eram lidos integralmente com `ReadAllBytes` e fixados com `GCHandle`:
  - `Ambient.xwb`: 210.478.560 bytes
  - `Wave Bank.xwb`: 72.623.732 bytes
  - `Vocals_Action.xwb`: 43.280.932 bytes
  - Total: aproximadamente 326 MB

Esses três bancos explicavam a maior parte do heap aparentemente inexplicável.

### 5.2 Conversão para streaming

Os construtores foram alterados, um banco por etapa, para usar o caminho de streaming com `fopen` e `CreateStreamingWaveBank`. Os patches preservaram tamanho do executável e dos métodos, sem deslocar branches ou regiões de tratamento de exceção.

- Primeiro `Ambient.xwb`, por ser o maior.
- Depois `Wave Bank.xwb` e `Vocals_Action.xwb`.
- Executável atual de referência: md5 `7ea33504b248bc4e1af58188982823d7`.
- Tamanho do executável: 1.290.752 bytes.

Resultado imediato após o primeiro banco:

- Antes: RSS aproximado de 481 MB, swap de 276 MB, textura viva de 190,2 MB, processo total próximo de 757 MB.
- Depois: início em 318 MB de RSS e swap zero; Dion/Ágora entre 444 e 457 MB; Artemis entre 530 e 541 MB, swap de 4 a 7 MB.

Após os três bancos e as etapas seguintes, a floresta caiu para a faixa de 390–440 MB com swap zero ou próximo de zero, dependendo da sessão e do ponto de medição.

### 5.3 Pré-aquecimento de som

Como bancos em streaming leem do cartão na primeira reprodução de cada cue, foi instalado um pré-aquecimento por page cache:

- Thread de fundo no shim.
- Dispara quando o carregamento de uma sala assenta, usando a mesma assinatura de transição da coleta.
- Lê `Wave Bank.xwb` e `Vocals_Action.xwb`, total aproximado de 110,5 MB.
- Taxa limitada a aproximadamente 21 MB/s.
- Tempo observado: cerca de 5,5 a 5,9 segundos.
- Cooldown de 45 segundos.
- Log `PREWARM` com arquivos, falhas, bytes e duração.
- Pode ser desligado por arquivo de configuração.

Não há chamadas de áudio nesse mecanismo; ele apenas aquece o cache de páginas do kernel. O risco indireto é competição de leitura com música/ambiente nos primeiros segundos. Em teste manual, não foi percebida diferença ou degradação de som.

Limitação: vozes de gesto vivem em `Voices.xwb`, que não entra no pré-aquecimento atual. Incluir esse banco custaria aproximadamente três segundos adicionais de leitura em fundo e exige novo teste de ouvido.

---

## 6. Memória, GC e coleta em transição

### 6.1 Ajustes de alocador e GC

Launcher atual inclui:

- `MALLOC_ARENA_MAX=2`
- `MALLOC_TRIM_THRESHOLD_=131072`
- `MALLOC_MMAP_THRESHOLD_=131072`
- `MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=384m"`

O ajuste de MALLOC foi aprovado em teste em Dion e Ágora. O GC apertado também foi aprovado, com engasgo residual quando muitos inimigos chegavam juntos.

Uma alteração adicional de nursery foi explicitamente adiada; não deve ser presumida como parte do estado atual.

### 6.2 Coleta na troca de sala

O shim v11, incorporado ao v12 atual, detecta transição por explosão de upload de textura ou pausa longa entre apresentações. Depois de 45 quadros calmos, executa:

- `mono_gc_collect(2)`, se o símbolo estiver disponível via `dlsym`;
- `malloc_trim(0)`;
- registro em log com RSS antes/depois e pausa;
- cooldown de 15 segundos.

A coleta não deve disparar em combate, porque combate não apresenta a assinatura de carregamento. Pode ser desligada por configuração.

Resultados observados:

- Retorno aproximado de 32 MB em uma entrada: RSS 233 → 201 MB, pausa de 37 ms.
- Retorno aproximado de 22 MB em outra: RSS 317 → 295 MB, pausa de 83 ms.
- Leituras posteriores: 373 → 368 MB, 400 → 383 MB e 394 → 390 MB.
- Carregamento Ágora → floresta de Artemis foi percebido como bem mais rápido e com menos engasgo.

### 6.3 Medições recentes

Tabela de referência, com a ressalva de que são sessões e pontos diferentes:

| Estado | Memória do processo/RSS | Swap | Textura viva |
|---|---:|---:|---:|
| Antes do streaming de áudio | ~757 MB total / 481 MB RSS | 276 MB | 190,2 MB |
| Após Ambient em streaming, Artemis | 530–541 MB RSS | 4–7 MB | 153,9–156,8 MB |
| Dion após trava de 30 FPS | 356 MB RSS | 0 MB | 129,6 MB |
| Floresta após desencontro XML | 440 MB RSS | 0 MB | 161,0 MB |
| Após coleta, floresta | ~390 MB RSS | 0 MB | 149,4 MB |
| Após menu menor, Dion/floresta | 392 MB RSS | 2 MB | 149,3 MB |
| Início de jogo recente, após fechamento | 383 MB RSS | 0 MB | 146,6 MB |

A conclusão atual é que memória deixou de ser o gargalo principal. O lag residual é predominantemente CPU de ativação, caminho, física e estreia de recursos.

---

## 7. CPU, cascata de ativação e IA

### 7.1 Diagnóstico

O engasgo característico ocorre quando um personagem percebe o jogador. Nesse instante, vários custos coincidem:

1. Alerta e propagação para outros personagens.
2. Abertura de fala/gesto e possível estreia de voz em streaming.
3. Cálculo de caminho com raycasts do motor de física.
4. Alocações de listas e pressão de GC.
5. Troca de arma e carregamento de texturas de pele, em humanos armados.
6. Mudança de estado e animação, considerada barata isoladamente.

Um teste discriminador importante foi passar duas vezes pelo mesmo trecho na mesma sessão. O engasgo se repetiu nas duas passagens, indicando custo repetido de caminho/GC, e não apenas estreia de som ou JIT.

Na floresta, amostras de CPU do processo ficaram entre aproximadamente 115% e 136% de um núcleo equivalente total de 400%, com memória estável. Isso reforça gargalo de CPU, não de RAM.

### 7.2 Desencontro de procura

`CheckForCharacters` varre a lista de personagens do nível a cada `CharacterCheckTime`, cujo padrão é 0,25 segundo. Como muitos personagens começam sincronizados, várias varreduras e ativações podem cair no mesmo quadro.

Foi instalado desencontro por XML:

- 210 classes alteradas e 1 pulada por já possuir o campo, em um universo de 211 classes tratadas.
- Tempos entre 0,19 e 0,31 segundo.
- Média mantida em 0,25 segundo.
- Jogador, animais lendários de caça, bases, demo e multiplayer foram excluídos na primeira passagem.
- Pássaro comum já estava em 1 segundo e foi preservado.
- Nenhum personagem foi removido.
- Tempo médio de reação foi preservado; o pior caso individual aumenta cerca de 60 ms.

Resultado manual: melhora perceptível, mas a floresta ainda apresentava lag quando muitos animais eram acionados em sequência.

### 7.3 Pássaros da floresta

A floresta aberta tem 37 personagens colocados, incluindo 15 pássaros comuns. Os três objetivos lendários são pássaro, cervo e coelho e não foram alterados.

O pássaro comum não usa foco da varredura de personagens para fugir; ele reage por audição, dano e contágio. Portanto, varrer a lista quatro vezes por segundo era em grande parte trabalho desperdiçado para essa classe. Seu `CharacterCheckTime` foi elevado para 1 segundo, somente no pássaro comum.

Compressão adicional dos animais foi investigada e descartada como prioridade: todos os atlas de criaturas já estão em ASTC 8×8 e o total residente dos animais da floresta é de apenas aproximadamente 169 KB. O problema é comportamento e caminho, não textura.

### 7.4 Templo dos faunos

O templo da floresta contém 21 fauns, divididos em duas classes. Ambas haviam recebido o mesmo tempo de procura, 0,28 segundo, no desencontro inicial. Quando os fauns começam a lutar entre si, todos podem varrer e ativar sincronizados.

Em 21/12 foi instalado pacote que separa os 21 fauns em cinco tempos de procura, com média preservada. Nenhum faun foi removido.

### 7.5 Cachorros, alvo inacessível e `FINDENEMY`

Um congelamento repetido em uma casa da Ágora foi isolado em teste: matar os três cachorros antes de pegar um martelo especial eliminava o problema. A investigação encontrou o mecanismo:

- Cachorros têm foco amplo, estado de combate e `OnLost=FINDENEMY`.
- Ao perder o alvo ou não conseguir alcançá-lo, chamam `UseWaypoints` repetidamente.
- Quando parados contra uma parede, o prazo de nova procura é acelerado.
- Recálculos podem ocorrer aproximadamente a cada 0,5–1,0 segundo por cachorro.
- A casa tem cerca de 70 waypoints; a floresta tem cerca de 470, tornando um animal sem caminho muito mais caro lá.
- Algumas classes de animais não têm saída por prazo do estado de procura; só saem ao refocalizar o alvo.

Em 21/12 foi instalado pacote fundido de cachorros/classes esquecidas:

- Classes demo desencontradas: cachorro da casa, sentinela de arco, rato e peixe.
- Três cachorros da casa separados em tempos de 0,19, 0,25 e 0,31 segundo.
- Classe de estátua esquecida incluída.
- Média de reação preservada.

Isso espalha o pico, mas não reduz o preço de um recálculo individual nem remove a aceleração de nova tentativa quando o personagem está preso contra parede. Uma proposta de esperar após cinco tentativas sem caminho exigiria alteração de código e ainda não foi implementada.

### 7.6 Patch manual de IL: tentativas e suspensão

Duas tentativas de patch manual no executável gerenciado falharam em hardware com `InvalidProgramException`:

1. Desencontro de fase inicial da varredura: um campo `double` foi testado com instrução inadequada para o tipo.
2. Espalhamento do cálculo de caminho por atraso: IL inválido em método de estado de combate.

Nos dois casos, o executável bom foi restaurado e conferido por md5. Patch manual de IL está suspenso. Qualquer nova tentativa deve ser gerada e validada por ferramenta adequada, com validação de pilha/tipos e teste contido, não editada manualmente sem prova.

### 7.7 Plantas quebráveis

As plantas quebráveis são cápsulas de ingredientes com corpo físico derivado do alfa da textura. Há 18 pontos na floresta e 9 em cavernas, com renascimento por visita.

O efeito de folhas tinha orçamento desproporcional no arquivo original e foi investigado. No aparelho atual, porém, o efeito já está zerado; o instalador do pacote de redução recusou corretamente. Portanto, o engasgo restante ao quebrar plantas não é mais o efeito de folhas. Os suspeitos restantes são:

- quebra do corpo físico;
- estreia do som;
- criação do item que cai;
- coincidência com outros custos do mesmo quadro.

A flora decorativa da floresta tem aproximadamente 1.380 pincéis apenas de desenho, sem colisão. Removê-los destruiria o clima visual e não foi recomendado.

---

## 8. Fala, balões e legendas

### 8.1 Balão de fundo

A fala pequena de NPC durante combate foi considerada ilegível na tela do R36S e custosa no quadro em que abre. A investigação separou dois sistemas:

- Texto de gesto: 258 textos em 46 arquivos de personagem.
- Diálogo importante: referências `<Dialog>` para conversas completas, incluindo guarda que exige multa, lojas, cutscenes e personagens únicos.

Em 21/12:

- Legendas foram instaladas primeiro.
- Depois, 251 textos de gesto foram removidos em 41 arquivos.
- Voz e animação dos gestos foram mantidas.
- Sete textos de chamada de vendedores foram mantidos.
- Nenhum `<Dialog>` foi removido.

Portanto, tirano, apotecário, caçador, guarda da multa, vendedores e personagens únicos continuam com diálogo. Some apenas a caixinha pequena de fundo durante combate e exploração.

Limitação: remover o texto não remove a estreia da voz em streaming. O custo de desenho do texto por quadro some, mas a leitura do cue pode continuar no quadro de ativação.

Um pacote separado para desencontrar repetição de gestos sem `NextGestureRandom` foi preparado, mas não fazia parte do fechamento instalado. Ele trata repetição sincronizada de falas, não a existência do balão.

### 8.2 Legendas em português

Foram instaladas legendas em português brasileiro de registro arcaico, com pegada bíblica e compreensão sem dicionário. O piloto de 149 falas foi incorporado ao trabalho completo.

Censo e conteúdo:

- 619 falas de diálogo.
- 24 escolhas.
- 88 conversas com texto, a partir de 93 arquivos XNB analisados.
- 197 balões/gestos distintos, com 258 ocorrências em 46 XMLs de personagem.
- Total: 840 linhas.
- Validação automática de ausência de “você”.
- Comprimento próximo ao inglês; apenas duas falas acima de 1,45× o original.
- Fontes com acento incluídas.
- Backup completo e restaurador byte a byte.

Fora do pacote de legendas:

- Menu em português dentro do executável, porque sobrescrever o executável reverteria os patches de streaming.
- Itens, objetivos e dicas. (Placas do tutorial foram traduzidas em pacote separado em 21/12.)
- Vídeos de abertura/créditos: arquivos fechados em inglês, sem legenda; tradução exigiria queimar legenda no vídeo ou dublar a narração.
- Dublagem.

### 8.3 Dublagem testada e não instalada

Foram geradas amostras de dublagem para a primeira fase, com vozes por personagem e direção de personalidade. Três rodadas foram rejeitadas em teste de ouvido por:

- falta de emoção e interpretação;
- vozes claras/felizes demais para cenas de desespero;
- metalização quando a voz foi aprofundada artificialmente;
- aumento de pausas produzindo leitura mais robótica;
- ênfase do inglês não transferível diretamente para a fonética do português.

A primeira amostra foi considerada melhor que as versões dirigidas por pausa do original. Nenhuma dublagem foi instalada. Se uma rota futura não entregar atuação convincente, a decisão registrada é manter somente legendas.

---

## 9. Interface, menu e apresentação

- Menu/splash menor instalado: 19 arquivos.
- HUD e minimapa reduzidos e aprovados em teste.
- Minimapa em 1/8 permaneceu legível.
- Mapa automático desligado; mapa manual por Select preservado.
- Prompt de interação Y em verde.
- HUD de néctar preservado.
- Contador de FPS desligado para jogadores.
- Sonda de memória continua ativa em log, sem exibição na tela.

A descrição do jogo para a biblioteca foi preparada, mas sua instalação foi retida para edição posterior e não faz parte do estado técnico do port.

---

## 10. Método de instalação e segurança de regressão

As etapas recentes seguiram um padrão de pacote:

- Pré-checagem de md5 da base esperada.
- Recusa sem tocar em arquivos se a base divergir.
- Recusa com jogo aberto, quando aplicável.
- Backup único, sem sobrescrever backup existente.
- Conferência de md5 pós-instalação.
- Restauração automática em alguns pacotes se a conferência falhar.
- Restaurador byte a byte.
- Simulação offline de instalação, repetição e restauração antes de ir ao aparelho.
- Uma variável por vez durante a fase de diagnóstico, salvo mudanças independentes distinguíveis pelos sentidos.

No fechamento de 21/12, por decisão de teste final, vários pacotes já preparados foram aplicados em sequência na ordem segura, sem teste manual entre cada um. Nenhum instalador recusou. A ordem foi:

1. Resto planificado.
2. Seamaps de Poseidon.
3. Legendas do jogo inteiro.
4. Remoção do balão de fundo.
5. Templo dos faunos.
6. Cachorros/FINDENEMY e classes esquecidas.

A ordem importava:

- Legenda antes do sem-balão, porque a legenda pré-contava 258 textos em inglês.
- Legenda e sem-balão antes dos clones de faunos/cachorros, para os clones nascerem traduzidos e sem balão.
- Complemento de classes e pacote de cachorros foram fundidos para evitar sobreposição e recusa do segundo instalador.
- A pré-checagem da legenda foi corrigida para aceitar a fonte com acento já instalada.

---

## 11. Estado atual em teste manual

Relatos mais recentes em hardware:

- Dion e floresta de Artemis com lag mais um pouco reduzido após menu menor.
- Floresta com engasgo leve quando muitos animais estão em cena, muito melhor que antes.
- Dion com lag residual principalmente perto do fogo junto ao barco, na parte inferior esquerda, perto da água.
- Som sem diferença percebida após pré-aquecimento.
- Jogo iniciado do começo com entrada e saída de salas quase instantâneas, quase sem carregamento perceptível.
- Sonda recente: RSS de 383 MB, swap zero, textura viva de 146,6 MB.
- Plantas ainda podem engasgar ao quebrar, mesmo com efeito de folhas zerado.
- Coleta automática de armadura ainda produz pequeno engasgo.
- Vídeo conferido em 21/12: créditos e abertura tocam normalmente; reiniciar missão volta direto à fase sem chamar a abertura, porque só existem dois vídeos no jogo inteiro (`opening_720p.ogv` e `credits_720p.ogv`) e nenhum vídeo por missão. O pacote de legendas não tocou em nenhum arquivo de vídeo.

Não se deve afirmar desempenho perfeito. O estado correto é: jogável, substancialmente mais leve, com engasgos residuais localizados e pendências de prova.

---

## 12. Pendências e riscos conhecidos

### 12.1 Vídeo de abertura/créditos (resolvido em 21/12)

**Estado:** resolvido, não era defeito.

Só existem dois vídeos no jogo inteiro, `Content/Videos/opening_720p.ogv` e `credits_720p.ogv`; nenhum dos 112 XML de nível referencia vídeo e não há vídeo por missão. Reiniciar uma missão retorna direto à fase, sem chamar a abertura — por isso o vídeo "não tocou" no reinício. Conferência em hardware em 21/12: créditos pelo menu tocaram normalmente e, ao reiniciar o jogo, a abertura tocou. Os arquivos de vídeo no aparelho têm tamanho idêntico ao depot e data anterior ao pacote de legendas, que não tocou em nenhum caminho de vídeo.

Pendência real restante: os dois vídeos são arquivos fechados com narração e legenda queimada em inglês. Traduzir exige queimar legenda em português no vídeo ou dublar a narração — trabalho separado, fora do pacote de legendas. A transcrição e tradução da narração da abertura já foram feitas.

### 12.2 Efeito de coleta automática de armadura

Itens envolvidos:

- `armour-helmet`: restaura 25.
- `armour-thorax`: restaura 75.
- `armour-strip`: restaura 10.

Eles são coletados ao tocar e usados imediatamente. O efeito visual vem do código, usando `repair-burst` e `repair-burst-small`, com som `Pickup_ArmorCloth`. O mesmo burst serve ao martelo de reparo.

Estado conferido no aparelho:

- Efeito ainda ligado.
- Já está na variante de efeitos a 25%.
- Orçamentos aproximados: 20 partículas no burst principal e 11 no pequeno, contra 3.000 + 3.000 no original.
- Não foi zerado como alguns efeitos de loot.

Um pacote para zerar o burst foi preparado, mas a direção atual é manter o efeito visível e torná-lo menos pesado, não removê-lo. Como o número de partículas já é baixo, o engasgo pode vir de:

- desenho aditivo grande na Mali-G31;
- criação da entidade;
- carregamento do XNB na primeira coleta da sessão;
- estreia do som em streaming;
- lógica de reparo e atualização de HUD;
- coincidência com o pacote de morte do inimigo no mesmo quadro.

Teste discriminador sugerido:

- Primeira coleta da sessão versus coletas seguintes.
- Coleta parado depois da luta versus no meio da luta.
- Comida/cura coletada ao passar também engasga?
- Martelo de reparo, que usa o mesmo burst, engasga igual?

### 12.3 Pacote de teste não reproduz o estado sozinho

Este é o maior risco de distribuição.

O pacote publicado anteriormente contém instruções e estrutura do port, sem arquivos do jogo. Porém:

- Launcher e shim compilado atuais só existem no aparelho de referência.
- A cópia local antiga do launcher é anterior a coleta, pré-aquecimento e menu menor.
- O `gamedata/` do aparelho não é depot puro; é depot mais texturas convertidas, XMLs editados e patches de streaming.
- Um testador com depot puro não reproduz automaticamente o estado testado apenas copiando arquivos para `ports/apotheon/gamedata/`.

Para fechar:

1. Extrair do aparelho, somente leitura e com jogo fechado:
   - `Apotheon.sh` atual;
   - shim fake640 v12 compilado;
   - configurações de FPS, coleta e pré-aquecimento;
   - configuração dmix;
   - capa usada no aparelho;
   - md5 de cada arquivo.
2. Fechar receita aplicável sobre os arquivos do próprio testador:
   - conversão ASTC e cortes por família;
   - patches de streaming sobre o executável do testador;
   - edição no lugar de XMLs de personagens e níveis;
   - legenda e sem-balão;
   - pré-checagem de md5 e recusa sem tocar se a base divergir.
3. Validar a receita sobre cópia limpa do depot e comparar o resultado com o estado do aparelho por contagem e md5.
4. Montar pacote novo, publicar, conferir nome/tamanho/link e só então remover o pacote antigo.

Enquanto isso não fechar, qualquer distribuição deve dizer explicitamente a limitação, em vez de prometer reprodução completa.

### 12.4 Provas de fase ainda pendentes

- **Poseidon:** barco, mapa do mar, ilha do cavalo, castelo que enche, objetos flutuando e cena do gigante.
- **Acrópole:** fase considerada pesada, com muitos personagens, itens e salas; pode superar Ágora e Dion. Medir com sonda e teste manual.
- **Artemis completa:** caça, templo dos faunos após desencontro e travessia com muitos animais.
- **Casa dos cachorros:** repetir sequência com cachorros vivos após pacote fundido.
- **Viagem rápida:** houve um travamento histórico em tela preta ao viajar de Artemis para Ágora, com perda de progresso. A causa não foi estabelecida. Salvar antes de viagem rápida continua sendo recomendação de teste.
- **Compatibilidade:** DarkOS for Clones e DarkOS RE ainda não foram provados com este estado final.

### 12.5 Itens fora do fechamento

- Dublagem em português: amostras rejeitadas, nada instalado.
- Menu, itens, objetivos e dicas em português. (Placas do tutorial já traduzidas.)
- Legenda/dublagem dos vídeos de abertura e créditos.
- Cenário a 1/4: amostra pronta, sem veredito visual.
- GameObjects em ASTC com `GetData`: rota gerenciada não validada.
- Porta mais pesada para reduzir deslocamento por móveis: pacote preparado, opcional, não instalado.
- Desencontro de repetição de gestos: pacote preparado, não instalado.
- Fumaça mais preta/contínua.
- Chama da tocha em ambiente fechado.
- Luz opaca perto de parede.
- Regra de humanos não enxergarem no escuro: investigada e descartada. A regra não existia no jogo original; detecção é por distância, linha de visão e audição, sem campo de luz/escuridão nos personagens.

### 12.6 Versão de segurança

Existe uma versão de segurança antiga, anterior a várias etapas. A atualização da versão de segurança para o estado atual foi proposta, mas não consta como concluída. Antes de distribuir, deve-se decidir explicitamente qual estado é a base boa congelada e registrar seus md5s.

---

## 13. Abordagens testadas e descartadas

Para evitar repetição em revisão:

- Iluminação completa: não corrigiu cintilação e piorou fogo.
- Prefilter de junções: corrigiu linhas, removido por peso percebido.
- Período de áudio 2048 e buffers dmix maiores: quebraram entrada/comportamento.
- SDL dummy, shim de pacing/null e PulseAudio do sistema: rotas instáveis ou inadequadas.
- Reduzir dimensão de atlas de personagem: quebra posicionamento.
- Reduzir dimensão de GameObjects sem compensação: quebra tamanho e física.
- Comprimir mais animais da floresta: ganho de dezenas de KB, sem efeito no gargalo.
- Patch manual de IL sem validação formal: duas falhas em hardware, suspenso.
- Aprofundar voz de dublagem artificialmente: metalização.
- Aumentar pausas da dublagem copiando o inglês: leitura mais robótica e ênfase errada em português.
- Remover personagens/animais para ganhar desempenho: rejeitado por decisão de projeto; reduz-se custo, não população.
- Remover modos online/arena apenas por espaço: rejeitado; arquivos permanecem para possível uso em hardware maior.

---

## 14. Perguntas específicas para revisão técnica

1. **Vídeo:** qual a melhor rota para legendar/dublar os vídeos fechados de abertura e créditos sem quebrar a reprodução no FNA deste ambiente?
2. **Cascata:** existe forma segura, sem patch manual frágil de IL, de limitar recálculos de caminho por quadro ou adiar apenas o caminho mantendo alerta/fala imediatos?
3. **Alvo inacessível:** como impor espera após tentativas repetidas sem caminho sem alterar comportamento de forma perceptível?
4. **GC:** os parâmetros atuais de Mono são adequados para heap, nursery e limite suave neste hardware, ou há configuração melhor comprovada em ports FNA semelhantes?
5. **ASTC/GetData:** há rota validada para interceptar `GetData<UInt32>` e converter ASTC para RGBA sob demanda sem custo permanente?
6. **Coleta de armadura:** com apenas cerca de 20 partículas, qual custo restante é mais provável e como medi-lo sem sonda de quadro?
7. **Pré-aquecimento:** incluir `Voices.xwb` vale o custo de leitura em fundo, ou há forma melhor de estrear cues de gesto?
8. **Reprodutibilidade:** a receita de conversão está completa o bastante para um testador partir do depot puro e chegar ao mesmo estado, com recusa segura se a base divergir?
9. **Poseidon/Acrópole:** algum custo conhecido dessas fases não aparece em Dion, Ágora e Artemis?
10. **Compatibilidade:** que diferenças entre variantes de sistema podem afetar Mono, ALSA/dmix, ASTC ou permissões do launcher?

---

## 14.1 Enumeração de bugs e defeitos pequenos conhecidos

Lista consolidada para revisão um a um, inclusive os itens de acabamento visual (“perfume”) que foram deliberadamente deixados para depois do desempenho. “Pequeno” aqui não significa resolvido: significa localizado, sem bloquear o jogo inteiro, salvo indicação contrária.

1. **Tocha em lugar fechado brilha, mas a chama não acende/aparece.** Ao pegar a tocha no apotecário, ela permanece visualmente apagada lá dentro, embora produza claridade; ao sair para área aberta, a chama aparece, e continua acesa ao voltar. Em ambiente fechado, portanto, há luz/claridade sem fogo visível; em ambiente aberto, o comportamento é normal. Causa não isolada. Hipóteses ainda não provadas: interação da luz zero com contraste/blend aditivo da chama contra parede clara. Não foi afirmado que a sala seja “escura” nos dados; pelo contrário, o apotecário não tem zona de escuridão e a luz ambiente cobre a região.
2. **Luz opaca perto da parede acompanhando o personagem.** Mesmo sem tocha, aparece uma claridade opaca ao redor do personagem quando ele passa perto de certas paredes, acompanhando seu movimento. Origem, custo de desenho e relação com a luz zero ainda não foram isolados.
3. **Fumaça em grupos, com intervalo, e quase invisível contra parede quente.** O fluxo leve atual libera a fumaça em grupos de aproximadamente 12 partículas, com pausa perceptível entre grupos. Contra parede quente/clara ela quase some. O pedido registrado é fumaça mais preta e mais contínua, sem reintroduzir lag. É acabamento visual, depois da fluidez de combate.
4. **Plantas quebráveis ainda engasgam ao quebrar.** O efeito de folhas já está zerado no aparelho e o instalador de redução recusou por isso; logo, o engasgo restante não é esse efeito. Suspeitos: quebra do corpo físico derivado do alfa, estreia do som `fx_break_plant`, criação do ingrediente que cai e coincidência com outros custos do quadro. A sonda atual não mede custo de CPU por quadro, portanto não fecha a causa.
5. **Cascata de ativação residual.** Quando um ser percebe o jogador, alerta, fala/voz, corneta, cálculo de caminho e ataque/fuga coincidem. O desencontro de procura e o pré-aquecimento melhoraram, mas ainda há engasgo leve na floresta com muitos animais em cena e em Dion principalmente perto do fogo junto ao barco, na parte inferior esquerda, perto da água. Passar duas vezes pelo mesmo trecho na mesma sessão engasgou igual, indicando custo repetido de caminho/GC, não só estreia de som/JIT.
6. **Alvo inacessível pode gerar recálculo repetido (“bayblade”).** Personagens que veem o jogador mas não conseguem alcançá-lo — cachorros sob o teto na casa04, guardas diante de lugar acessível só escalando — recalculam caminho repetidamente. O pacote de desencontro espalha o pico, mas não baixa o preço de um recálculo nem remove a aceleração da nova tentativa quando o personagem está parado contra a parede. A ideia de esperar após cinco tentativas sem caminho exigiria código e não foi implementada. Save e viagem rápida são intocáveis ao aliviar esse custo.
7. **Viagem rápida com tela preta e perda de progresso (histórico, causa não estabelecida).** Em 20/12, viagem rápida de Artemis em direção à Ágora travou em tela preta, com processo vivo e CPU alta, e o progresso não salvo foi perdido. Não há prova de que streaming de áudio, coleta ou qualquer pacote específico tenha causado. Recomendação de teste continua sendo salvar antes de viagem rápida. Este é o item pequeno na frequência, mas grave no impacto.
8. **Coleta automática de armadura com lagzinho.** Capacete, peitoral e tira de armadura são coletados ao tocar e usados na hora; o efeito `repair-burst`/`repair-burst-small` continua ligado, já a 25% (cerca de 20 + 11 partículas, contra 3.000 + 3.000 no original). Mesmo assim há pequeno engasgo. Um pacote leve, mantendo faíscas e zerando só os quads aditivos grandes (anéis/brilho), foi preparado e não instalado; a direção é manter o efeito visível e menos pesado, não removê-lo. Discriminador pendente: primeira coleta da sessão versus seguintes, parado versus no meio da luta, cura/comida ao passar e martelo de reparo (mesmo burst).
9. **Linhas/costuras do cenário pulsam ou desaparecem.** Parte do comportamento também existe na referência em hardware maior. O prefilter de junções corrigiu o desaparecimento, mas foi removido no mesmo dia por sensação de peso/engasgo (“nada pode pesar”); restou a pulsação.
10. **Móveis parecem atravessar portas.** Três mecanismos foram separados: (a) pedaço de móvel quebrado atravessa por desenho do original, sem correção de dados; (b) porta destrancada é dinâmica e leve (massa 10) e móvel pesado/explosão/luta a desloca para dentro da parede, gerando a impressão visual de atravessar — pacote de porta mais pesada (massa 50) preparado, opcional, não instalado; (c) porta de troca de fase é só desenho, sem sólido, por desenho do original.
11. **Estreia de voz de gesto continua podendo custar no quadro de ativação.** Tirar o balãozinho removeu desenho de texto, mas manteve voz e animação; as vozes de gesto vivem em `Voices.xwb`, que ficou fora do pré-aquecimento atual (que lê Wave Bank + Vocals_Action). Incluir Voices custaria cerca de três segundos a mais de leitura em fundo e exige teste de ouvido.
12. **Repetição sincronizada de gestos.** 129 gestos não têm `NextGestureRandom`, o que pode sincronizar repetições da mesma classe (guardas, ninfas, sombras). Pacote de desencontro de repetição foi preparado e não instalado; não remove fala, texto nem personagem.
13. **Vídeos em inglês, sem legenda em português.** Abertura e créditos tocam normalmente, mas são arquivos fechados com narração e legenda queimada em inglês. A legenda do jogo não entrou no vídeo. Traduzir exige queimar legenda no vídeo ou dublar a narração. A transcrição/tradução da abertura já existe.
14. **Textos fora da legenda ainda em inglês.** Menu dentro do executável, itens, objetivos e dicas não foram traduzidos. As placas do tutorial foram traduzidas e instaladas (17/17). Menu em português exige patch sobre o executável atual, sem reverter os patches de streaming.
15. **Dublagem em português não instalada.** Amostras foram rejeitadas por falta de emoção/interpretação, vozes felizes demais, metalização ao aprofundar e leitura robótica ao copiar pausas do inglês (a fonética e a ênfase do português são diferentes). A primeira amostra foi a melhor. Decisão registrada: sem atuação convincente, fica só legenda.
16. **Provas de fase e compatibilidade ainda abertas.** Poseidon completo (barco, mapa do mar 5×5, ilha do cavalo, castelo que enche por válvulas, objetos flutuando, gigante), Acrópole (muitos personagens/itens/salas, possivelmente mais pesada que Ágora e Dion), templo dos faunos e casa dos cachorros após os pacotes de 21/12, e compatibilidade com DarkOS for Clones e DarkOS RE ainda precisam de prova em hardware.
17. **Pacote de teste não reproduz sozinho o estado do aparelho.** O pacote publicado é só o port com instruções; faltam launcher/shim/configurações atuais extraídos do aparelho e a receita de conversão fechada e validada sobre depot puro. Sem isso, testador com depot puro não chega ao mesmo estado apenas copiando para `ports/apotheon/gamedata/`. Este é o maior risco de distribuição, embora não seja um bug dentro do jogo.
18. **GameObjects/ASTC sem rota validada.** `statue-poseidon` e `pediment-small-relief01` e a família de mesas/objetos não podem encolher sem quebrar tamanho/física; `GetData` em ASTC falha no FNA gerenciado antes da camada nativa do shim. A rota provável é interceptação gerenciada de `GetData<UInt32>` convertendo ASTC→RGBA sob demanda, não validada offline por falta de compilador C# no ambiente.
19. **Cenário a 1/4 sem veredito visual.** Amostra para Dion e floresta preparada e não instalada; ganho residente estimado menor que 1 MB por fase e sem atacar CPU. Só entra se o borrão for aceito em teste manual, família a família.
20. **Versão de segurança antiga.** A base boa congelada é anterior a várias etapas; atualizar a versão de segurança para o estado atual foi proposto e não consta como concluído. Antes de distribuir, congelar explicitamente o estado bom e registrar md5s.

---

## 15. Conclusão técnica

O port saiu de um estado com swap alto e memória próxima do limite para um estado com RSS recente na faixa de 380–395 MB, swap zero ou próximo de zero, carregamento rápido entre salas e lag residual concentrado em ativação de personagens e eventos específicos.

As decisões estruturais mais importantes foram:

1. Streaming dos três bancos de áudio fixados na RAM.
2. Luz zero e efeitos a 25%.
3. Planificação de texturas do jogo inteiro com compensação de escala.
4. Coleta somente em transição de sala.
5. Pré-aquecimento de bancos de combate.
6. Trava de apresentação em 30 FPS.
7. Desencontro de procura e de casos sincronizados específicos.
8. Remoção do balão de fundo sem remover diálogo importante.
9. Legendas completas em português.

Antes da distribuição ampla, os bloqueios reais são a reprodutibilidade do pacote de teste e as provas de Poseidon/Acrópole/compatibilidade. O episódio do vídeo foi resolvido em 21/12 (não há vídeo por missão; abertura e créditos tocam). O efeito de coleta de armadura é um refinamento de fluidez, não um bloqueio estrutural, mas deve ser medido com o teste discriminador descrito acima.

---

## 16. Adendo — noite de 21/12/2026 (sequência final)

Depois da conclusão acima, foi aplicada, um item por vez e com teste na
mão entre eles, a sequência sugerida por documento de revisão do Bruno
Alves. Registro do resultado de cada item:

1. **NoLighting: testado e rejeitado.** Cenário do boticário todo aceso,
   chama da tocha continuou sem aparecer em lugar fechado e o engasgo de
   Dion perto do barco/fogo ficou igual. Revertido; o launcher força
   `<NoLighting>false</NoLighting>`. Sonda do teste entre 300 e 334 MB,
   swap 0: o engasgo restante é CPU da cascata com fogo, não memória. O
   item 1 da enumeração de defeitos (tocha sem chama) segue aberto.
2. **Trava de recuperação do FNA 500 → 50 ms: aprovada.** É a alteração
   que mais mudou a sensação: o congelamento longo de recuperação quando
   muitos seres ativam juntos virou câmera lenta curta. Sessão de 22 min
   com maior engasgo de 238 ms e só 3 quadros acima de 200 ms.
3. **Espera de recálculo de caminho 0,1 → 0,02: instalada**, contra o
   "bayblade" do item 6 da enumeração. Sem medição isolada; a decisão de
   baixar o tempo de procura dos humanos (cerca de 13 s para 6 s) continua
   pendente e é separada deste pacote.
4. **Shim `fake640` v13 com vblank: instalado, com ressalva.** Na sessão
   da floresta o log registrou `VBLANK ioctl falhou, trava por relogio`,
   ou seja, o vblank não estava ativo e valeu a trava por relógio da v12.
   Investigar por que o ioctl falhou antes de atribuir ganho ao vblank.
5. **Cache de textura no `GetData`: instalado.** Gerado com Mono.Cecil
   sobre o executável já com a espera de caminho; conferência offline
   mostrou só `AddEntity` alterado, com 2 chamadas de `GetData`
   redirecionadas para leitura em cache, e instalador/restaurador
   simulados byte a byte antes. Floresta depois do cache: RSS de
   385–398 MB, swap do jogo 0, maior engasgo de 124,8 ms, 6 quadros acima
   de 100 ms e nenhum acima de 200 ms; coleta de itens sem engasgar
   tanto. Isso responde em parte à pergunta 5 da seção 14 para o caminho
   de coleta, sem validar a rota ASTC→RGBA sob demanda do item 18.

Sensação na mão depois do conjunto: jogo completamente jogável, câmera
lenta mal perceptível no controle, mesmo com FPS numérico baixo em cena
pesada (floresta 12–13, Ágora 16–18 com pior 1% perto de 11, Dion 15–16)
e aparelho quente (81–82 °C na sonda, tela quente). Julgar cena pesada
com o aparelho frio.

Observação em aberto: numa mesma sessão apareceram um fauno vivo só com
as pernas, que se despedaçou ao ser morto por um lobo, e um cervo morto
completamente desconjuntado. Vblank e espera de caminho não explicam
corpos; a câmera lenta do FNA pode só tornar a física original mais
visível. Critério combinado: 2 ocorrências em sessão longa apontam para
o jogo original; 3 ou mais por sessão, ou fauno vivo pela metade
repetido, vira defeito a caçar, com foto/vídeo.

Encerramento: o trabalho pesado foi dado por encerrado nesta versão, que
é a referência e praticamente a final; daqui em diante só correção de
defeito e acabamento direto sobre ela. Para quem já tinha instalado o
pacote da tarde de 21/12 foi montado um arquivo de atualização só com o
delta da noite (3 arquivos, instalador com conferência de md5 da base,
backup único e restaurador, simulado fora do aparelho). Esse arquivo não
é publicado neste repositório porque contém `FNA.dll` e `Apotheon.exe`
modificados; aqui ficam documentação e medições. Seguem abertas as
provas de Poseidon completo, Acrópole (ainda não alcançada no save de
referência) e compatibilidade com DarkOS for Clones e DarkOS RE.
