# 4IMPORT GPSR — strona i kampania Google Search

Status: przygotowanie do wdrożenia. Strona i kampania nie zostały opublikowane; nie ustawiono budżetu ani nie uruchomiono reklam.

## Jedna domena, osobna ścieżka

- Strona główna kampanii i SEO: `https://4import.pl/gpsr/`
- Panel rejestracji/logowania: `https://4import.pl/gpsr/gpsr-demo.html`
- Panel roboczy po zalogowaniu: `https://4import.pl/gpsr/app`
- Przestrzeń API: `https://4import.pl/gpsr/api/...`
- Proponowany Allegro callback po wdrożeniu OAuth: `https://4import.pl/gpsr/api/oauth/allegro/callback`

Pilotowe `index.html` przygotowano do publikacji pod `/gpsr/`. `server.py` obsługuje prefiks `/gpsr/`, a panel korzysta z odpowiadających mu ścieżek aplikacji i API. Publiczna strona 4import.pl ma już główne wezwania do wyceny importu i osobne kategorie produktów; GPSR powinien być widocznym, równorzędnym wejściem dla klientów, którzy potrzebują przygotować oznaczenia.

### Przycisk do istniejącego menu

Dodaj w głównym menu obok głównego CTA:

```html
<a href="https://4import.pl/gpsr/" class="gpsr-menu-link"
   aria-label="Poznaj narzędzie 4IMPORT GPSR do przygotowania etykiet produktów">
  GPSR · etykiety produktów
</a>
```

Jeżeli menu przyjmuje tylko krótkie etykiety, użyj tekstu **GPSR** i dodaj obok istniejącego CTA drugie wezwanie **Etykiety produktów**. Link prowadzi bezpośrednio do strony `/gpsr/`, a nie do logowania. Na stronie GPSR pozostaje osobne wezwanie do utworzenia konta lub rozpoczęcia pilotażu.

Nie mam dostępu do źródła ani panelu administracyjnego 4import.pl, więc nie zmieniłem na żywo menu WordPress/CMS. Powyższy fragment i cel linku są gotowe do wstawienia w aktualnym menu.

## SEO strony GPSR

- Tytuł strony: **Etykiety GPSR dla importerów i dużych katalogów | 4IMPORT**
- Opis: **Przygotuj etykiety GPSR i informacje o bezpieczeństwie produktów. Obsługuj pojedyncze produkty lub importuj duże katalogi w 4IMPORT.**
- Kanoniczny adres: `https://4import.pl/gpsr/`
- Główne tematy: etykiety GPSR online, etykiety do druku, import produktów, serie i warianty, dane do oferty online.
- Nie obiecujemy automatycznej zgodności prawnej. Strona informuje, że oznaczenia i obowiązki zależą od konkretnego produktu i jego dokumentacji.

## Google Search — projekt kampanii

**Nazwa robocza:** `PL | Search | 4IMPORT GPSR | Leads`

**Cel:** zgłoszenie firmy do pilotażu przez formularz na stronie. Rejestracja konta wymaga obecnie kodu zaproszenia, więc nie powinna być główną konwersją reklamy. Zakup abonamentu stanie się głównym celem po zatwierdzeniu pakietów, cen i płatności.

**Ustawienia startowe:** Polska, język polski, tylko sieć wyszukiwania Google. Początkowo używaj dopasowania ścisłego i do wyrażenia; oceniaj raport wyszukiwanych haseł przed rozszerzeniem dopasowań. Google zaleca dopasowywać grupy reklam i strony docelowe do tematów słów kluczowych. Kampania Search wymaga przypisanego celu konwersji.

### Grupy i słowa kluczowe

**Etykiety GPSR**

- `[etykiety gpsr]`
- `"etykiety gpsr online"`
- `"generator etykiet gpsr"`
- `"etykieta gpsr do druku"`
- `"etykiety gpsr dla produktów"`

**Importerzy i katalogi**

- `"gpsr dla importera"`
- `"gpsr dla produktów importowanych"`
- `"etykiety gpsr hurtowo"`
- `"seryjne etykiety produktów"`
- `"gpsr duży katalog produktów"`

**Ostrzeżenia i oferta online**

