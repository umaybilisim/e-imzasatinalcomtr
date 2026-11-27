# -*- coding: utf-8 -*-
"""E-imza ürünü USB cihaz (USB token): "kart / kart okuyucu" ürün ve teslimat ifadelerini düzeltir (idempotent).

Dokunulmayanlar: mali mühür (gerçekten akıllı kart), kimlik/kredi/SIM kartı,
"AKİS Kart İzleme Aracı" (resmî yazılım adı), yazılım hata mesajları ("Kart bulunamadı"),
sözlükteki genel tanımlar.
Kullanım: python build/usb-eimza-duzelt.py
"""
import io, os, re, sys, glob

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SKIP = {"mali-muhur.html", os.path.join("blog", "mali-muhur-nedir-eimza-farki.html"), "sozluk.html"}

# (düz metin) — önce uzun/özel ifadeler
PLAIN = [
    # kurulum rehberi
    ('<li><strong>E-imza kartı</strong> — Ayyıldız <a href="/sozluk#nes" class="term-link">NES</a> sertifikalı akıllı kart</li>\n    <li><strong>Kart okuyucu</strong> — USB bağlantılı akıllı kart okuyucu cihaz (paketinize dahil)</li>', None),
    ("<h2>Adım 1: Kart Okuyucu Sürücüsünü Kurun</h2>", "<h2>Adım 1: USB E-İmza Cihazını Takın</h2>"),
    ("<p>Kart okuyucunuzu bilgisayara USB ile bağlayın. Çoğu modern okuyucu Windows tarafından otomatik tanınır. Tanınmazsa:</p>",
     "<p>USB e-imza cihazınızı bilgisayarın bir USB portuna takın; ayrı bir kart okuyucuya gerek yoktur. Cihaz tanınmazsa:</p>"),
    ("<li>Okuyucunun marka ve modelini kontrol edin (genellikle cihaz üzerinde yazar).</li>\n<li>Üretici firmanın web sitesinden güncel sürücüyü indirin.</li>", None),
    ("<h2>Adım 4: E-İmza Kartını Test Edin</h2>", "<h2>Adım 4: USB E-İmza Cihazını Test Edin</h2>"),
    ("<li>Kart okuyucuya e-imza kartınızı yerleştirin (çipli yüz yukarıda).</li>", "<li>USB e-imza cihazınızı bilgisayara takın.</li>"),
    ("<li>Kart bilgileri ekranda görünmelidir (ad-soyad, sertifika bilgileri).</li>", "<li>Sertifika bilgileriniz ekranda görünmelidir (ad-soyad, sertifika bilgileri).</li>"),
    ("<li>Kartı çıkarıp tekrar takın.</li>", "<li>USB e-imza cihazını çıkarıp tekrar takın.</li>"),
    ("<li>Kart okuyucu sürücüsünü yeniden kurun.</li>", "<li>AKİS sürücüsünü yeniden kurun.</li>"),
    ("<li>Windows Aygıt Yöneticisi'nden okuyucunun tanınıp tanınmadığını kontrol edin.</li>", "<li>Windows Aygıt Yöneticisi'nden cihazın tanınıp tanınmadığını kontrol edin.</li>"),
    ("Kart okuyucu, sürücü, Java ve tarayıcı ayarlarını adım adım anlatıyoruz.", "USB e-imza cihazı, AKİS sürücüsü, Java ve tarayıcı ayarlarını adım adım anlatıyoruz."),
    ("E-imza kurulumu adım adım: kart okuyucu sürücüsü, Java kurulumu, tarayıcı ayarları ve ilk e-imza kullanımı",
     "E-imza kurulumu adım adım: USB e-imza cihazı, AKİS sürücüsü, Java kurulumu, tarayıcı ayarları ve ilk e-imza kullanımı"),
    ("Kart okuyucu sürücüsü, Java kurulumu, tarayıcı ayarları ve ilk imza atma", "USB e-imza cihazı, AKİS sürücüsü, Java kurulumu, tarayıcı ayarları ve ilk imza atma"),
    ("Ayyıldız e-imza kart okuyucu kurulumu, sürücü yükleme ve tarayıcı ayarları", "Ayyıldız USB e-imza cihazı kurulumu, sürücü yükleme ve tarayıcı ayarları"),
    ("Ayyıldız E-İmza Kartı (USB Token)", "Ayyıldız USB E-İmza Cihazı (USB Token)"),
    ("PIN kodu (kart ile birlikte iletilir)", "PIN kodu (cihaz ile birlikte iletilir)"),
    ("Kart okuyucu sürücüsü, Java ve tarayıcı ayarları adım adım", "USB e-imza cihazı, AKİS sürücüsü, Java ve tarayıcı ayarları adım adım"),
    # paket / fiyat
    ("Kart okuyucu pakete dahildir;", "USB e-imza cihazı pakete dahildir, ayrı kart okuyucu gerekmez;"),
    ("Kart okuyucu dahildir, kurulum ücretsizdir", "USB e-imza cihazı dahildir (ayrı kart okuyucu gerekmez), kurulum ücretsizdir"),
    ("Kart okuyucu dahil, ücretsiz kurulum desteği", "USB e-imza cihazı dahil, ücretsiz kurulum desteği"),
    ("Kart okuyucu fiyata dahildir", "USB e-imza cihazı fiyata dahildir"),
    ("dijital imza sertifikası, kart okuyucu cihazı,", "dijital imza sertifikası, USB e-imza cihazı,"),
    ("Kart okuyucu, ücretsiz kurulum ve teknik destek pakete dahildir", "USB e-imza cihazı, ücretsiz kurulum ve teknik destek pakete dahildir"),
    ("Tüm paketlere kart okuyucu (USB token),", "Tüm paketlere USB e-imza cihazı (USB token),"),
    ("(akıllı kart + USB token dahil)", "(USB e-imza cihazı dahil, ayrı kart okuyucu gerekmez)"),
    ("<li>Kart okuyucu cihazı</li>", "<li>USB e-imza cihazı</li>"),
    ("Kart okuyucu dahil", "USB e-imza cihazı dahil"),
    ('<td class="feat">Kart Okuyucu</td>', '<td class="feat">USB E-İmza Cihazı</td>'),
    # teslimat
    ("E-imza kart ve okuyucunuz", "USB e-imza cihazınız"),
    ("E-imza kartınız ile birlikte kart okuyucu ve kurulum rehberi gönderilir", "USB e-imza cihazınız kurulum rehberiyle birlikte gönderilir"),
    ("E-imza kartı ve okuyucusu taşınabilir", "USB e-imza cihazı taşınabilir"),
    ("Kart ve okuyucu elinize", "USB e-imza cihazınız elinize"),
    ("Kart ve okuyucu adresinize", "USB e-imza cihazınız adresinize"),
    ("Kart ve okuyucu kargo ile teslim", "USB e-imza cihazı kargo ile teslim"),
    ("kart ve okuyucu, hızlı kargo ile", "USB e-imza cihazınız hızlı kargo ile"),
    ("sertifika üretimi başlar; kart ve okuyucu", "sertifika üretimi başlar; USB e-imza cihazınız"),
    (", kart ve okuyucu hazır olduktan sonra", ", USB e-imza cihazınız hazır olduktan sonra"),
    ("Başvuru onayından sonra kart aynı gün kargoya", "Başvuru onayından sonra USB e-imza cihazınız aynı gün kargoya"),
    ("Başvuru onayından sonra kart</", "Başvuru onayından sonra USB e-imza cihazınız</"),
    ("Kartınız anlaşmalı kargo", "USB e-imza cihazınız anlaşmalı kargo"),
    ("Kart elinize ulaştığında", "USB e-imza cihazınız elinize ulaştığında"),
    ("Kart elinize ulaşınca", "USB e-imza cihazınız elinize ulaşınca"),
    ("Ödeme onayı sonrası kart üretim sürecimiz başlar", "Ödeme onayı sonrası sertifika üretim süreci başlar"),
    ("kartınız 1-3 iş gününde elinize ulaşsın", "USB e-imza cihazınız 1-3 iş gününde elinize ulaşsın"),
    ("kartınız 1-3 iş gününde elinize ulaşır", "USB e-imza cihazınız 1-3 iş gününde elinize ulaşır"),
    ("Kartınız 1-3 iş gününde elinizde", "USB e-imza cihazınız 1-3 iş gününde elinizde"),
    ("kart 1-3 iş gününde elinizde", "USB e-imza cihazınız 1-3 iş gününde elinizde"),
    ("kartınız aynı gün kargoda olsun", "USB e-imza cihazınız aynı gün kargoda olsun"),
    ("kartınız bugün kargoda olsun", "USB e-imza cihazınız bugün kargoda olsun"),
    # e-imza nedir / mobil imza farkı
    ("E-imza, özel bir akıllı kart (çipli kart) ve kart okuyucu cihaz aracılığıyla kullanılır.",
     "Ayyıldız e-imza, içinde güvenli çip bulunan USB e-imza cihazı (USB token) ile kullanılır; ayrı bir kart okuyucu gerekmez."),
    ("Kart üzerinde sahibine ait şifrelenmiş dijital sertifika bulunur", "Cihaz üzerinde sahibine ait şifrelenmiş dijital sertifika bulunur"),
    ("Kartınızı güvenli saklayın", "USB e-imza cihazınızı güvenli saklayın"),
    ("Akıllı kart ve kart okuyucu ile bilgisayar üzerinden kullanılan,", "USB e-imza cihazı (USB token) ile bilgisayar üzerinden kullanılan,"),
    (">E-İmza (Kart)<", ">E-İmza (USB)<"),
    (">Kart + okuyucu + bilgisayar<", ">USB e-imza cihazı + bilgisayar<"),
    (">Orta (okuyucu gerekir)<", ">İyi (USB cihaz yeter, okuyucu gerekmez)<"),
    ("Sertifika fiziksel akıllı kartta saklanır", "Sertifika USB e-imza cihazındaki güvenli çipte saklanır"),
    ("Kart bilgisayardan çıkarıldığında imza atılamaz", "Cihaz bilgisayardan çıkarıldığında imza atılamaz"),
    ("Kart tipi e-imzada karar verdiyseniz", "USB e-imzada karar verdiyseniz"),
    ("akıllı kart + USB token ile çalışır,", "USB e-imza cihazı (USB token) ile çalışır,"),
    ("akıllı kart + USB token üzerinden,", "USB e-imza cihazı (USB token) üzerinden,"),
    ("E-imza akıllı kart + USB token üzerinden çalışır", "E-imza, USB e-imza cihazı (USB token) üzerinden çalışır"),
    # e-SIM yazısı: "kart tipi" → "USB"
    ("Mobil İmza mı, Kart Tipi E-İmza mı?", "Mobil İmza mı, USB E-İmza mı?"),
    ("Kart tipi e-imza alın", "USB e-imza alın"),
    ("Kart Tipi E-İmza", "USB E-İmza"),
    ("Kart tipi e-imza", "USB e-imza"),
    ("kart tipi e-imzanın", "USB e-imzanın"),
    ("kart tipi e-imzayla", "USB e-imzayla"),
    ("kart tipi e-imza", "USB e-imza"),
    ("kart tipi daha az sürpriz çıkarır", "USB e-imza daha az sürpriz çıkarır"),
    ("kart%20tipi%20e-imza", "USB%20e-imza"),
    ("<td>Akıllı kart / USB token</td>", "<td>USB e-imza cihazı (USB token)</td>"),
    (">Akıllı kart / USB token<", ">USB e-imza cihazı (USB token)<"),
    (">Kart bilgisayara takılı olmalı<", ">USB cihaz bilgisayara takılı olmalı<"),
    # karşılaştırma
    ("<td>Akıllı kart + USB token</td>", "<td>USB e-imza cihazı (USB token)</td>"),
    ("PIN + PUK (kart üzerinde)", "PIN + PUK (cihaz üzerinde)"),
    # hizmet kartları (index)
    ("E-imza sürücüsü, kart okuyucu ve yazılım ayarlarınızı", "E-imza sürücüsü, USB e-imza cihazı ve yazılım ayarlarınızı"),
    ("E-imza sürücüsü, kart okuyucu, Java,", "E-imza sürücüsü, USB e-imza cihazı, Java,"),
    ("GİB portala giriş için e-imzanın süresi geçerli olmalı, kart okuyucu sürücüsü yüklü olmalı",
     "GİB portala giriş için e-imzanın süresi geçerli olmalı, e-imza (AKİS) sürücüsü yüklü olmalı"),
    # PIN / blokaj
    ("PIN kodunuzu 3 kez yanlış girerseniz kartınız bloke olur", "PIN kodunuzu 3 kez yanlış girerseniz USB e-imza cihazınız bloke olur"),
    ("yanlış girerseniz kartınız bloke olur", "yanlış girerseniz USB e-imza cihazınız bloke olur"),
    ("3 yanlış PIN denemesinde kart bloke olur", "3 yanlış PIN denemesinde USB e-imza cihazı bloke olur"),
    ("3 hatalı PIN denemesinde kart bloke olur", "3 hatalı PIN denemesinde USB e-imza cihazı bloke olur"),
    ("PIN 3 kez yanlış girilirse kart kilitlenir", "PIN 3 kez yanlış girilirse USB e-imza cihazı kilitlenir"),
    ("<h3>\"PIN hatalı\" veya kart blokajı</h3>", "<h3>\"PIN hatalı\" veya cihaz blokajı</h3>"),
    ("“PIN hatalı” veya kart blokajı", "“PIN hatalı” veya cihaz blokajı"),
    ("(3 hatalı denemede kart kilitlenir)", "(3 hatalı denemede USB e-imza cihazı kilitlenir)"),
    ("(5 hatalı denemede kart kalıcı kilitlenir, yeni sertifika gerekir)", "(5 hatalı denemede USB e-imza cihazı kalıcı kilitlenir, yeni sertifika gerekir)"),
    ("PUK: PIN unutulduğunda kartı açma kodu", "PUK: PIN unutulduğunda USB e-imza cihazını açma kodu"),
    ("Yeni sertifika kartınıza yüklenir veya yeni kart kargoya verilir", "Yeni sertifika USB e-imza cihazınıza yüklenir veya yeni cihaz kargoya verilir"),
    ("Yenileme işleminde mevcut kart aynı kalır, sadece sertifika yenilenir", "Yenileme işleminde mevcut USB e-imza cihazı aynı kalır, sadece sertifika yenilenir"),
    ("Kart okuyucu ve sürücüler aynı kaldığı için ekstra kurulum yoktur", "USB e-imza cihazı ve sürücüler aynı kaldığı için ekstra kurulum yoktur"),
    ("Yeni sertifika aynı kartınıza yüklendiğinde", "Yeni sertifika aynı USB e-imza cihazınıza yüklendiğinde"),
    ("yeni sertifika mevcut kartınıza yüklenir", "yeni sertifika mevcut USB e-imza cihazınıza yüklenir"),
    ("mevcut kartınıza yeni sertifika yüklenir", "mevcut USB e-imza cihazınıza yeni sertifika yüklenir"),
    ("Süre dolmadan yenilemede yeni sertifika mevcut kartınıza yüklenir", "Süre dolmadan yenilemede yeni sertifika mevcut USB e-imza cihazınıza yüklenir"),
    ("bu yeni sertifika mevcut kartınıza yüklenir", "bu yeni sertifika mevcut USB e-imza cihazınıza yüklenir"),
    ("yeni sertifikanız çoğunlukla aynı gün kartınıza yüklensin", "yeni sertifikanız çoğunlukla aynı gün USB e-imza cihazınıza yüklensin"),
    ("yeni sertifika kartınıza yüklenir", "yeni sertifika USB e-imza cihazınıza yüklenir"),
    ("size yeni Ayyıldız kartı gönderilir", "size yeni Ayyıldız USB e-imza cihazı gönderilir"),
    ("eski kartınıza yüklenmez", "eski cihazınıza yüklenmez"),
    ("bu durumda yeni kart gönderilir", "bu durumda yeni USB e-imza cihazı gönderilir"),
    ("ve yeni kart gönderilir", "ve yeni USB e-imza cihazı gönderilir"),
    ("Yeni kart gerekiyorsa teslim 1-3 iş günüdür", "Yeni USB e-imza cihazı gerekiyorsa teslim 1-3 iş günüdür"),
    ("Başka firmadan geçişte yeni kart 1-3 iş gününde elinizde", "Başka firmadan geçişte yeni USB e-imza cihazı 1-3 iş gününde elinizde"),
    ("yeni kart elinize ulaşana kadar eski kartınızla", "yeni USB e-imza cihazı elinize ulaşana kadar eski cihazınızla"),
    ("Mevcut e-imzanızın süresi dolmak üzereyse yeni kart yerine", "Mevcut e-imzanızın süresi dolmak üzereyse yeni cihaz yerine"),
    ("Kartınız takılıyken", "USB e-imza cihazınız takılıyken"),
    ("Kart takılıyken", "USB e-imza cihazı takılıyken"),
    ("Kartınız yanınızda değilse", "USB e-imza cihazınız yanınızda değilse"),
    ("Ayyıldız kullanıcıları için kart yönetim uygulaması", "Ayyıldız kullanıcıları için AKİS Kart İzleme Aracı"),
    ("Sistem otomatik olarak kartınızı algılayacaktır", "Sistem otomatik olarak USB e-imza cihazınızı algılayacaktır"),
    ("tarayıcı eklentisi kartı algılar", "tarayıcı eklentisi USB e-imza cihazını algılar"),
    ("(kart ile birlikte size iletilen 4-8 haneli şifre)", "(cihaz ile birlikte size iletilen 4-8 haneli şifre)"),
    ("Kart fiziksel olarak elinizden çıkarsa", "USB e-imza cihazı elinizden çıkarsa"),
    ("e-imza kartınızla giriş yapmak için", "USB e-imza cihazınızla giriş yapmak için"),
    ("web tarayıcısının (Chrome, Edge, Firefox) e-imza kartınızla iletişim kurmasını sağlar", "web tarayıcısının (Chrome, Edge, Firefox) USB e-imza cihazınızla iletişim kurmasını sağlar"),
    ("e-imza kartınızın elinize geçmesine kadar", "USB e-imza cihazınızın elinize geçmesine kadar"),
    ("Kart kalitesi ve teknik destek hızı", "Cihaz kalitesi ve teknik destek hızı"),
    ("kart kalitesi ve teknik destek hızı", "cihaz kalitesi ve teknik destek hızı"),
    # mali mühür bloğundaki genel e-imza notu (dosya atlanır; şablon için)
]

