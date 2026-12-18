# Integracje API — 4IMPORT GPSR

Stan przeglądu dokumentacji: 18.12.2026. Panel `workspace.html` zawiera centrum integracji i odnośniki do rejestracji. Właściciel lub administrator może zapisać i sprawdzić klucze ERLI/BaseLinker. Dodano podgląd potwierdzonych zamówień BaseLinker, przegląd katalogów BaseLinker oraz stronicowany podgląd produktów ERLI. Test połączenia Base.com z metodą `getOrderStatusList` zakończył się statusem `SUCCESS`; testowy klucz usunięto z lokalnej bazy po teście. Nie pobierano katalogu ani zamówień. Rzeczywisty import katalogu pozostaje do sprawdzenia. OAuth Allegro, Amazon i Shopify pozostaje kolejnym etapem.

## Zakres

Integracje mają dostarczać do kreatora identyfikatory produktów, nazwy, warianty i — tam, gdzie jest to potrzebne — ilości z pozycji zamówień. Kolejność: pobranie danych → mapowanie kolumn/pól → wykrycie duplikatów → podgląd → ręczne zatwierdzenie importu do kolejki GPSR.

Na pierwszym etapie API działa wyłącznie w trybie odczytu. Nie publikujemy ofert, nie zmieniamy cen/stanów i nie aktualizujemy statusów zamówień.

## Dostawcy i autoryzacja

| System | Uwierzytelnianie | Wymagania przed uruchomieniem |
| --- | --- | --- |
| Allegro | OAuth 2.0 Authorization Code; token Bearer | Aktywne konto i 2FA, publiczna aplikacja dla SaaS, Client ID/Secret, minimalny zakres odczytu. Proponowany callback: `https://4import.pl/gpsr/api/oauth/allegro/callback` — endpoint do wdrożenia po konfiguracji hostingu HTTPS. Publiczne aplikacje wymagają weryfikacji i dokumentacji technicznej. |
| Amazon SP-API | OAuth 2.0 przez Login with Amazon dla aplikacji publicznej, token LWA; podpisywanie żądań SP-API zgodnie z wymaganiami Amazon | Rejestracja Solution Provider, kwalifikacja ról i wymogów ochrony danych; aplikacja publiczna wymaga autoryzacji sprzedawcy i publikacji/akceptacji w Appstore. Dla marketplace’ów UE endpoint regionalny `sellingpartnerapi-eu.amazon.com`. |
| Shopify | OAuth Authorization Code Grant dla aplikacji niezależnej od Shopify Admin | Aplikacja w Dev Dashboard, domena i dozwolony callback HTTPS, najmniejsze scope’y. Zacząć od `read_products`; zakres zamówień rozpatrzyć osobno ze względu na dostęp do danych klienta. |
| ERLI | Klucz API jako Bearer | Sprzedawca włącza „Własna integracja po API” i generuje klucz. Produkcja: `https://erli.pl/svc/shop-api`; rynek można podać przez `X-ERLI-MARKET` (PL/DE). Sandbox ma oddzielną domenę i osobne dane dostępowe przydzielane przez BOK. |
| BaseLinker / Base | Token użytkownika w nagłówku `X-BLToken` | Właściciel konta generuje token w panelu. Prośby do `https://api.baselinker.com/connector.php` zawierają metodę i JSON parametrów. Pierwszy test połączenia może użyć `getOrderStatusList`, który nie pobiera danych kupujących. |

## Minimalizacja danych zamówień

Z zamówienia do kolejki GPSR wolno przenieść wyłącznie `SKU`, nazwę produktu, wariant, liczbę sztuk, nazwę kanału oraz techniczny identyfikator zamówienia jako ślad pochodzenia. Nie kopiować nazwisk, adresów, telefonu, e-maila, płatności ani danych przesyłki do kartoteki produktu.

Odbiór zamówień ma być przyrostowy i idempotentny. BaseLinker `getOrders` zwraca maksymalnie 100 zamówień; dokumentacja zaleca pobierać potwierdzone zamówienia z użyciem `date_confirmed_from` i przesuwać kursor na kolejną sekundę po ostatnim przetworzonym rekordzie. W pierwszej synchronizacji należy stronicować aż odpowiedź zawiera mniej niż 100 pozycji. Zapisujemy kursor synchronizacji i identyfikator źródłowy, rozpoznajemy ponowne dostarczenie tych samych zdarzeń i pokazujemy użytkownikowi podgląd przed dopisaniem pozycji.

## Bezpieczeństwo i stan pilota

