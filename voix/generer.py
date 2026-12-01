"""Génère seulement la voix off (edge-tts) + les horaires de chaque mot.
Pour chaque dossier voix/<nom>/ contenant texte.json :
  voix/<nom>/s00.mp3, s00.json, s01.mp3, s01.json, ...
"""
import asyncio
import glob
import json
import os

import edge_tts


async def scene(texte, voix, vitesse, hauteur, base):
    try:
        com = edge_tts.Communicate(texte, voix, rate=vitesse, pitch=hauteur, boundary="WordBoundary")
    except TypeError:
        com = edge_tts.Communicate(texte, voix, rate=vitesse, pitch=hauteur)
    mots = []
    with open(base + ".mp3", "wb") as f:
        async for b in com.stream():
            if b["type"] == "audio":
                f.write(b["data"])
            elif b["type"] == "WordBoundary":
                d = b["offset"] / 1e7
                mots.append({"mot": b["text"], "debut": d, "fin": d + b["duration"] / 1e7})
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(mots, f, ensure_ascii=False)


async def main():
    for chemin in sorted(glob.glob("voix/*/texte.json")):
        dossier = os.path.dirname(chemin)
        if os.path.exists(os.path.join(dossier, "s00.mp3")):
            continue
        cfg = json.load(open(chemin, encoding="utf-8"))
        for i, texte in enumerate(cfg["scenes"]):
            await scene(texte, cfg.get("voix", "fr-FR-RemyMultilingualNeural"),
                        cfg.get("vitesse", "+8%"), cfg.get("hauteur", "+0Hz"),
                        os.path.join(dossier, f"s{i:02d}"))
        print("ok", dossier)


asyncio.run(main())
