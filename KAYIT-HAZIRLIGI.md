# Entegrasyon hesapları — kayıt hazırlığı

## İletişim adresi

Kullanılacak adres: `krotwind.musap@gmail.com`

Bu adres kayıt ve doğrulama iletişimi için kullanılacak. Parolalar, tek kullanımlık kodlar ve API/OAuth sırları bu dosyaya veya proje koduna yazılmayacak.

## Mevcut durum

- Bu bilgisayarda Base.com/BaseLinker paneli açık görünüyor; yeni hesap oluşturmadan önce mevcut şirket hesabının kullanılabilirliği doğrulanmalı.
- Edge'de ERLI ve Allegro satış paneli sekmeleri de bulunuyor; sekme durumu bunlarda etkin oturum olduğunu kanıtlamıyor.
- Projede BaseLinker ve ERLI için yerel pilotta şifreli anahtar saklama, bağlantı kontrolü ve salt okunur önizleme kodu var. Base.com bağlantı kontrolü 18.12.2026 tarihinde başarılı oldu (`getOrderStatusList`); test anahtarı yerel kayıttan silindi.
- Shopify ve Amazon için OAuth entegrasyonu henüz bağlı değil.
- Allegro Developer Apps portalında henüz uygulama yok; kayıt düğmesi hesabı etkinleştirme ve 2FA gereksinimleri karşılanana kadar devre dışı.
- Yeni domain alınmayacak. GPSR sayfası `https://4import.pl/gpsr/` altında planlandı; ana menü bağlantısı için entegrasyon taslağı oluşturuluyor.
- Base.com panelindeki test tokenı hâlâ aktif olabileceğinden kullanıcı tarafından iptal edilmeli; sohbet içinde paylaşılan anahtar tekrar kullanılmamalı.

## Kayıt sırası

1. **Base.com:** bağlantı kontrolü başarılı. Sohbette paylaşılmış test anahtarını Base hesabından iptal et; gerçek katalog testi için yeni, ayrı ve mümkün olan en dar yetkili token üret.
2. **Mevcut ERLI satıcı hesabı:** satıcı panelinden API anahtarı ve gerekli `product:read` / `order:read` erişimini kontrol et. Gerekirse sandbox erişimini ERLI destek ekibinden iste.
3. **Allegro:** hesabı etkinleştir ve iki aşamalı doğrulamayı kullanıcı olarak aç. GPSR başka satıcılara hizmet verecek bir SaaS olacağı için public app türü gerekir. Callback adayı `https://4import.pl/gpsr/api/oauth/allegro/callback`; endpoint ve HTTPS yayını tamamlanınca kaydedilecek. Allegro, public developer kayıt akışının 21.12.2026 tarihinde açılacağını duyurdu.
4. **4import.pl:** ana menüye GPSR bağlantısı ekle ve giriş sayfasını `/gpsr/` altında yayımla. OAuth callback aynı domain üzerinde sabit HTTPS adresi kullanacak.
5. **Shopify:** şirket/dev organizasyonu üzerinden Dev Dashboard'da uygulama oluştur; callback'i `4import.pl` HTTPS alanı altında belirle.
6. **Amazon SP-API:** Solution Provider Portal geliştirici kaydı; şirket, kullanım senaryosu ve güvenlik denetimleri hazır olmalı. Public uygulama onayı/listesi gerekebilir.

## Kullanıcıdan gereken bilgiler

- BaseLinker, ERLI ve Allegro hesaplarından hangileri mevcut ve Krotwind şirketine ait?
- Kayıt şirketi için yasal şirket adı, kayıtlı adres ve NIP/VAT numarası nedir?
- 4import.pl hosting/CMS tarafında `/gpsr/` ve `/gpsr/api/...` yollarını yayımlamak için hangi erişim yöntemi kullanılacak?
- Bu bilgisayarda `krotwind.musap@gmail.com` gelen kutusuna erişim var mı? Doğrulama kodları gerekiyorsa kullanıcı bunları doğrudan doğrulama ekranına girmeli.
- Amazon ve Shopify için hesap/mağaza sahipliği mevcut mu, yoksa yeni satıcı/mağaza hesabı da mı açılacak?

## Resmî kayıt kılavuzları

- [Allegro — OAuth ve uygulama kaydı](https://developer.allegro.pl/tutorials/uwierzytelnianie-i-autoryzacja-zlq9e75GdIR)
- [Allegro — pierwsze kroki i warunki rejestracji](https://developer.allegro.pl/tutorials/pierwsze-kroki-MRwYEoOq0im)
- [Shopify — Dev Dashboard'da uygulama oluşturma](https://shopify.dev/docs/apps/build/dev-dashboard/create-apps-using-dev-dashboard)
- [Amazon — SP-API geliştirici kaydı](https://developer-docs.amazon.com/sp-api/lang-en_EN/docs/sp-api-registration-overview)
- [Amazon — geliştirici onboarding](https://developer-docs.amazon.com/sp-api/docs/onboarding-overview)