- W pilocie lokalnym tokeny ERLI/BaseLinker są szyfrowane Windows DPAPI przed zapisem w SQLite. Odszyfrowanie jest ograniczone do procesu działającego na tym samym koncie Windows. To ochrona dla lokalnego pilota, nie produkcyjny magazyn sekretów. W wersji online użyć zarządzanego magazynu sekretów lub klucza spoza bazy, z separacją tenantów.
- Klient dostaje jedynie konfigurację niesekretną i stan połączenia; token nie wraca do przeglądarki. Test BaseLinker wywołuje `getOrderStatusList`. Test ERLI odpytuje inbox, ale odpowiedź nie jest zapisywana ani wyświetlana i zdarzenia nie są potwierdzane.
- Nigdy nie umieszczać `client_secret`, tokenu OAuth, klucza ERLI ani tokenu BaseLinker w `localStorage`, kodzie HTML/JS, logach lub plikach wersjonowanych.
- Oddzielić token dla każdego obszaru firmy i użytkownika-konektora. Dodać rotację, odłączenie, kontrolę zakresów, log zmian oraz ochronę przed SSRF przy callbackach i testach API.
- Ograniczyć zakresy do odczytu. Dodawanie/zmiana ofert, cen, stanów lub statusów będzie osobnym etapem, z podglądem zmian i potwierdzeniem.
- Ustawić `state`, PKCE tam gdzie wspierane, sprawdzenie redirect URI, weryfikację podpisu callbacka oraz ochronę CSRF/replay.

## Wdrożenie

1. Pilot: gotowe zapisywanie, kontrola i odłączanie tokenów BaseLinker/ERLI, podgląd zamówień BaseLinker i ERLI oraz katalogów BaseLinker/ERLI. Każdy podgląd może być dodany do kolejki przez użytkownika.
2. Po otrzymaniu kluczy: przetestować uprawnienia, zakresy, paginację, limity i duplikaty na kontach pilotowych; sprawdzić, czy żaden payload PII nie trafia do przeglądarki ani trwałego katalogu.
3. Rozszerzyć mapowanie i import wariantów po weryfikacji rzeczywistych danych kont; wdrożyć trwałe kursory synchronizacji dopiero po ustaleniu retencji i sposobu deduplikacji.
4. Wykorzystać istniejące `4import.pl`: opublikować stronę GPSR pod `/gpsr/`, skonfigurować ścieżki aplikacji i callback HTTPS oraz produkcyjny magazyn sekretów; nie kupować osobnej domeny.
5. Dodać Allegro i Shopify do odczytu po rejestracji aplikacji; Amazon SP-API po akceptacji ról i wymaganej ocenie ochrony danych.
6. Włączyć eksport lub synchronizację do marketplace’ów dopiero po osobnej specyfikacji, odrębnych uprawnieniach i potwierdzeniu zmian przez użytkownika.

## Oficjalne źródła

- [Allegro — OAuth i scope’y](https://developer.allegro.pl/tutorials/uwierzytelnianie-i-autoryzacja-zlq9e75GdIR)
- [Allegro — lista metod REST API](https://developer.allegro.pl/tutorials/lista-metod-rest-api-allegro-yPyaj0wG3C4)
- [Amazon — onboarding SP-API](https://developer-docs.amazon.com/sp-api/docs/onboarding-overview)
- [Amazon — rejestracja aplikacji SP-API](https://developer-docs.amazon.com/sp-api/lang-en_EN/docs/sp-api-registration-overview)
- [Shopify — uwierzytelnienie aplikacji niezależnej](https://shopify.dev/docs/apps/build/authentication-authorization/authenticate-standalone-apps)
- [Shopify — access scopes](https://shopify.dev/docs/apps/build/authentication-authorization/manage-access-scopes)
- [ERLI — Marketplace API](https://pomoc.erli.pl/dokumentacja-api/)
- [ERLI — wyszukiwanie katalogu produktów](https://pomoc.erli.pl/reference/produkty/post-products-search/)
- [ERLI — zdarzenia inbox (maks. 500, bez automatycznego potwierdzenia)](https://pomoc.erli.pl/reference/inbox/get-inbox/)
- [ERLI — wyszukiwanie zamówień](https://pomoc.erli.pl/reference/zamowienia/post-orders-search/)
- [BaseLinker — dokumentacja API](https://api.baselinker.com/index.php)
- [BaseLinker — lista magazynów/katalogów](https://api.baselinker.com/index.php?method=getInventories)
- [BaseLinker — produkty katalogu i paginacja po 1000](https://api.baselinker.com/?method=getInventoryProductsList)
