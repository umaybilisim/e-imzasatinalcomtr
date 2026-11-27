# -*- coding: utf-8 -*-
"""WhatsApp linklerindeki hazır mesajları sayfa konusuna göre düzenler (idempotent).

Kural: Her mesaj "Merhaba, e-imzasatinal.com.tr sitesinden yazıyorum. " ile başlar ve
konu kelimesini (e-imza / KEP / e-fatura / e-arşiv / e-mühür / zaman damgası / HSM) içerir.
WhatsApp botu sektörü bu kelimeden anlar.
Kullanım: python build/wa-mesaj-konu.py
"""
import io, os, re, sys, glob, urllib.parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREFIX = "Merhaba, e-imzasatinal.com.tr sitesinden yazıyorum. "
KEYWORDS = ["mali mühür", "e-imza", "kep", "e-fatura", "e-arşiv", "e-mühür", "zaman damgası", "hsm"]

def page_topic(rel):
    p = rel.replace("\\", "/").lower()
    if "kep" in os.path.basename(p):
        return "kep"
    if "e-fatura" in p:
        return "e-fatura"
    if "e-arsiv" in p:
        return "e-arşiv"
    if "mali-muhur" in p:
        return "mali mühür"
    return "e-imza"

GENERIC = {
    "kep": "KEP adresi hakkında bilgi almak istiyorum.",
    "e-fatura": "E-fatura için e-imza hakkında bilgi almak istiyorum.",
    "e-arşiv": "E-arşiv için e-imza hakkında bilgi almak istiyorum.",
    "mali mühür": "Mali mühür hakkında bilgi almak istiyorum.",
    "e-imza": "E-imza hakkında bilgi almak istiyorum.",
}

# Konu kelimesi olmayan / yanlış konuya giden sabit mesajların karşılıkları
OVERRIDES = {
    "teklif almak istiyorum.": "E-imza teklifi almak istiyorum.",
    "bilgi almak istiyorum.": None,  # sayfa konusu
    "bir terim hakkında bilgi almak istiyorum.": "E-imza ile ilgili bir terim hakkında bilgi almak istiyorum.",
    "karşılaştırma tablonuzu inceledim, size uygun paketi konuşmak istiyorum.":
        "E-imza karşılaştırma tablonuzu inceledim, bana uygun e-imza paketini konuşmak istiyorum.",
    "e-imza ve kep için bilgi almak istiyorum.": "E-imza hakkında bilgi almak istiyorum.",
    "kurumsal proje danışmanlık": "Kurumsal e-imza projesi için danışmanlık almak istiyorum.",
    "e-imza danışmanlık": "E-imza danışmanlığı almak istiyorum.",
    "zaman damgası teklifi": "Zaman damgası teklifi almak istiyorum.",
    "hsm cihaz bilgisi": "HSM cihazı hakkında bilgi almak istiyorum.",
    "e-mühür bilgisi": "E-mühür hakkında bilgi almak istiyorum.",
}

def tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()

def fix_text(text, topic):
    body = text.strip()
    if body.startswith(PREFIX.strip()):
        body = body[len(PREFIX.strip()):].strip()
    body = re.sub(r"^merhaba,?\s*", "", body, flags=re.I).strip()
    low = tr_lower(body)
    if low in OVERRIDES:
        body = OVERRIDES[low] or GENERIC[topic]
    elif not body:
        body = GENERIC[topic]
    low = tr_lower(body)
    # KEP / e-fatura sayfalarında şablondan kalan genel "E-imza başvurusu" CTA'sı → sayfa konusu
    if topic != "e-imza" and topic not in low and low.startswith("e-imza başvurusu yapmak istiyorum"):
        body = {"kep": "KEP adresi almak istiyorum.",
                "e-fatura": "E-fatura için e-imza almak istiyorum.",
                "e-arşiv": "E-arşiv için e-imza almak istiyorum.",
                "mali mühür": "Mali mühür almak istiyorum."}[topic]
        low = tr_lower(body)
    if topic == "mali mühür" and "mali mühür" not in low:
        body = GENERIC[topic] if "başvuru" not in low else "Mali mühür almak istiyorum."
        low = tr_lower(body)
    if not any(k in low for k in KEYWORDS):
        body = body.rstrip(".") + " (" + GENERIC[topic].split(" hakkında")[0].split(" için")[0] + ")."
    if body[-1] not in ".?!":
        body += "."
    body = body[0].upper() + body[1:] if not body.startswith("e-") else "E" + body[1:]
    return PREFIX + body

HREF_RE = re.compile(r'href="https://wa\.me/908507771145(\?text=[^"]*)?"')

def process(path):
    rel = os.path.relpath(path, ROOT)
    topic = page_topic(rel)
    src = open(path, encoding="utf-8", newline="").read()
    def rep(m):
        q = m.group(1) or ""
        raw = urllib.parse.unquote(q[len("?text="):]) if q else ""
        new = fix_text(raw, topic)
        enc = urllib.parse.quote(new, safe="{}'(),")
        return 'href="https://wa.me/908507771145?text=' + enc + '"'
    out = HREF_RE.sub(rep, src)
    if out != src:
        open(path, "w", encoding="utf-8", newline="").write(out)
        return len(HREF_RE.findall(src))
    return 0

files = glob.glob(os.path.join(ROOT, "*.html")) + glob.glob(os.path.join(ROOT, "blog", "*.html")) \
    + glob.glob(os.path.join(ROOT, "iller", "*.html")) + [os.path.join(ROOT, "build", "city-template.html")]
total = 0
for f in files:
    n = process(f)
    if n:
        total += n
print("Güncellenen link:", total)
