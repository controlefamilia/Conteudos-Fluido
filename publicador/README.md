# Publicador

Publica no Instagram direto pela API oficial da Meta, sem ferramenta intermediária.

- `agenda.json`: lista do que vai sair e quando. Cada item publicado ganha o campo `publicado`.
- `publicar_meta.py`: publica os itens cuja hora já chegou.
- A rotina em `.github/workflows/publicar.yml` roda a cada 15 minutos e usa o segredo `META_TOKEN`.

Exemplo de item:

```json
{"quando": "2026-12-08T18:00:00-03:00", "tipo": "reels",
 "video": "https://.../03_ter_heinz.mp4", "capa": "https://.../03_ter_heinz_capa.jpg",
 "legenda": "...", "musica_id": "1068592065620532", "volume_musica": 15}
```
