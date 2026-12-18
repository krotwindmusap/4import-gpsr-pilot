# 4IMPORT GPSR — plan rozwoju

Plan prowadzi od obecnego prototypu do wersji gotowej do pilotażu i sprzedaży. Kolejność uwzględnia bezpieczeństwo informacji o oznaczeniach oraz potrzeby firm z dużymi katalogami.

## Zrobione w koncepcie

- [x] Nowy `index.html` jako strona główna projektu; stary ekran logowania i panel pozostają dostępne osobno.
- [x] Dwie ścieżki wejścia: pojedynczy produkt i większy katalog.
- [x] Osobne wyjaśnienie etykiety fizycznej oraz danych do oferty online.
- [x] Sekcja kategorii z przykładami danych do sprawdzenia dla zabawek, elektroniki i pozostałych produktów.
- [x] Podgląd etykiety opisany jako przykład; ostrzeżenia i oznaczenia pokazane jako zależne od produktu.
- [x] Menu mobilne i obsługa ograniczenia animacji w ustawieniach systemowych.
- [x] Wstępna matryca urzędowych źródeł i kategorii w `GPSR-MACIERZ-REGUL.md`, z odnośnikami i datą przeglądu.
- [x] W kreatorze wymagany wybór kategorii i łańcucha dostaw; dodano checklistę przed publikacją oferty online.
- [x] W aplikacji rozdzielono fizyczny podgląd/druk od podglądu oferty online; wspólne dane produktu mogą zasilić oba wyniki.

## Kolejne prace — w tej kolejności

### 1. Reguły i źródła wymagań

- [x] Przygotować pierwszą wersję macierzy kategorii: właściwe przepisy, dane do zebrania i warunkowe oznaczenia.
- [x] Odróżnić wymagania GPSR od przepisów szczególnych, np. dla zabawek, urządzeń elektrycznych, baterii i opakowań.
- [x] Dołączyć źródła urzędowe i datę przeglądu 16.12.2026; przed produkcją dodać właściciela każdej reguły i historię zmian.
- [x] Usunąć domyślne założenie o CE/0–3/WEEE/bateriach; decyzja o oznaczeniu zależy od wybranej kategorii i potwierdzenia danych.

### 2. Kreator zależny od produktu

- [x] Ułożyć kroki kreatora: produkt/kategoria → podmioty → bezpieczeństwo → oznaczenia i podgląd.
- [x] Dla zabawek pytać o wiek, ostrzeżenie poniżej 36 miesięcy, konkretne zagrożenie i właściwy typ zabawki.
- [x] Dla urządzeń pytać o zasilanie, baterie, WEEE i — dla urządzeń radiowych — RED.
- [x] Pokazać wskazówki i źródło dla wybranego typu oraz braki bez deklarowania automatycznej zgodności.

### 3. Dwa kompletne wyniki

- [x] Zapewnić podgląd i wydruk etykiety fizycznej z rozmiarem, identyfikatorem, podmiotami, ostrzeżeniami i warunkowymi oznaczeniami.
- [x] Zbudować osobny podgląd oferty online z identyfikacją, zdjęciem, danymi podmiotów, ostrzeżeniami i checklistą GPSR.
- [x] Pozwolić wygenerować osobno etykietę fizyczną, ofertę online lub oba widoki z tego samego formularza.
- [ ] Rozszerzyć kontrolę języka na rynki i kanały poza obecną wersją PL oraz ręczne tłumaczenia etykiet.

### 4. Katalog, warianty i dokumenty

- [x] Rozszerzyć import CSV o własne mapowanie kolumn, wykrywanie powtórzonych SKU/modeli i EAN/GTIN oraz eksport raportu brakujących danych; identyfikatory trzeba rozstrzygnąć przed wydrukiem.
- [x] Dodać lokalny w przeglądarce import XLSX pierwszego widocznego arkusza z walidacją limitu wierszy/kolumn i mapowaniem nagłówków.
- [x] Dodać etap podglądu i jawnego zatwierdzenia CSV/TSV/XLSX, XML KSeF FA(3)/UBL oraz tabel wklejonych przed dodaniem ich do kolejki.
- [ ] Dodać odczyt danych z nieustrukturyzowanych faktur PDF/obrazów po ustaleniu metody ekstrakcji i zasad potwierdzania pól.
- [x] Dodać pola grupy/modelu bazowego i wariantu (kolor, rozmiar, wersja), importowane i eksportowane razem z partią.
- [ ] Rozszerzyć istniejące archiwum PDF przypisane do SKU o więcej typów plików i czytelną historię wersji. Dodano wyszukiwanie archiwum po SKU, nazwie pliku i osobie dodającej.
- [x] Zachować eksport etykiet do PDF oraz rozwinąć CSV oferty i raport gotowości katalogu z listą braków.