- `"informacje gpsr do oferty online"`
- `"ostrzeżenia gpsr produkty"`
- `"etykieta gpsr zabawka"`

To lista startowa do sprawdzenia w Planerze słów kluczowych i raporcie haseł. Nie zakładamy wolumenu ani kosztu kliknięcia bez danych z konta Google Ads.

### Wykluczające słowa kluczowe na start

Dodaj jako wykluczające i sprawdzaj co tydzień raport haseł:

- praca, zatrudnię, staż, kurs, szkolenie, egzamin
- darmowy wzór, gotowy wzór, generator za darmo
- definicja, co to jest, pdf do pobrania
- znak CE do kupienia, certyfikat CE (jeśli zapytanie szuka samego certyfikatu)

To wstępna lista. Nie wykluczaj automatycznie „cena” ani „druk”, bo mogą oznaczać zamiar zakupu usługi.

### Teksty reklam do przygotowania

**Nagłówki**

- Etykiety GPSR dla importerów
- GPSR dla dużych katalogów
- Etykiety do druku i online
- Dane produktu w jednym miejscu

**Opisy**

- Przygotuj projekty etykiet i informacje do ofert. Importuj produkty i sprawdzaj braki.
- Pracuj na pojedynczym modelu lub całym katalogu. Zacznij od strony 4IMPORT GPSR.
- Wymogi zależą od produktu. Uporządkuj identyfikację, dane podmiotów i ostrzeżenia.

### Pomiar i zgody

- Główna konwersja na start: potwierdzone wysłanie formularza zgłoszenia do pilotażu. Samo otwarcie formularza, kliknięcie GPSR i nieudana walidacja to zdarzenia pomocnicze, nie konwersje.
- Rejestrację konta mierz osobno dopiero wtedy, gdy klient ma kod zaproszenia; zakup abonamentu dopiero po uruchomieniu płatności.
- Po uruchomieniu płatności dodaj zakup/abonament jako konwersję wartościową.
- Dodaj UTM, np. `?utm_source=google&utm_medium=cpc&utm_campaign=gpsr_search&utm_content=etykiety`.
- Przed aktywacją tagów reklamowych skonfiguruj baner zgód i Consent Mode dla ruchu z EOG. Google wskazuje poprawną konfigurację Consent Mode dla reklamodawców z EOG.
- Nie importuj do reklam informacji o produktach klientów, danych zamówień ani danych osobowych.

**Warunki przed publikacją:** wdrożona strona `/gpsr/`, potwierdzony link w głównym menu, działający formularz i polityka prywatności, pomiar zgód/konwersji, zatwierdzone pakiety i budżet. Reklam nie włączaj przed ręczną kontrolą celu, lokalizacji, słów i strony docelowej.

## Przekazanie do wdrożenia

- Pliki `index.html`, `gpsr-demo.html` i `workspace.html` są przygotowane dla katalogu `/gpsr/`; `server.py` ma lokalne aliasy ścieżek do `/gpsr/app` i `/gpsr/api/...`.
- Samo skopiowanie HTML na stronę 4import.pl opublikuje landing, ale nie uruchomi kont i wspólnego panelu. Przed pilotażem online hosting musi skierować `/gpsr/app` i `/gpsr/api/*` do aplikacji po HTTPS.
- Nie zmieniono menu na żywo: w katalogu projektu nie ma źródeł ani dostępu do CMS 4import.pl. Wstawka HTML powyżej jest gotowa dla osoby wdrażającej stronę.
- Nie utworzono ani nie uruchomiono kampanii Google Ads. Brakuje dostępu do konta, potwierdzonego budżetu, gotowej strony z formularzem i sprawdzonego pomiaru zgód.

## Źródła

- [Google Ads — tworzenie kampanii Search](https://support.google.com/google-ads/answer/9510373?hl=en-EN)
- [Google Ads — słowa kluczowe w sieci wyszukiwania](https://support.google.com/google-ads/answer/1704371?hl=en-AYou)
- [Google Ads — typy dopasowania słów kluczowych](https://support.google.com/google-ads/answer/7478529?hl=en-AU-u-fw-mon-mu-celsius)
- [Google Ads — pomiar konwersji](https://support.google.com/google-ads/answer/1722022?hl=en)
