# Linha do tempo técnica — defeitos, correções, ganhos e origem

Registro cronológico do port manual de **Apotheon** para o R36S (RK3326,
Mali-G31, aproximadamente 895 MB de RAM, painel 640×480, dArkOS), de
10 a 21 de dezembro de 2026.

Este repositório contém apenas documentação e mídia de teste. **Não contém
arquivos do jogo**, executável modificado, texturas convertidas nem bancos de
áudio. Para reproduzir o port é necessária uma cópia legal própria do jogo.

## Como ler os ganhos

- **Medido** significa número obtido por sonda, log, censo de arquivos ou
  comparação antes/depois no aparelho.
- **Relatado em teste** significa sensação de fluidez, legibilidade ou som
  avaliada manualmente no mesmo trecho.
- Nem toda correção tem ganho de FPS isolado. Algumas removem crash, pressão
  de memória, custo de estreia ou trabalho repetido; nesses casos o ganho é
  descrito pelo efeito realmente observado, sem inventar porcentagem.
- A ordem de trabalho adotada foi: primeiro o que travava o jogo inteiro
  (memória, cascata de ativação e coleta), depois defeitos de salas
  específicas e, por último, acabamento visual.

## Tabela cronológica

| Data | Defeito ou gargalo encontrado | Correção técnica aplicada | Ganho observado | Origem da técnica ou da pista |
|---|---|---|---|---|
| 10/12 | O jogo não tinha caminho nativo conhecido no R36S; dependências Steam impediam a abertura. | `Apotheon.exe` em IL .NET executado no Mono 6.12 ARM64, bibliotecas FNA3D/FAudio ARM64 do ambiente FEZ e stub de Steamworks devolvendo sucesso às chamadas de inicialização. | Menu abriu, campanha carregou `village-act1` e o som apareceu. Base jogável criada. | Ports FNA/Mono da biblioteca, especialmente FEZ; documentação e kit de Bruno Alves; padrão PortMaster/NextOS. |
| 10/12 | Mali-G31 sem DXT; texturas viravam RGBA e o jogo morria por memória. | Conversão inicial de 2.477 texturas para ASTC 4×4. | Entrada na fase deixou de morrer por falta de memória. | Conversão ASTC usada em ports para Mali; investigação das famílias de textura do próprio jogo. |
| 10–15/12 | ASTC agressivo em tudo quebrou renderização; texhalf deixou personagem invisível. | Separação por família: atlas, personagem, fonte e menu preservam dimensão; compressão varia conforme o uso. | Renderização recuperada sem voltar ao peso RGBA. | Testes controlados e censo de como cada família é desenhada. |
| 11–15/12 | Jogo abria áudio duas vezes e a segunda abertura colidia. | ALSA `dmix` contido na pasta do jogo, SDL2 do sistema e launcher fechando/restaurando o EmulationStation. | Som estável sem alterar arquivos de sistema; fechar o EmulationStation libera cerca de 230 MB. | Padrão de launcher FNA/Mono de PortMaster/NextOS e referências da biblioteca. |
| 16/12 | Menu azul e cores trocadas. | Prova offline de que XNB Color é RGBA, não BGRA; reconversão de 2.374 texturas. | Cores originais restauradas. | Decodificação ASTC e comparação de médias de cor com o original. |
| 16/12 | Controle respondia no menu, mas não na campanha. | Correção de `GamepadMode` no config salvo. | Controle voltou e persistiu. | Comparação de configuração e teste de uma variável. |
| 16/12 | Crash ao quebrar escudo/arma; barris, alavancas e itens invisíveis. | Família `GameObjects` voltou ao formato original sem ASTC: 275 texturas e depois 248 arquivos restantes. | Quebra sem crash e objetos interativos visíveis. | Leitura do caminho `TextureGeom`, que lê pixels da textura para gerar pedaços. |
| 16/12 | Fundo quadruplicado após texhalf nos Brushes. | Brushes em tamanho cheio com ASTC 8×8; regra de conferir a escala de desenho antes de cortar dimensão. | Fundo único, payload semelhante ao texhalf: 28,48 MB contra 28,41 MB em 677 peças. | XMLs das fases: desenho fixo a 24 px por unidade de mundo com repetição. |
| 17/12 | Fogo da vila engasgava ao entrar no campo de visão. | Censo de partículas e corte do teto de memória dos emissores de fogo, Budget 5.000→500 no pacote aprovado. | Melhora perceptível perto das chamas; pacote alternativo que cortava liberação piorou e foi revertido. | Diagnóstico em teste manual e censo dos 170 efeitos. |
| 17/12 | HUD enorme ou rasterização grande demais para combate. | Shim `fake640`: superfície lógica 1280×720, desenho real 640×360 e apresentação no painel. | Um quarto dos pixels rasterizados, HUD discreto, roda do zodíaco inteira e diálogo legível. | Ideia observada em Well Dweller e Crypt Custodian: layout grande, desenho pequeno. |
| 17/12 | Partículas e névoa com teto excessivo. | Limpa de 421 emissores acima do teto; Budget total 1.253.594→228.094. | Redução de 82% no orçamento total de partículas. | Censo offline dos efeitos e teste de sensação. |
| 18/12 | Iluminação dinâmica consumia cerca de 17 passes e aproximadamente 14,8× a área da tela por quadro. | Luz dinâmica desligada no shim; alvos de luz em 4×4 e draws/blits ignorados. | Maior salto inicial de fluidez; cena legível e tocha ainda iluminando/pulsando. | FEZ no mesmo aparelho já usa iluminação desligada como base. |
| 18/12 | Névoa, relevo e texturas de luz continuavam custando sem serem lidos com a luz desligada. | Névoa zero, bumpmaps mínimos, texturas de luz mínimas e cortes invisíveis. | Swap acalmou de 129→186 MB em menos de um minuto para 26→44 MB naquela etapa; memória livre subiu. | Consequência direta da luz zero: remover o que nenhum passe lê. |
| 18/12 | Jogo seco demais com todas as partículas zeradas. | Efeitos essenciais restaurados a 25%, com piso mínimo para a chama da tocha. | Fogo, faísca, energia e cura voltaram sem recuperar o custo integral. | Diagnóstico pelado seguido de restauração seletiva. |
| 18/12 | Conversão de áudio 44.100→48.000 Hz nas duas aberturas. | Áudio leve a 44.100 Hz, `dmix` período 1024 e buffer 8192. | Som aprovado de ouvido e menos trabalho invisível de CPU. | Fontes do jogo já são 44.100 Hz; variantes maiores de período/buffer foram testadas e revertidas. |
| 19/12 | HUD, minimapa e atlas ainda pesados; mapa automático e papel de alerta custavam sem ajudar na tela pequena. | HUD/minimapa reduzidos, atlas ASTC 8×8, mapa automático desligado, papel de alerta fora e prompt de interação corrigido. | Interface legível no painel e menos memória residente. | Amostras aprovadas em Dion e replicação controlada. |
| 19/12 | Cenário da primeira fase ainda grande; personagem se misturava à parede. | Cenário pela metade com compensação de escala, itens ampliados na apresentação, contraste e borda fina do personagem. | Separação visual aprovada; linhas do chão ficaram mais finas. | Receita de metade da dimensão + escala ×2, julgando borrão no aparelho. |
| 19/12 | Heap aparentemente inexplicável e pressão de swap. | GC mais apertado e sonda residente de memória/textura. | RSS caiu de cerca de 725 MB para 656 MB naquela medição; swap de pico observado para 68 MB. | Ajuste Mono/GC e medição contínua, sem mudar número de personagens. |
| 19/12 | Botões não correspondiam ao layout usado em controle maior. | Mapeamento final: pulo B, rolamento A, interagir Y, néctar X, ataque R2, escudo L2, mão secundária L1 e lançar R1. | Menos erro de comando em teste; placas do tutorial depois foram alinhadas ao mesmo mapa. | Comparação direta com Steam Deck. |
| 20/12 | Fragmentação e retenção de memória do alocador. | `MALLOC_ARENA_MAX=2`, `MALLOC_TRIM_THRESHOLD_=131072` e `MALLOC_MMAP_THRESHOLD_=131072`. | Dion e Ágora mais macios em teste. | Técnica observada em Bastion/FEZ e confirmada em launchers da biblioteca. |
| 20/12 | Três bancos XACT eram lidos inteiros e fixados na RAM: Ambient, Wave Bank e Vocals_Action. | Construtores alterados para streaming, um banco por etapa, preservando tamanho do executável e dos métodos. | Aproximadamente 326 MB fora da RAM fixa; memória do jogo caiu de cerca de 757 MB para 440 MB na etapa medida e swap de 276 MB para 0. | Leitura de IL/construtores XACT; pista geral de streaming em ports FNA/PortMaster. Foi o maior ganho de memória do projeto. |
| 20/12 | Minimapas restantes, Brushes de outras fases, luz e estátuas ainda fora da receita de Dion. | Replicação: 110 minimapas para 1/8 ASTC 8×8, 98 arquivos de Brushes restantes, 7 texturas de luz pela metade e amostra de estátuas. | Receita aplicada ao restante alcançável; ganho residente pequeno por fase, mas menor custo de entrada e fast travel. | Censo global: texturas são compartilhadas entre níveis, então a compensação precisa alcançar todos os XMLs afetados. |
| 20/12 | Quinze pássaros comuns da floresta faziam varredura sincronizada e participavam da cascata de fuga. | `CharacterCheckTime` do pássaro comum de 0,25 s para 1 s, sem tocar nos três animais lendários de caça. | Floresta melhorou em teste; nenhum animal foi removido. | XML da classe e leitura do laço `CheckForCharacters`; o pássaro comum foge por audição/dano/contágio e não usa aquela varredura para foco. |
| 20/12 | Ritmo irregular de apresentação. | Trava de apresentação a 30 FPS no shim, lógica interna mantida e espera sem queimar CPU. | Ritmo mais constante no restante do jogo; não curou sozinha a queda da cascata. | Skul e Tails of Iron como referência de ritmo constante; 30 divide uniformemente a tela de 60 Hz. |
| 20/12 | Ao ver o jogador, vários seres ativavam alerta, fala, caminho e ataque no mesmo quadro. | Tempos de procura desencontrados por classe entre 0,19 e 0,31 s, média 0,25 s, em 210 classes instaladas. | Melhorou a floresta, sem deixar inimigos “zumbis” e sem reduzir quantidade de seres. | Diagnóstico de cascata em teste repetido no mesmo trecho; duas passagens travaram igual, provando custo repetido, não só estreia de som/JIT. |
| 20/12 | Patch manual de IL para espalhar cálculo de caminho quebrou a entrada em fases. | Restauração imediata do executável bom e suspensão de remendo manual de IL. | Regressão removida; rota substituída por dados XML e shim nativo. | Falhas `InvalidProgramException` registradas; método de backup/md5/restaurador. |
| 20/12 | Cachorros viam o jogador no teto, não alcançavam e recalculavam caminho sem parar. | Classes esquecidas e trio da casa04 desencontrados; mecanismo `FINDENEMY` documentado. | Pacote instalado no fechamento; prova final da sequência ficou para teste manual. | Teste discriminador: matar os cachorros antes de pegar o martelo eliminou a trava; leitura do handler de alvo perdido. |
| 20/12 | Templo dos faunos: 21 fauns compartilhavam o mesmo tempo de procura. | Cinco tempos de procura distribuídos entre os 21, média preservada. | Pacote instalado; redução do pico sincronizado esperada, sem remover fauns. | Censo da sala e comparação das classes. |
| 20/12 | Plantas quebráveis ainda engasgavam ao quebrar. | Investigação mostrou efeito de folhas já zerado; pacote de partículas recusou instalar por já estar zero. | Evitou mudança inútil; suspeitos restantes são corpo físico, som, drop e coincidência de quadro. | Censo dos pods, efeito `flora-explosion` e conferência de md5 no aparelho. |
| 21/12 | Coleta de lixo podia cair em momento ruim e memória de transição ficava retida. | Coleta somente após transição de sala assentar, com `malloc_trim`, cooldown e chave para desligar. | Retornos medidos de aproximadamente 32 MB e 22 MB nas primeiras trocas; carregamento Ágora→Artemis mais rápido e com menos engasgo relatado. | Assinatura de carregamento detectada pelo shim: explosão de upload de textura ou pausa longa, seguida de quadros calmos. |
| 21/12 | Primeiro som de combate lia do cartão dentro do quadro de ativação. | Pré-aquecimento em segundo plano de Wave Bank e Vocals_Action após o carregamento assentar, com limite de taxa. | 110,5 MB lidos em cerca de 5,5 s, zero falhas; nenhum som foi alterado por construção e o teste de ouvido não percebeu diferença. | Bancos ADPCM pequenos: custo dominante é latência de leitura, não decodificação. Vozes de gesto em `Voices.xwb` ficaram fora dessa etapa. |
| 21/12 | Menu/splash grandes permaneciam residentes. | Telas de menu/splash menores, 19 arquivos conferidos. | Menos memória e carregamento mais leve; não ataca cascata de CPU. | Censo de texturas de apresentação. |
| 21/12 | Nem todo o jogo estava comprovadamente na mesma receita. | Censo de 112 níveis e fechamento: resto planificado, seamaps de Poseidon, legendas, balões de fundo fora, faunos, cachorros/classes esquecidas. | Receita fechada para texturas soltas seguras; 113 minimapas em 1/8; 27 arquivos de seamaps conferidos. | Planificação global por família, não por sala isolada. |
| 21/12 | Diálogos em inglês e balões de fundo ilegíveis na tela pequena. | Legendas PT-BR arcaicas para diálogos/gestos e remoção de 251 textos de balão de fundo em 41 arquivos, mantendo voz, animação e diálogos importantes. | Conversa importante legível; some a caixinha ilegível e seu desenho por quadro durante combate. | Separação estrutural entre `<Text>` de gesto e `<Dialog>` importante; guardas, lojas e personagens únicos preservados. |
| 21/12 | Placas do tutorial continuavam em inglês. | 17 placas traduzidas recompondo títulos com letras das próprias placas originais, ASTC 8×8 e botões intactos. | 17/17 arquivos conferidos por md5. | Transplante de glifos da fonte grega original; palavras escolhidas só com letras doadoras existentes. |
| 21/12 | Vídeo de missão parecia não tocar após legendas. | Investigação provou que só há vídeos de abertura e créditos; reiniciar missão não chama vídeo. Abertura e créditos foram testados e tocaram. | Nenhuma correção necessária; pendência encerrada sem mexer nos vídeos. | Censo de `Content/Videos`, chamadas `PlayVideo` e log de entrada direta na fase. |
| 21/12 | Coleta automática de armadura ainda dá pequeno engasgo. | Efeito já estava a 25%; pacote leve preparado reduzindo grandes quads aditivos sem remover faíscas. | Não instalado por decisão de teste; ganho ainda não medido. | Censo de `repair-burst`: Budget 20/11 contra 3.000/3.000 original; suspeitos restantes incluem criação de entidade, som e HUD. |