### 5. Konta firmowe i współpraca

- [x] Zapisywać nazwane profile producenta/importera/osoby odpowiedzialnej jako osobne projekty kontaktowe i wczytywać je do kreatora.
- [x] Dodać obszar firmy, jednorazowe kody zaproszeń ważne 7 dni, role właściciel/administrator/edytor/podgląd oraz wspólny katalog i archiwum w trybie online.
- [ ] Dokończyć statusy pracy i ślad zmian; obecne statusy obejmują kompletność oraz sprawdzenie pozycji, a eksport nie jest jeszcze osobnym stanem.

### 6. Sprzedaż i kanały e-commerce

- [x] Przygotować konkurencyjne pakiety z limitem 2 bezpłatnych etykiet i limitami miesięcznymi; porównanie oraz zastrzeżenia do benchmarku są w `PAKIETY-I-CENNIK-RESEARCH.md`.
- [ ] Podłączyć płatności, zmianę/odnowienie planu, limity użytkowników dla planów i faktury za abonament.
- [ ] Przygotować kanałowe mapowanie Allegro lub innych marketplace’ów po ustaleniu pierwszych kanałów; obecny CSV jest ogólnym plikiem do dopasowania, bez połączenia API.
- [x] Dodać raport gotowości oferty/katalogu oraz eksport listy braków do CSV.
- [x] Dodać w panelu centrum integracji Allegro, Amazon SP-API, Shopify, ERLI i BaseLinker z wymaganiami autoryzacji oraz odnośnikami do oficjalnych API.
- [ ] Zarejestrować publiczne aplikacje, uzyskać role, scope’y i sandboxy; zastąpić lokalne Windows DPAPI produkcyjnym magazynem sekretów.
- [x] Dodać podgląd potwierdzonych zamówień BaseLinker, filtrować po stronie serwera dane do SKU/nazwy/wariantu/ilości i wybranie pozycji do kolejki etykiet.
- [x] Dodać podgląd katalogów BaseLinker z wyborem magazynu i strony; zachować SKU/EAN/nazwę i nie przenosić zapasu jako liczby etykiet.
- [x] Dodać stronicowany podgląd katalogu ERLI oraz podgląd pozycji z inboxu bez potwierdzania odczytu zdarzeń.
- [ ] Po otrzymaniu kluczy przetestować uprawnienia, paginację, deduplikację i filtrowanie PII na rzeczywistych kontach.
- [ ] Dodać następnie eksport ofert i synchronizację zapisów w osobnym przepływie z podglądem i zatwierdzeniem.

- [x] Przygotować plan użycia istniejącej domeny `4import.pl`, mapę ścieżek `/gpsr/`, `/gpsr/app`, `/gpsr/api/...` i kod przycisku GPSR do menu — szczegóły w `4IMPORT-GPSR-STRONA-I-GOOGLE-ADS.md`.
- [x] Przygotować projekt kampanii Google Search z grupami słów, tekstami reklam, wykluczeniami i celem pilotażowej listy zgłoszeń; kampania pozostaje nieopublikowana.

Pakiety widoczne na stronie mają status koncepcyjny. Płatności nie są pobierane; limity, podatki, operator i fakturowanie nie zostały skonfigurowane.

### 7. AI — decyzja później

- [ ] Po decyzji właściciela produktu ocenić rozpoznawanie produktu ze zdjęcia, ekstrakcję danych z faktur i koszt modeli AI.
- [ ] Przed uruchomieniem określić zgodę użytkownika, retencję zdjęć/dokumentów, źródła danych i obowiązkową weryfikację wyniku.

### 8. Gotowość do pilotażu i uruchomienia

