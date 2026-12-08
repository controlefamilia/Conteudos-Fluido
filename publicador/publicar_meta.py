"""Publica no Instagram direto pela API oficial da Meta, sem Metricool.

Testado em 06/12/2026 com as mesmas chamadas, pela conta real.

Uso:
    META_TOKEN=... IG_USER_ID=... python publicar_meta.py agenda.json [--teste]

A agenda é uma lista de itens. Só sai o item cuja hora já chegou e que ainda
não tem "publicado". Depois de publicar, o script grava o id no próprio arquivo.

    {"quando": "2026-12-08T12:00:00-03:00", "tipo": "reels",
     "video": "https://.../01.mp4", "capa": "https://.../01_capa.jpg",
     "legenda": "...", "musica_id": "1068592065620532", "volume_musica": 15,
     "ia": true}

"ia": true liga a etiqueta de conteúdo feito com IA (não vale para carrossel).

    {"quando": "...", "tipo": "carrossel", "imagens": ["https://.../01.jpg", ...],
     "legenda": "..."}

Para achar música do catálogo liberado: python publicar_meta.py --musica "epic cinematic"
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = os.environ.get("META_API", "https://graph.facebook.com")
TOKEN = os.environ.get("META_TOKEN", "")
IG = os.environ.get("IG_USER_ID", "")


def chamar(metodo, caminho, **params):
    params["access_token"] = TOKEN
    dados = urllib.parse.urlencode(params)
    url = f"{API}/{caminho}"
    if metodo == "GET":
        req = urllib.request.Request(f"{url}?{dados}")
    else:
        req = urllib.request.Request(url, data=dados.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{metodo} {caminho}: {e.code} {e.read().decode()[:500]}")


def esperar_pronto(container, limite_s=600):
    inicio = time.time()
    while time.time() - inicio < limite_s:
        st = chamar("GET", container, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {container}: {st}")
        time.sleep(10)
    raise RuntimeError(f"container {container} não ficou pronto em {limite_s}s")


def publicar_reels(item):
    params = dict(media_type="REELS", video_url=item["video"],
                  caption=item.get("legenda", ""), share_to_feed="true")
    if item.get("capa"):
        params["cover_url"] = item["capa"]
    if item.get("ia"):
        params["is_ai_generated"] = "true"
    if item.get("musica_id"):
        params["audio_configuration"] = json.dumps({
            "audio_id": str(item["musica_id"]),
            "audio_volume": int(item.get("volume_musica", 15)),
            "video_volume": int(item.get("volume_video", 100)),
        })
    container = chamar("POST", f"{IG}/media", **params)["id"]
    esperar_pronto(container)
    return chamar("POST", f"{IG}/media_publish", creation_id=container)["id"]


def publicar_carrossel(item):
    filhos = [chamar("POST", f"{IG}/media", image_url=u, is_carousel_item="true")["id"]
              for u in item["imagens"]]
    container = chamar("POST", f"{IG}/media", media_type="CAROUSEL",
                       children=",".join(filhos), caption=item.get("legenda", ""))["id"]
    esperar_pronto(container)
    return chamar("POST", f"{IG}/media_publish", creation_id=container)["id"]


def publicar_foto(item):
    extra = {"is_ai_generated": "true"} if item.get("ia") else {}
    container = chamar("POST", f"{IG}/media", image_url=item["imagens"][0],
                       caption=item.get("legenda", ""), **extra)["id"]
    esperar_pronto(container)
    return chamar("POST", f"{IG}/media_publish", creation_id=container)["id"]


TIPOS = {"reels": publicar_reels, "carrossel": publicar_carrossel, "foto": publicar_foto}


def buscar_musica(termo):
    r = chamar("GET", "ig_audio", audio_type="music", user_id=IG, search_query=termo)
    print(json.dumps(r, ensure_ascii=False, indent=2))


def main():
    if not TOKEN or not IG:
        sys.exit("Faltam META_TOKEN e IG_USER_ID no ambiente.")
    if sys.argv[1] == "--musica":
        return buscar_musica(sys.argv[2])
    caminho, teste = sys.argv[1], "--teste" in sys.argv
    agenda = json.load(open(caminho, encoding="utf-8"))
    agora = datetime.now(timezone.utc)
    falhou = False
    for item in agenda:
        if item.get("publicado") or datetime.fromisoformat(item["quando"]) > agora:
            continue
        print("Publicando:", item["tipo"], item["quando"])
        if teste:
            continue
        try:
            item["publicado"] = TIPOS[item["tipo"]](item)
            item.pop("erro", None)
        except Exception as e:  # um item com erro não trava os outros
            item["erro"] = str(e)
            falhou = True
            print("ERRO:", e)
        json.dump(agenda, open(caminho, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