## Medições de fechamento

Valores de sonda em teste manual, úteis como ordem de grandeza e não como
benchmark sintético:

| Momento | Memória do processo | Swap | Textura viva |
|---|---:|---:|---:|
| Antes do streaming completo, fim da sessão MALLOC | cerca de 757 MB | 276 MB | 190,2 MB |
| Floresta após streaming e desencontro | 440 MB | 0 MB | 161,0 MB |
| Dion após trava de 30 FPS | 356 MB | 0 MB | 129,6 MB |
| Após coleta em transição, floresta | 390 MB | 0 MB | 149,4 MB |
| Fechamento em 21/12, início de sessão | 383 MB | 0 MB | 146,6 MB |

A pasta instalada também foi limpa dos backups antigos depois da cópia de
segurança: de 3,8 GB para 1,1 GB no aparelho, liberando aproximadamente
2,7 GB do cartão. Isso é organização do cartão, não ganho de desempenho do
jogo.

## Noite de 21/12 — sequência final

| Etapa | Defeito | Correção | Ganho medido | Origem |
|---|---|---|---|---|
| NoLighting | Hipótese de custo de luz residual e tocha sem chama | Testado ligado e revertido | Nenhum: boticário todo aceso, chama igual, engasgo de Dion igual; sonda 300–334 MB, swap 0 | Documento de revisão do Bruno Alves |
| FNA 500 → 50 ms | Congelamento longo quando muitos seres ativam juntos | Trava de recuperação do FNA reduzida | Sessão de 22 min: maior engasgo 238 ms, 3 quadros acima de 200 ms; congelamento virou câmera lenta curta | Documento de revisão do Bruno Alves |
| Espera de caminho 0,1 → 0,02 | "Bayblade": alvo inacessível recalculando caminho sem parar | Espera entre recálculos reduzida no executável | Instalado e testado junto do conjunto; sem medição isolada | Documento de revisão do Bruno Alves |
| Shim v13 vblank | Ritmo da trava de 30 FPS por relógio | Espera de vblank do DRM com retorno automático ao relógio | Na sessão da floresta o ioctl falhou e valeu o relógio da v12; ganho da sessão não veio do vblank | Documento de revisão do Bruno Alves |
| Cache de textura GetData | Engasgo ao coletar item | Cache gerado com Mono.Cecil, só `AddEntity` alterado | Floresta: RSS 385–398 MB, swap 0, maior engasgo 124,8 ms, nenhum acima de 200 ms | Documento de revisão do Bruno Alves |