# e-imza kartı → USB e-imza cihazı (çekimli), mali mühür hariç
SUFFIX = {"": "", "ı": "ı", "ınız": "ınız", "ınızı": "ınızı", "ınızın": "ınızın", "ınıza": "ınıza",
          "ları": "ları", "larını": "larını", "larına": "larına", "larınızı": "larınızı", "ını": "ını", "ında": "ında"}
EIMZA_KART = re.compile(r"\b([Ee])-[iİ]mza [Kk]art(ı|ınızın|ınızı|ınıza|ınız|larınızı|larını|larına|ları|ını|ında)?\b")

def eimza_kart(m):
    suf = m.group(2) or ""
    if m.group(1) == "E" and m.group(0)[2:4] == "İm":  # "E-İmza Kartı" başlık
        return "USB E-İmza Cihaz" + ({"ı": "ı"}.get(suf, suf))
    pre = "USB e-imza" if m.group(1) == "e" else "USB e-imza"
    return pre + " cihaz" + suf

def process(path):
    s = open(path, encoding="utf-8", newline="").read()
    o = s
    for a, b in PLAIN:
        if b is None:
            continue
        s = s.replace(a, b)
    # kurulum rehberi gereksinim listesi (CRLF/LF bağımsız)
    s = re.sub(r'<li><strong>E-imza kartı</strong> — Ayyıldız (<a href="/sozluk#nes" class="term-link">NES</a>) sertifikalı akıllı kart</li>(\s*)<li><strong>Kart okuyucu</strong> — USB bağlantılı akıllı kart okuyucu cihaz \(paketinize dahil\)</li>',
               r'<li><strong>USB e-imza cihazı</strong> — Ayyıldız \1 sertifikalı USB token (paketinize dahil; ayrı kart okuyucu gerekmez)</li>', s)
    s = re.sub(r'<li>Okuyucunun marka ve modelini kontrol edin \(genellikle cihaz üzerinde yazar\)\.</li>(\s*)<li>Üretici firmanın web sitesinden güncel sürücüyü indirin\.</li>',
               r'<li>Farklı bir USB portuna takmayı deneyin (mümkünse çoklayıcı değil, doğrudan bilgisayara).</li>\1<li>AYYILDIZ İMZA\'nın web sitesinden AKİS Kart İzleme Aracı\'nın güncel sürümünü indirin.</li>', s)
    s = EIMZA_KART.sub(eimza_kart, s)
    if s != o:
        open(path, "w", encoding="utf-8", newline="").write(s)
        return True
    return False