- [ ] Uzupełnić regulamin, politykę prywatności, informacje o retencji danych i procedurę usuwania konta/dokumentów.
- [x] Udostępnić rejestrację i logowanie e-mail/hasło bez kodu zaproszenia; dodać szkic Google Identity Services z tokenem weryfikowanym po stronie serwera.
- [x] Zapisać Google Web Client ID w lokalnej konfiguracji; użytkownik potwierdził dodanie źródła testowego `http://127.0.0.1:8765` w Google Cloud.
- [ ] Dodać źródło produkcyjne `https://4import.pl`, wdrożyć HTTPS, zainstalować `requirements-google-auth.txt` i skonfigurować potwierdzanie e-maila oraz odzyskiwanie hasła.
- [ ] Sprawdzić dostępność, bezpieczeństwo kont, kopie zapasowe, obsługę błędów i zachowanie danych przy imporcie masowym.
- [ ] Przejść ścieżki na telefonie i komputerze z importerem małego katalogu oraz firmą z dużą liczbą SKU.
- [ ] Wdrożyć landing pod `https://4import.pl/gpsr/`, wstawić przycisk GPSR do menu CMS i skonfigurować HTTPS dla `/gpsr/app` oraz `/gpsr/api/*`.
- [ ] Ustalić pocztę transakcyjną, płatności i proces wsparcia klienta.
- [ ] Skonfigurować pomiar potwierdzonego zgłoszenia pilotażowego i zakupu z poszanowaniem zgód; zatwierdzić budżet i treść, po czym utworzyć kampanię Search w Google Ads.
- [ ] Uruchomić pilotaż z rzeczywistymi produktami i poprawić kreator na podstawie zgłoszonych braków.

## Zasada produktowa

4IMPORT GPSR ma pomagać zebrać, sprawdzić i przygotować informacje. Wymagania oraz oznaczenia muszą wynikać z kategorii, cech produktu, rynku docelowego i dokumentacji. Wygenerowany projekt nie zastępuje oceny bezpieczeństwa ani potwierdzenia zgodności przez właściwy podmiot.

## Osiem usprawnień produktu — postęp 18.12.2026

- [x] **1. Dwie ścieżki rozpoczęcia:** przycisk dla pojedynczego produktu otwiera po logowaniu kreator produktu; duży katalog otwiera kolejkę seryjną.
- [x] **2. Masowe uzupełnianie danych:** dla zaznaczonych pozycji można wypełnić puste pola wspólnymi danymi podmiotów; wartości już wpisane dla modelu są zachowane, a przegląd dokumentacji zostaje unieważniony.
- [x] **3. Widoczne wykorzystanie pakietu:** dodano pasek limitu etykiet w panelu. Limity nadal są koncepcyjne; płatności i automatyczna zmiana pakietu pozostają do podłączenia.
- [~] **4. Historia operacji:** online zdarzenia są zapisywane po stronie serwera w obszarze firmy, a w trybie lokalnym w przeglądarce. Obejmuje użycie limitu, podgląd/druk/eksport i zmianę hasła; to historia operacyjna, nie dowód zgodności ani dokument audytowy. Pełny ślad zmian każdego pola pozostaje do zrobienia.
- [~] **5. Wyjście dla kanałów:** dodano nagłówki eksportu CSV dla uniwersalnego GPSR, Allegro, Amazon, Shopify, ERLI i BaseLinker. To szablony do ręcznego mapowania/importu, nie potwierdzone oficjalne feedy ani synchronizacja API; trzeba sprawdzić je z aktualnym importerem każdego kanału.
- [x] **6. Źródła i wymagania:** kreator pokazuje wskazówkę i link do źródła urzędowego z odniesieniem do matrycy; decyzje o CE, wieku, bateriach i WEEE pozostają zależne od konkretnego produktu.
- [~] **7. Bezpieczeństwo konta:** dodano zmianę hasła z weryfikacją obecnego hasła, haszowaniem scrypt i wylogowaniem pozostałych sesji; dotyczy kont z hasłem. Weryfikacja adresu e-mail, reset hasła przez e-mail i usuwanie konta wymagają skonfigurowanej poczty transakcyjnej oraz zatwierdzonego procesu retencji.
- [x] **8. Kontrola pilotażu:** utworzono `PILOT-CHECKLIST.md` z przykładowymi kategoriami, przepływami katalogowymi, kontem, eksportem i ograniczeniami pilota. Checklistę trzeba przejść na rzeczywistych kontach i produktach przed sprzedażą.
