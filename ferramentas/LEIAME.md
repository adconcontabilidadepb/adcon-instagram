# Gerador de artes ADCON (modelo aprovado em 27/11/2026)

`python3 modelo3.py pecas.json [ID ...]` com `OUT=pasta` gera as artes em 1440 px (story 1440x2560, feed 1440x1800).

Campos de cada peça: id, data, hora, formato (story|feed), tipo (alerta|lista|mito), foto (arquivo na mesma pasta),
selo, titulo [[texto,[r,g,b]]] (linha com cor != branco vira destaque), destaque, texto, nota, itens [[num,texto]],
frase (mito), sub e faixas (feed; **negrito** destaca), arquivo, modelo opcional (card|faixas).

Regras do modelo:
- Só os modelos "card" (cartão azul + caixa colorida) e "faixas" (título condensado + faixas azuis). O modelo "topo" foi rejeitado.
- Variação automática por peça (cores da caixa, cantos, destaque) — nunca tudo igual.
- Texto/logo nunca cobrem rostos: rode `python3 detecta_rostos.py FOTO.jpg` antes (grava faces.json); o gerador testa posições e escolhe uma sem colisão.
- Fotos com letras/números começam com T (não são espelhadas).
- Fotos: Adobe Stock grátis, licenciar em size 5000 e recortar em 1440x2560 (story) ou 1440x1800 (feed), sem ampliar.