files = (glob.glob("*.html") + glob.glob(os.path.join("blog", "*.html")) + glob.glob(os.path.join("iller", "*.html"))
         + ["llms.txt", "llms-full.txt", os.path.join("build", "city-template.html")]
         + [f for f in glob.glob(os.path.join("build", "*.js"))])
n = 0
for f in files:
    if os.path.normpath(f) in {os.path.normpath(x) for x in SKIP}:
        continue
    if process(f):
        n += 1
print("Güncellenen dosya:", n)


# --- 2. tur: e-imza kullanım/sorun giderme yazılarında tek başına "kart" → "cihaz" ---
BLOGS2 = ["blog/e-imza-hatalari-ve-cozumleri.html", "blog/e-imza-ile-e-devlete-giris.html", "blog/e-imza-kayip-calinti-hasarli.html",
          "blog/e-imza-suresi-doldu-ne-yapilmali.html", "blog/e-imza-tarayici-eklentisi-kurulumu.html", "blog/e-imza-yenileme-sure-uzatma.html",
          "blog/e-fatura-icin-e-imza-gerekli-mi.html", "blog/e-imza-kurulumu-nasil-yapilir.html", "blog/e-sim-mobil-imza.html",
          "build/blogs-v3-data.js", "build/blogs-v4-data.js", "build/blogs-v5-data.js", "build/create-new-blogs.js",
          "build/create-new-blogs-v2.js", "build/enhance-blog-geo.js", "llms.txt", "llms-full.txt"]
