"""Seslendirmeden altyazı sahnesini (compositions/captions.html) üretir.

Her konuşma parçasının başlangıç/bitişi sesteki sessizliklerden ölçüldü
(ffmpeg silencedetect, -35 dB, 0.35 s). Parça içindeki kelime zamanları
harf sayısına göre dağıtılır. Gruplar "|" ile ayrılır.
"""
import json
import re
from pathlib import Path

CHUNKS = [
    (0.00, 0.66, "Fatih mi,"),
    (1.05, 1.69, "Kanuni mi?"),
    (2.44, 3.25, "Duygularla değil,"),
    (3.69, 4.94, "rakamlarla karşılaştıralım."),
    (5.45, 5.97, "Birinci raunt:"),
    (6.62, 8.24, "En büyük zaferini | kazandığı yaş."),
    (8.94, 9.29, "Fatih,"),
    (9.74, 11.88, "İstanbul'u fethedip | Bizans'a son verdiğinde, | sadece"),
    (12.31, 13.78, "yirmi bir | yaşındaydı."),
    (14.53, 16.92, "Kanuni ise | Mohaç Zaferi'ni | kazandığında,"),
    (17.31, 18.30, "otuz bir yaşındaydı."),
    (18.93, 20.17, "Bu raunt, Fatih'in."),
    (20.59, 21.19, "İkinci raunt:"),
    (21.99, 24.02, "Bizzat komuta | ettiği seferler."),
    (24.77, 25.76, "Fatih yirmi beş,"),
    (26.17, 27.23, "Kanuni on üç."),
    (28.01, 29.45, "Bu raunt da, Fatih'in."),
    (29.90, 30.63, "Üçüncü raunt:"),
    (31.06, 32.20, "Geride bıraktığı eserler."),
    (32.88, 33.25, "Fatih,"),
    (33.69, 36.19, "Topkapı Sarayı'nı | ve Fatih Camii'ni | yaptırdı."),
    (36.95, 40.58, "Kanuni ise | Mimar Sinan'a | Süleymaniye Camii'ni | yaptırdı"),
    (41.06, 43.29, "ve yüzyıllarca | uygulanan kanunlarını | bıraktı."),
    (43.93, 45.33, "Bu raunt, Kanuni'nin."),
    (45.79, 46.88, "Peki bizim görüşümüz ne?"),
    (47.66, 48.38, "Bizce kazanan,"),
    (48.74, 49.06, "Fatih."),
    (49.85, 54.05, "Çünkü Kanuni | zirveye çıktı, | ama o zirveye | giden yolu | Fatih açtı."),
    (54.66, 57.37, "İstanbul olmasaydı, | Muhteşem Süleyman | da olmazdı."),
    (57.84, 59.04, "Peki sen ne düşünüyorsun?"),
    (59.63, 60.22, "Fatih mi,"),
    (60.60, 62.37, "Kanuni mi? | Yorumlara yaz!"),
]

# Altın renkle vurgulanacak kelimeler (noktalama hariç, küçük harf)
EMPHASIS = {
    "fatih", "kanuni", "rakamlarla", "yirmi", "bir", "otuz", "beş", "on", "üç",
    "istanbul'u", "istanbul", "mohaç", "topkapı", "süleymaniye", "zirveye",
    "fatih'in", "kanuni'nin", "muhteşem", "süleyman", "yorumlara",
}


def letters(word):
    return max(1, len(re.sub(r"[^\w]", "", word)))


def main():
    groups = []
    for start, end, text in CHUNKS:
        parts = [p.split() for p in text.split("|")]
        words = [w for p in parts for w in p]
        total = sum(letters(w) for w in words)
        span = end - start
        t = start
        timed = []
        for w in words:
            d = span * letters(w) / total
            timed.append((w, round(t, 3), round(t + d, 3)))
            t += d
        i = 0
        for p in parts:
            groups.append(timed[i:i + len(p)])
            i += len(p)

    # Grup pencereleri: ilk kelimeden hemen önce açılır, bir sonraki gruba
    # kadar (en fazla son kelimeden 0.6 s sonrasına kadar) açık kalır.
    out = []
    for gi, g in enumerate(groups):
        g_start = max(0.12, g[0][1] - 0.05)
        nxt = groups[gi + 1][0][1] - 0.05 if gi + 1 < len(groups) else 62.95
        g_end = min(nxt, g[-1][2] + 0.6)
        out.append((g_start, g_end, g))

    html_groups = []
    js_words = []
    for gi, (gs, ge, g) in enumerate(out):
        spans = []
        for wi, (w, ws, we) in enumerate(g):
            wid = f"cw{gi}-{wi}"
            key = re.sub(r"[^\w']", "", w.lower().replace("İ", "i"))
            cls = "cw em" if key in EMPHASIS else "cw"
            spans.append(f'<span id="{wid}" class="{cls}">{w}</span>')
            js_words.append({"id": wid, "start": ws})
        html_groups.append(
            f'    <div id="cg{gi}" class="cg clip" data-start="{gs:.2f}" '
            f'data-duration="{ge - gs:.2f}" data-track-index="0">'
            f'<div class="cg-inner">{" ".join(spans)}</div></div>'
        )
    groups_json = json.dumps(
        [{"id": f"cg{gi}", "start": round(gs, 2), "end": round(ge, 2)} for gi, (gs, ge, _) in enumerate(out)]
    )
    words_json = json.dumps(js_words)

    html = f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      pointer-events: none;
    }}
    .cg {{
      position: absolute;
      left: 192px;
      width: 696px;
      bottom: 690px;
      text-align: center;
      overflow: visible;
    }}
    .cg-inner {{
      font-family: "Montserrat", sans-serif;
      font-weight: 800;
      font-size: 58px;
      line-height: 1.15;
      color: #f6ecd9;
      text-shadow: 0 4px 0 rgba(8, 10, 18, 0.9), 0 0 28px rgba(8, 10, 18, 0.85);
      -webkit-text-stroke: 2px rgba(8, 10, 18, 0.75);
      paint-order: stroke fill;
    }}
    .cw {{
      display: inline-block;
    }}
    .cw.em {{
      color: #f2c35b;
    }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(html_groups)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const groups = {groups_json};
    const words = {words_json};
    groups.forEach((g) => {{
      tl.fromTo("#" + g.id + " .cg-inner", {{ opacity: 0, y: 18, scale: 0.96 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.16, ease: "power3.out" }}, g.start);
      tl.to("#" + g.id + " .cg-inner", {{ opacity: 0, duration: 0.1, ease: "power2.in" }}, g.end - 0.12);
      tl.set("#" + g.id + " .cg-inner", {{ opacity: 0 }}, g.end - 0.01);
    }});
    words.forEach((w) => {{
      tl.fromTo("#" + w.id, {{ scale: 1 }}, {{ scale: 1.12, duration: 0.09, ease: "power2.out" }}, w.start);
      tl.to("#" + w.id, {{ scale: 1, duration: 0.18, ease: "power2.inOut" }}, w.start + 0.12);
    }});
    window.__timelines["captions"] = tl;
  </script>
</template>
"""
    Path(__file__).resolve().parent.parent.joinpath("compositions", "captions.html").write_text(html, encoding="utf-8")
    print(f"{len(out)} grup, {len(js_words)} kelime")


if __name__ == "__main__":
    main()