Resultado do conjunto na mão: jogo completamente jogável, câmera lenta
mal perceptível, FPS numérico baixo em cena pesada (floresta 12–13, Ágora
16–18, Dion 15–16) e aparelho quente a 81–82 °C segurando desempenho.
Trabalho pesado encerrado nesta versão; o arquivo de atualização do delta
da noite não entra neste repositório por conter binários modificados do
jogo.

## Técnicas por origem

- **FEZ:** bibliotecas ARM64 FNA/FAudio e luz dinâmica desligada.
- **Well Dweller e Crypt Custodian:** layout lógico grande com desenho real
  menor.
- **Bastion/FEZ e launchers da biblioteca:** variáveis `MALLOC_*` para conter
  fragmentação/retenção.
- **Charlie Murder/Dust:** invocação Mono agressiva
  `mono --ffast-math -O=all`, já presente no launcher.
- **Skul:** referência de ASTC, textura reduzida e alvo de 30 FPS.
- **Tails of Iron:** ritmo constante como critério, em vez de perseguir pico
  de FPS.
- **PortMaster/NextOS:** padrão de launcher FNA/Mono, fechamento do frontend
  e pista de bancos de áudio em streaming.
- **Bruno Alves:** kit de ports, catálogo e base que ajudou o jogo a chegar ao
  menu com som.