PRE2 = [
    ("USB token veya akıllı kart + okuyucu", "USB e-imza cihazı (USB token)"),
    ("akıllı kart veya USB token", "USB e-imza cihazı (USB token)"),
    ("akıllı kart takılı değil", "USB e-imza cihazı takılı değil"),
    ("Kart okuyucunun ışığı yanmıyorsa kablo veya port sorunu olabilir", "USB e-imza cihazının ışığı yanmıyorsa port sorunu olabilir"),
    ("Kart okuyucu veya token takılıyken ışık yanmıyorsa", "USB e-imza cihazı takılıyken ışık yanmıyorsa"),
    ("Kartı/token'ı çıkarıp", "USB e-imza cihazını çıkarıp"),
    ("altında okuyucunuz sarı ünlemle görünüyorsa", "altında cihazınız sarı ünlemle görünüyorsa"),
    ("Kart tipinize uygun sürücüyü kurun (Ayyıldız kartlarında", "Cihazınıza uygun sürücüyü kurun (Ayyıldız USB e-imza cihazlarında"),
    ("kart yönetim uygulaması", "AKİS Kart İzleme Aracı"),
    ("kriptografik kart ile", "kriptografik cihaz ile"),
    ("kart cüzdanında", "cüzdanınızda"),
    ("C: 1) Kart sürücüsü (AKİS/AKIS)", "C: 1) E-imza sürücüsü (AKİS/AKIS)"),
    ("AYYILDIZ İMZA tarafından yapılır ve kart/token'a yüklenir", "AYYILDIZ İMZA tarafından yapılır ve USB e-imza cihazına (USB token) yüklenir"),
    ("- **USB Token**: Akıllı kart + okuyucu entegre USB cihazı (yaygın)", "- **USB Token**: Akıllı kart çipi ve okuyucuyu tek USB cihazda birleştirir; Ayyıldız e-imza USB token olarak teslim edilir, ayrı kart okuyucu gerekmez"),
    ("Akıllı kart yerine telefonunuzla imza atarsınız", "USB e-imza cihazı yerine telefonunuzla imza atarsınız"),
    ("(TÜBİTAK BİLGEM AKİS kart sürücüsü)", "(TÜBİTAK BİLGEM AKİS sürücüsü)"),
    ("En sık sebep kart sürücüsünün", "En sık sebep e-imza (AKİS) sürücüsünün"),
    ("veya kart sürücüsü sertifikayı okuyamıyordur", "veya e-imza sürücüsü sertifikayı okuyamıyordur"),
    ("kart sürücüsü yüklü değil", "e-imza (AKİS) sürücüsü yüklü değil"),
    ("Kart sürücüsünü kaldırıp", "AKİS sürücüsünü kaldırıp"),
    ("kart sürücüsü kurulur", "AKİS sürücüsü kurulur"),
    ("sürücüsü kartı işletim sistemine tanıtırken", "sürücüsü USB e-imza cihazını işletim sistemine tanıtırken"),
]
KEEP_BEFORE = ("kimlik ", "Kimlik ", "kredi ", "Kredi ", "SIM ", "akıllı ", "Akıllı ", "AKİS ", "mali mühür ", "Mali mühür ")
KEEP_AFTER = (" İzleme", " bulunamadı", " kütüphane", " Görünmüyor", " görünmüyor", " okuyucu", " Okunmuyor", " İşletim")
WORD = re.compile(r"\b(K|k)art(ınızın|ınızı|ınıza|ınız|larında|ları|ını|ının|ın|ı|a|ta)?\b")
SUF2 = {"": "", "ı": "ı", "ını": "ını", "ının": "ının", "ın": "ın", "a": "a", "ta": "ta", "ınız": "ınız", "ınızı": "ınızı",
        "ınızın": "ınızın", "ınıza": "ınıza", "ları": "ları", "larında": "larında"}

