# 4IMPORT GPSR — kontrola gotowości pilota

Stan checklisty: 18.12.2026. Użyj jej przed dopuszczeniem firm do pracy na rzeczywistych produktach. Automatyczne wskaźniki kompletności nie zastępują dokumentacji produktu, oceny ryzyka ani potwierdzenia wymagań dla danego rynku.

## 1. Konto i dostęp

- [ ] Rejestracja e-mail/hasło oraz logowanie poprawnymi i błędnymi danymi.
- [ ] Zmiana hasła wymaga poprawnego obecnego hasła; pozostałe sesje powinny zostać unieważnione.
- [ ] Role owner/admin/editor/viewer mają właściwe prawa do katalogu, zaproszeń i integracji.
- [ ] Przed klientami włączyć HTTPS, weryfikację e-mail, reset hasła i jasną procedurę usunięcia konta.
- [ ] Sprawdzić politykę prywatności, podstawę i okres przechowywania dokumentacji oraz kopie zapasowe.

## 2. Kategorie i oznaczenia

- [ ] Zabawka: odrębne modele/SKU, wiek docelowy, ostrzeżenia i konkretne zagrożenia zgodne z dokumentacją; CE tylko zgodnie z właściwym aktem i deklaracją.
- [ ] Zabawka z małymi częściami: sprawdzić, czy ostrzeżenie o wieku poniżej 36 miesięcy i piktogram wynikają z klasyfikacji, przeznaczenia i zagrożenia.
- [ ] Elektronika: zasilanie, radio, bateria, WEEE, RED/RoHS oraz deklaracja zgodności — każde osobno dla konkretnego modelu.
- [ ] Produkt ogólny dla konsumenta: producent, identyfikacja, importer lub właściwa osoba odpowiedzialna w UE, instrukcje i język kraju sprzedaży.
- [ ] Nie dodawać symbolu recyklingu, baterii, CE lub 0–3 automatycznie bez potwierdzenia, że dotyczy produktu.
- [ ] Sprawdzić fizyczną etykietę w docelowym rozmiarze i osobno podgląd informacji w ofercie internetowej.

## 3. Mały katalog

- [ ] Przejść ścieżkę pojedynczego produktu od konta przez kategorię do podglądu/drukowania.
- [ ] Sprawdzić braki wymaganych pól, komunikaty, wydruk PDF i poprawność polskich znaków.
- [ ] Sprawdzić, że edycja pola bezpieczeństwa lub podmiotu wymaga ponownego potwierdzenia dokumentacji.

## 4. Duży katalog i import

- [ ] Importować CSV, TSV, XLSX, XML KSeF/UBL i tabelę wklejoną; obejrzeć podgląd przed zatwierdzeniem.
- [ ] Sprawdzić mapowanie niestandardowych nagłówków, limit 500 pozycji, warianty i identyfikatory SKU/EAN.
- [ ] Wykryć duplikaty oraz brakujące dane; wyeksportować raport i rozstrzygnąć duplikaty przed etykietowaniem.
- [ ] Zaznaczyć pozycje i użyć „Uzupełnij braki zaznaczonych”; sprawdzić, że istniejące wartości pozycji pozostają bez zmian.
- [ ] Upewnić się, że operacja wspólnego uzupełnienia unieważnia wcześniejsze oznaczenie pozycji jako sprawdzonej.
- [ ] Wykonać podgląd i druk próbny wybranych modeli; nie drukować całej partii bez przeglądu dokumentacji.

## 5. Pakiety i eksport

- [ ] Sprawdzić pasek użycia limitu, darmowy limit 2 modeli oraz limity miesięczne planów.
- [ ] Potwierdzić zachowanie przy powtórnym użyciu tego samego modelu oraz przekroczeniu limitu.
- [ ] Wygenerować plik CSV w każdym kanale i potwierdzić kolejność/nazwy nagłówków z importem klienta.
- [ ] Wyświetlić klientowi, że plik jest szablonem do mapowania: nie jest oficjalnym feedem i nie publikuje ofert ani zmian przez API.
- [ ] Nie pobierać płatności, dopóki operator, taryfy, fakturowanie, podatki i webhooki pakietów nie zostaną skonfigurowane.

## 6. Źródła i ślad pracy

- [ ] Otworzyć link źródłowy z kategorią i matrycę `GPSR-MACIERZ-REGUL.md`; sprawdzić aktualność przed uruchomieniem produkcyjnym.
- [ ] Historia zawiera podgląd, druk, eksport, użycie limitu i zmianę hasła bez przechowywania sekretów API.
- [ ] Opisać historię jako pomoc operacyjną, nie audyt prawny ani potwierdzenie zgodności.

## 7. Kanały API i uruchomienie

- [ ] Testować tokeny wyłącznie w pilocie; usuwać klucze testowe i nie zamieszczać ich w plikach frontendu ani historii.
- [ ] Dla każdej integracji sprawdzić minimalne scope'y, paginację, limity, deduplikację i zakres przesyłanych danych.
- [ ] Zarejestrować publiczne aplikacje OAuth i wymienić lokalny DPAPI na produkcyjny magazyn sekretów przed hostingiem.
- [ ] Przejść UI na komputerze i telefonie, z użytkownikiem małego katalogu i firmą z wieloma wariantami.
- [ ] Sprawdzić kopie bazy danych, odtworzenie, błędy API, bezpieczeństwo sesji, retencję oraz procedurę wsparcia.

## Ograniczenia obecnej wersji

Kanałowe CSV jest szablonem startowym: nagłówki nie zostały potwierdzone z aktualnymi importerami kont sprzedawców. Historia lokalna jest przechowywana w tej przeglądarce; historia serwerowa zapisuje zdarzenia zgłoszone przez UI oraz zużycie limitu. Brakuje poczty transakcyjnej, weryfikacji e-mail, odzyskiwania hasła, płatności, wdrożenia produkcyjnego i niezależnej walidacji prawnej reguł.
