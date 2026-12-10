# Aplicação das otimizações do Apotheon — 2026-12-10

Aprovado pelo Gabriel: repack ASTC + ajustes (C, D, F). Sem zram/swap.

## A. Repack ASTC (09:46:40–10:09:18, 22 min 38 s no total; repack em si ~11 min)
- Backup: `gamedata/Content.orig` (1,1 GB, rc=0) — /roms tinha 8,0 GB livres antes.
- Ferramentas copiadas do TMNT: `FNARepacker.exe` → `gamedata/`, `libastcUtil.so` → `libs/`.
- Comando: `ASTC_QUALITY=10.0 mono FNARepacker.exe gamedata/Content/` (pipeline do TMNT, qualidade 10.0 como Charlie Murder).
- Resultado: `repacker rc=0`, 0 erros/falhas no log, 2.477 linhas `.xnb` processadas, `.astc_done` criado às 10:09.
- Log completo: `/roms/ports/apotheon/repack.log` (também `repack_job.sh` no port).
- Content cresceu 1,1 GB → 1,9 GB em disco (ASTC 4x4); /roms com 6,1 GB livres ao fim.
- Nenhuma textura falhou.

## C. Gráficos travados no mínimo (launcher, linhas 67–68)
- `Apotheon.sh` reaplica com `sed` antes de cada abertura: Width 640, Height 480, VSync false, Shadows false, NoBlur true.
- NoLighting=true NÃO aplicado (muda o visual, ficou para depois). Sem `chattr +i`.
- Verificado no teste: Config-7.cfg com Width 640, Height 480, NoBlur true após rodar.

## D. GC do Mono (launcher, linha 58)
- `export MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=512m"`.

## F. Vídeos 640x360
- `opening_720p.ogv`: 28 MB → 6,9 MB; `credits_720p.ogv`: 23,6 MB → 8,2 MB.
- Ambos confirmados com ffprobe: Theora 640x360 + Vorbis. Originais em `.ogv.orig`.
- Receita do TMNT: `ffmpeg -vf "scale=640:360" -c:v libtheora -q:v 5 -c:a copy`.

## NÃO aplicado (conforme a tarefa)
- B (parar EmulationStation), E (parar serviços — mataria o SSH), G (remover conteúdo MP), H (áudio), J (swapfile). Zram não mexido.

## Teste SSH (launcher real, ambiente limpo, ~10:10–10:13)
- mono rodou 2 min 47 s sem crash: RSS 565.136 KB (~552 MB) — antes era ~698 MB no menu.
- RAM do aparelho com o jogo no menu: 705/895 MB usados, 189 MB livres; swap 133/815 MB.
  Antes (09:33, morrendo no village-act1): 850/895 MB usados, 45 MB livres; swap 636/815 MB.
- Log: só "Uploading texture", zero error/exception/crash; sem Crash log novo (último Crash_777); sem OOM no dmesg.
- Limitação do teste SSH: o jogo fica no menu (não dá para clicar em Campaign por SSH), então o log NÃO chegou em "Loading village-act1" neste teste. A prova de que o nível entra só vem com o Gabriel abrindo pelo menu.
- Jogo de teste encerrado às ~10:13; RAM voltou a 223/895 MB usados.

## Pendente (próxima etapa)
1. Gabriel abrir pelo menu e entrar na Campaign (o teste decisivo).
2. Se ainda morrer no village-act1: B (parar ES, +85–124 MB) e depois E (parar serviços, +79 MB, mata SSH).
3. Se ainda assim não entrar: considerar NoLighting=true ou swapfile 512 MB (precisa de aprovação do Gabriel).
4. O backup `Content.orig` (1,1 GB) pode ser apagado depois que a Campaign entrar e ficar estável, para liberar espaço.