- **Investigação própria deste port:** RGBA contra BGRA, famílias que aceitam
  ou não texhalf, `GameObjects` sem ASTC, bancos XACT fixados, cascata de
  ativação, alvo inacessível em `FINDENEMY`, coleta em transição e
  pré-aquecimento de bancos.

## Defeitos pequenos ainda conhecidos

1. Tocha em ambiente fechado pode produzir claridade sem chama visível.
2. Luz opaca perto de parede pode acompanhar o personagem sem tocha.
3. Fumaça sai em grupos e pode ficar quase invisível contra parede quente.
4. Plantas quebráveis ainda engasgam, embora o efeito de folhas esteja zerado.
5. Cascata residual aparece com muitos animais na floresta e perto de fogo,
   barco e água em Dion.
6. Alvo inacessível pode recalcular caminho repetidamente.
7. Um fast travel histórico travou em tela preta e perdeu progresso; causa
   não estabelecida.
8. Coleta automática de armadura ainda engasga um pouco.
9. Linhas e costuras podem pulsar ou desaparecer; prefilter corrigia, mas foi
   removido por sensação de peso.
10. Móveis podem parecer atravessar portas por três mecanismos distintos do
    jogo original; pacote de porta mais pesada ficou opcional e não instalado.
11. Voz de gesto estreia de `Voices.xwb`, fora do pré-aquecimento atual.
12. Gestos sem aleatoriedade podem repetir sincronizados.
13. Vídeos de abertura/créditos, menu, itens, objetivos e dicas seguem em
    inglês.
14. Dublagem PT-BR foi testada em amostras e rejeitada por falta de
    interpretação; não está instalada.
15. Poseidon completo, Acrópole e compatibilidade com variantes de sistema
    ainda precisam de prova em hardware.
16. O pacote de teste sem arquivos do jogo ainda não reproduz sozinho, a
    partir de um depot puro, todo o estado do aparelho de referência; falta
    fechar a receita de conversão em instalador único.

## Método

Cada etapa seguiu investigação offline, hipótese, pacote pequeno com backup,
md5 e restaurador, teste no aparelho no mesmo trecho e registro do resultado.
Quando duas hipóteses seguidas falharam, o trabalho parou e mudou de rota.
Nenhum corte reduziu a quantidade de pessoas ou animais para ganhar
desempenho.
