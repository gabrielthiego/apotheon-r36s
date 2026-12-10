# Apotheon — diagnóstico preciso das texturas que quebram o village-act1
Data: 2026-12-10 ~16:05–16:15 -03. Somente leitura — NADA foi alterado no aparelho.

## Método (novo — corrige o erro da bissecção)

1. Log da última abertura do Gabriel (15:59, `log.txt`, 1.146 linhas, 532
   uploads): **zero erros do jogo** — só o ruído do launcher ("Failed to
   connect to user scope bus"). O jogo carregou 532 texturas e saiu
   16:00:41 pelo trap, sem crash.
2. Lista EXATA de texturas do nível: `Levels/village-act1.xml` (XML, 3,3 MB)
   tem 1.610 entradas `<TextureName>`, **238 únicas, todas em Brushes/**.
   Sub-níveis + Characters/village-act1 + todos os GameObjects/*.xml:
   **324 únicas** (321 Brushes + 3 Lights).
3. Cruzamento TRIPLO (largura × altura × tamanho dos dados) entre o log e
   o Content no estado seletivo: a dimensão valida o match e elimina as
   colisões de tamanho que contaminaram a lista de 189 candidatos.
   (O tamanho sozinho mente: ex. `pipe-small01` "bateu" 4 uploads com
   dimensões diferentes — nenhum era ele.)

## Erro encontrado na bissecção anterior (por que ela falhou)

O split "menu vs. nível" na linha `Loading village-act1` (linha 524 do
log) está ERRADO: texturas do nível são carregadas ANTES dessa linha,
durante a tela de loading. Por isso a lista de 189 candidatos (feita com
esse split) deixou de fora os verdadeiros culpados — `surface02` (linha
454), `Lights/light.xnb` (494), `packed_human_dict_texture` (492) e
`ui-loading-wheel` (438) foram todos classificados como "só do menu".

## Culprit #1 — Brushes/surface02.xnb (formato 28, 8x8)

- A ÚNICA das 238 Brushes do village-act1 que ficou leve: 2250x1453,
  821.269 bytes em 8x8 (3.278.997 em 4x4). Triple-match único no log
  (linha 454, 2250x1453, 821.184 bytes).
- É a superfície do nível — aparece também em TODOS os sub-níveis
  (academe, blacksmith, boat, hunter, market, temple). Se ela renderiza
  preta/verde em 8x8, o MUNDO INTEIRO fica preto — exatamente o sintoma
  (mundo vazio azul/preto, só a borda verde da UI visível).
- Não estava nos 189 candidatos (por causa do split errado).

## Culprit #2 — Lights/light.xnb (formato 26, 5x5)

- 500x500, 160.085 bytes, triple-match único (linha 494). É a textura de
  falloff do sistema de luz (Krypton). Se renderiza errado, o mundo fica
  sem luz = preto.

## Textura do loading — UI/Menu/ui-loading-wheel.xnb (formato 26, 5x5)

- 265x265, 45.029 bytes, triple-match único (linha 438). É o emblema
  circular do zodíaco da tela LOADING — explica o semicírculo verde que
  o Gabriel viu na foto das 15:54 e que não era pra estar ali.
- Em 4x4: 71.909 bytes, formato 25.

## Lista exata — texturas LEVES provadas como carregadas no teste quebrado

Triple-match único (17 arquivos):

| Arquivo | Fmt | Dimensões | Linha no log | Papel provável |
|---|---|---|---|---|
| Brushes/surface02.xnb | 28 | 2250x1453 | 454 | superfície do nível — CULPRIT #1 |
| Lights/light.xnb | 26 | 500x500 | 494 | falloff das luzes — CULPRIT #2 |
| packed_human_dict_texture.xnb | 27 | 954x963 | 492 | atlas de skins humanas (aldeões + jogador) |
| UI/Menu/ui-loading-wheel.xnb | 26 | 265x265 | 438 | emblema do loading (semicírculo verde) |
| Particles/Textures/crack01.xnb | 28 | 1235x1092 | 168 | efeito de rachadura (tela) |
| Particles/Textures/crack02.xnb | 27 | 744x744 | 170 | idem |
| Particles/Textures/crack03.xnb | 27 | 1004x1004 | 172 | idem |
| Particles/Textures/circle03.xnb | 26 | 384x384 | 200 | partícula |
| Particles/Textures/cloud01.xnb | 26 | 332x306 | 88 | partícula/nuvem |
| Particles/Textures/chain-ring.xnb | 26 | 274x274 | 156 | partícula |
| Particles/Textures/dust2.xnb | 26 | 267x227 | 164 | partícula |
| Particles/Textures/blur-stripround.xnb | 26 | 16x265 | 176 | partícula |
| GameObjects/Weapons/pike.xnb | 26 | 13x500 | 254 | arma (sprite fino) |
| UI/Menu/ui-main-selectionbox-white.xnb | 26 | 397x80 | 430 | UI do menu |
| UI/Menu/ui-seperationbar-white.xnb | 26 | 396x20 | 444 | UI do menu |
| alientrap_black.xnb | 27 | 596x900 | 86 | fundo preto da logo Alientrap |
| packed_UI_dict_texture.xnb | 28 | 1618x892 | 78 | atlas de UI — PROVADO que renderiza bem em 8x8 (teste 12:03); NÃO é suspeito |

Ambíguos (upload bate com 2+ arquivos leves de mesmo WxH+tamanho) — mundo:
- `_blurgradient.xnb` / `_blurgradient_drunk.xnb` (540x360, 6x6, linhas
  80/82) — gradientes full-screen de blur/transição.
- `UI/hud-overlay.xnb` + 4 minimaps 1024x1024 (linha 508, 1024x1024,
  262.144 bytes): `Levels/Minimap/Agora-house010`, `Agora-market0`,
  `Ares-Diomedes0`, `village-act1-hunter0`. O hud-overlay é overlay
  full-screen do jogo; se ele renderiza opaco em 8x8, cobre a tela.
- `Particles/Textures/burst02`/`burst03`, `boltbig01`–`04`,
  `Beam`/`BeamBlurred` (partículas).
- Worldmap `tag-*` (20 arquivos): só tela do mapa-múndi (menu) — o menu
  funcionou com eles leves; prioridade BAIXA, podem ficar leves.
- Os uploads 2048x2048 (linhas 450/452/1079, 4.194.304 bytes) são 4x4
  (1 byte/px), NÃO são os minimaps leves (que são 4096x4096 em 8x8 e
  NÃO foram carregados neste teste).

Corrigido: as 9 Brushes da fase do nível do match por tamanho
(curtain02, curtain03, object-pulley01, pillarblack-ionic01med[-inv],
pipe-small01, statue-dolphin02, statue-donkey, statue-hound,
statue-peacock01) NÃO foram carregadas neste teste — o triple-match
não as confirma (dimensões incompatíveis). Eram falsos positivos do
match por tamanho. Podem ficar leves.

Normal maps leves: **zero**. Nenhum arquivo leve tem `_NRM`, `bumpmap`
ou `normal` no nome — essa hipótese está esgotada (o bumpmap do menu e
o `_bumpmap6_NRM` já estão em 4x4).

Uploads sem match (44): texturas geradas em tempo de execução
(render targets, lightmap) ou com mips — não são arquivos do Content.

## Estado do aparelho (verificado 16:15 — MUDOU durante o diagnóstico)

- **Content foi restaurado para tudo-4x4 por outra ação em paralelo**
  (não fui eu): 1.941.649.139 bytes — exatamente o tamanho da reversão
  das 14:32. Varredura de formato: 2.476 em fmt 25, só
  `packed_UI_dict_texture` em 28 (como no próprio Content.4x4) + 2
  arquivos LZ4 não-textura. Nenhum log/marcador novo da restauração.
- Consequência: o estado seletivo quebrado NÃO existe mais no aparelho;
  o jogo agora está no estado provado (tudo 4x4, renderiza certo).
  O diagnóstico acima vale para o teste das 15:59 (estado seletivo) e
  orienta a PRÓXIMA aplicação seletiva — não precisa reverter nada.

## Achado lateral — som no teste das 15:59

`sound_watch.log` (16:00, 1.446 bytes): os sink-inputs do jogo
(48 kHz + 16 kHz, os 2 AudioEngines) estiveram presentes de 15:59:57 a
16:00:38 — o jogo ABRIU stream de áudio nesta rodada. (Não prova que o
Gabriel ouviu, mas o FAudio conectou.)

## Próximo passo concreto (para o próximo teste, a partir do tudo-4x4)

Reaplicar o esquema seletivo (685 leves) EXCETO um conjunto
"manter-pesado" de **42 arquivos** — as 11 de menu (provadas) + 17
confirmadas acima (menos `packed_UI_dict_texture`, provado OK em 8x8)
+ 15 ambíguas relevantes ao mundo (`_blurgradient` x2, `burst02/03`,
`boltbig01`–`04`, `Beam`/`BeamBlurred`, `hud-overlay`, 4 minimaps
1024x1024). Ou seja: **653 leves, 42 pesadas** — economia de ~670 MB
(era ~705 MB com 685 leves).

Se o mundo renderizar certo + frameskip melhorar → equilíbrio achado.
Se continuar preto → o culpado está no conjunto ambíguo ou numa
textura gerada em tempo de execução; aí bissectar só os 15 ambíguos
(começando por `hud-overlay` + `_blurgradient` x2, os únicos
full-screen do conjunto).

Arquivos desta análise (neste diretório):
- `confirmed_light_uploaded.txt` — as 17 confirmadas
- `village_act1_texnames.txt` — as 238 Brushes exatas do village-act1
- `vil_all_texnames.txt` — as 324 de todos os defs do ato
- (no aparelho) `/tmp/fmt_scan.txt` = estado seletivo; `/tmp/dims_scan.txt`
  = estado tudo-4x4 (dimensões, invariantes ao formato)