def word_rep(s):
    out = []; last = 0
    for m in WORD.finditer(s):
        before = s[max(0, m.start() - 12):m.start()]
        after = s[m.end():m.end() + 12]
        if before.endswith(KEEP_BEFORE) or after.startswith(KEEP_AFTER) or (m.start() > 0 and s[m.start()-1] in "/#-_"):
            continue
        if before.endswith(("e-imza ", "E-imza ", "USB ")):
            continue
        out.append(s[last:m.start()])
        out.append(("Cihaz" if m.group(1) == "K" else "cihaz") + SUF2[m.group(2) or ""])
        last = m.end()
    out.append(s[last:])
    return "".join(out)

def visible_only(s, fn):
    # yalnız etiket dışı metin + JSON-LD metin değerleri; href/src/class gibi öznitelikleri koru
    parts = re.split(r"(<[^>]+>)", s)
    return "".join(p if p.startswith("<") else fn(p) for p in parts)

n2 = 0
for f in BLOGS2:
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8", newline="").read(); o = s
    for a, b in PRE2:
        s = s.replace(a, b)
    s = visible_only(s, word_rep) if f.endswith(".html") else word_rep(s)
    if s != o:
        open(f, "w", encoding="utf-8", newline="").write(s); n2 += 1
print("2. tur güncellenen dosya:", n2)

# --- 3. tur: tek tük kalanlar ---
LAST = [
    ("iletisim.html", "ve karta yüklenir", "ve USB e-imza cihazına yüklenir"),
    ("index.html", "mevcut karta yeni sertifika", "mevcut USB e-imza cihazına yeni sertifika"),
    ("index.html", "Kart sürücüsü, Java ve tarayıcı eklentisi", "E-imza (AKİS) sürücüsü, Java ve tarayıcı eklentisi"),
    ("karsilastir.html", "Karta yeni sertifika yüklenir", "USB e-imza cihazına yeni sertifika yüklenir"),
    ("blog/e-imza-mobil-imza-farki.html", "Karta erişim için PIN kodu gerekir", "Cihaza erişim için PIN kodu gerekir"),
]
for f, a, b in LAST:
    s = open(f, encoding="utf-8", newline="").read()
    if a in s:
        open(f, "w", encoding="utf-8", newline="").write(s.replace(a, b)); print("3. tur:", f)
