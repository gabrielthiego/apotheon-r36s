# Apotheon — reaplicação seletiva de texturas leves (ASTC 5x5/6x6/8x8)
Data: 2026-12-10 15:11–15:15 -03. A pedido do Gabriel ("faz aquele esquema
da textura, colocar as texturas que não vão quebrar o jogo").

## Resumo

O Content inteiro estava em ASTC 4x4 (1,9 GB) depois da reversão total —
o jogo rodava e village-act1 renderizava certo, mas o frameskip voltou
(RAM pesada). Foram reaplicadas as versões leves (de `Content.8x8-full`)
de **685 texturas**, mantendo em 4x4 as **11 de menu/fundo** (provado que
quebram o menu em 8x8). O Content voltou para ~1,2 GB.

## Números

| Item | Antes | Depois |
| --- | --- | --- |
| Content | 1.941.649.139 bytes (1,9 GB), tudo 4x4 | **1.236.610.195 bytes (1,2 GB)** |
| Economia | — | **705.038.944 bytes (~705 MB)** |
| /roms livre | 3,0 GB | **3,7 GB** |
| Texturas leves reaplicadas | 0 | **685** (26=5x5: 369, 27=6x6: 150, 28=8x8: 166) |
| Texturas em 4x4 restantes | 2.476 (+1 em 28) | **1.791** (+1 em 28 = packed_UI_dict_texture, que já era 8x8 no backup 4x4) |

Distribuição final do byte de formato (offset 65) no Content:
25: 1.791, 26: 369, 27: 152, 28: 167.
(Os 2 arquivos a mais em 27 e 1 a mais em 28 vs. o lite são os 2 .xnb LZ4
cujo byte 65 não é campo de formato + o packed_UI_dict_texture.)

## As 685 por diretório raiz

| Diretório | Qtd | Formatos |
| --- | --- | --- |
| Brushes | 300 | 5x5/6x6/8x8 |
| Levels | 113 | 5x5/6x6/8x8 |
| UI | 80 | 5x5/6x6/8x8 |
| GameObjects | 71 | 5x5/6x6/8x8 |
| Animation | 27 | 5x5/6x6/8x8 |
| SeaMaps | 27 | 5x5/6x6/8x8 |
| Worldmap | 26 | 5x5/6x6/8x8 |
| Particles | 23 | 5x5/6x6/8x8 |
| Lights | 6 | 5x5/6x6/8x8 |
| Raiz do Content (packed_*_dict, water_noise, _blurgradient, dizziness_noise, alientrap_black) | 12 | 5x5/6x6/8x8 |

## O que o village-act1 realmente carrega (log 14:44, 533 uploads)

O log da última abertura em 4x4 foi dividido na linha 523
("Loading village-act1"): 223 uploads na fase de menu, 310 na fase
do nível. Cruzamento por tamanho de dados (arquivo − 85 bytes de
cabeçalho XNB = bytes do upload):

- **189 candidatos** têm tamanho igual a algum upload da fase do nível
  (Brushes 137, Levels 42, GameObjects 3, Lights 4, UI 2,
  dizziness_noise 1). Lista em
  `/roms/ports/apotheon/selective_level_candidates.txt`.
  Ressalva: o cruzamento é por tamanho de dados, e vários arquivos
  compartilham o mesmo tamanho — esses 189 são um SUPERCONJUNTO dos
  que o nível realmente carregou (falsos positivos possíveis por
  colisão de tamanho).
- 62 candidatos só aparecem na fase de menu; **434 candidatos não
  foram carregados nesta abertura** (nem menu nem nível) — esses são
  risco zero para village-act1.

## Verificações

- rsync seletivo (`--files-from` com a lista de 685) rc=0, 30 s.
- Re-varredura do byte de formato: Content 25: 1.791 / 26: 369 /
  27: 152 / 28: 167 — exatamente o esperado (Content.8x8-full tem
  25: 1.792 / 26: 369 / 27: 152 / 28: 166; a diferença de 1 em 25/28
  é o packed_UI_dict_texture, 8x8 nos dois).
- As 11 de menu conferidas em 4x4 (menu check vazio, sem problemas).
- `cmp` spot-check 3/3 OK contra Content.8x8-full
  (Animation/giant/bicep/bicep-giant-nikandreos.xnb,
  Brushes/tutorial-nectar.xnb, water_noise.xnb).
- Marcador `.astc8_selective-2026-12-10` criado em gamedata.
- Jogo NÃO rodando durante a cópia; ES ativo.

## Arquivos no aparelho (para bissecção futura)

- `/roms/ports/apotheon/selective_light_candidates.txt` — as 685
- `/roms/ports/apotheon/selective_level_candidates.txt` — as 189 do nível
- `/roms/ports/apotheon/selective_apply.sh` + `selective_apply.log`
- `/roms/ports/apotheon/selective_scan.py` + `selective_log2.py`
- Backups intactos: `Content.4x4` (1,9 GB), `Content.8x8-full` (1,3 GB),
  `Content.orig` (1,1 GB), `Content.8x8-menu/` (11 de menu em 8x8).

## Não mexido

zram, swapfile, clocks (desligados por padrão), áudio, launcher,
Content.orig, Content.4x4, Content.8x8-full.

## Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon pelo menu, entrar na Campaign (Continue).
2. Ver se o mundo de village-act1 renderiza sem a mancha preta
   (se renderizar certo → o equilíbrio foi achado: 685 leves + 11 de
   menu em 4x4) E se o frameskip melhorou vs. o tudo-4x4.
3. Se a mancha voltar dentro do jogo → o conjunto que quebra é pequeno
   e está entre as 189 do nível: bissectar por pasta na próxima rodada
   (primeiro Brushes 137, depois Levels 42), restaurando essas pastas
   para 4x4 de `Content.4x4` e retestando.
4. Para voltar ao tudo-4x4: `rsync -a --delete Content.4x4/ Content/`.
   Para voltar ao estado misto anterior: `rsync -a --delete
   Content.8x8-full/ Content/`.
