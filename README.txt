4IMPORT GPSR — yerel paket pilotażowy

Tryb lokalny — bez serwera
Kliknij dwukrotnie index.html. Panel klienta otworzysz z przycisku „Rozpocznij pilotaż”.
Projekty zapisują się w przeglądarce na tym komputerze. Archiwum PDF wymaga
aktualnego Chrome lub Edge. Tryb lokalny nie tworzy kont klientów i nie
synchronizuje danych pomiędzy komputerami.

Tryb pilota online
1. Uruchom python server.py.
2. Otwórz w przeglądarce adres wyświetlony w terminalu.
3. Utwórz bezpłatne konto albo zaloguj się. Kod zespołu jest opcjonalny i służy
   do dołączenia do istniejącej firmy. Następnie otwórz kreator w nowej karcie.

W obu trybach można zapisać projekt pojedynczy, serię albo zestaw danych firm.
Dokumenty PDF dodawaj według modelu / SKU z poziomu archiwum. Zdjęcia nie są
zapisywane z projektem.

W pilocie online konta z jednego obszaru firmy widzą wspólne projekty i dokumenty.
Właściciel lub administrator może wygenerować jednorazowy kod zaproszenia dla
nowej osoby (ważny 7 dni) i przypisać rolę administratora, edytora lub podglądu.
Tożsamość firmy wynika z członkostwa utworzonego tym kodem, a nie z podobnej
nazwy wpisanej w profilu. Funkcje zespołu nie działają w trybie otwarcia pliku.

Import serii wykrywa powtórzone SKU/model i EAN/GTIN; takie pozycje wymagają
ręcznego rozstrzygnięcia przed wydrukiem.
Pozycje możesz grupować wspólnym polem modelu bazowego, opisać wariantem i
eksportować URL zdjęcia wraz z ogólnymi danymi oferty. Raport CSV pokazuje
brakujące informacje; nie ocenia zgodności produktu.

Pierwsza matryca urzędowych źródeł i zasad kategorii jest w GPSR-MACIERZ-REGUL.md.
Plan wdrożenia znajduje się w PLAN-ROZWOJU.md. W kreatorze wybierz kategorię
oraz łańcuch dostaw przed przygotowaniem podglądu.
Propozycje pakietów, limity 2 bezpłatnych etykiet i porównanie cen są w
PAKIETY-I-CENNIK-RESEARCH.md. Konto można utworzyć bez kodu; bezpłatny limit
dotyczy dwóch unikalnych produktów. Płatności i aktywacja pakietów nie są jeszcze
podłączone.
Panel ma przygotowany przycisk Google Sign-In; aktywacja wymaga OAuth Web Client
ID i domeny HTTPS. Client ID jest zapisany w google-client-id.txt; zmienna
GOOGLE_CLIENT_ID ma pierwszeństwo, jeśli jest ustawiona. Szczegóły konfiguracji
oraz brakujące kroki są w GOOGLE-SIGNIN-SETUP.md. Zależność serwera Google:
   python -m pip install -r requirements-google-auth.txt

Plan połączeń Allegro, Amazon SP-API, Shopify, ERLI i BaseLinker znajduje się
w INTEGRACJE-API.md. W panelu jest centrum integracji z oficjalnymi instrukcjami.
Import XLSX obsługuje pierwszy widoczny arkusz, maksymalnie 5000 wierszy i 200 kolumn;
plik jest analizowany w przeglądarce. Jedna seria obejmuje maksymalnie 500 pozycji.
Import pliku lub tabeli pokazuje rozpoznane pola do kontroli; dopiero zaznaczone
i zatwierdzone pozycje są dodawane do kolejki etykiet.

Pilot zawiera formularze zapisu, kontroli i odłączenia kluczy BaseLinker oraz
ERLI. Podglądy zamówień i katalogów pozwalają wybrać pozycje i dodać je do
serii etykiet; rzeczywiste pobieranie wymaga kluczy API. Klucze są szyfrowane
lokalnie przez Windows DPAPI. Test Base.com `getOrderStatusList` zakończył się
powodzeniem; lokalny testowy klucz usunięto. OAuth Allegro, Amazon i Shopify
nie są jeszcze wdrożone. Docelowy adres GPSR to `https://4import.pl/gpsr/`.
Praca online wymaga routingu HTTPS w istniejącej domenie, rejestracji aplikacji
i produkcyjnego magazynu sekretów; DPAPI pozostaje mechanizmem lokalnego pilota.

W trybie online dane pozostają w data/gpsr.sqlite3 w rozpakowanym katalogu.
Zatrzymaj serwer (Ctrl+C) przed skopiowaniem pliku bazy jako kopii zapasowej.
Wpisy na listę pilotażową nie wysyłają e-maili. Eksport dla operatora:
   python server.py --export-waitlist > zgloszenia.csv

Projekty PL, EN, DE, CS i SK
Wybierz język etykiety, wpisz sprawdzone tłumaczenia produktu, informacji
bezpieczeństwa i pozostałych użytych pól. Potwierdź sprawdzenie dokumentacji.
Wydruk serii używa jednego języka. Tekst do Allegro pozostaje po polsku.

Stroną GPSR jest index.html, docelowo pod `https://4import.pl/gpsr/`.
Strona gpsr-demo.html zawiera zgłoszenie do pilotażu i logowanie, a workspace.html
— panel roboczy pod `/gpsr/app`. Przygotowano też mapę ścieżek i wstawkę
przycisku GPSR do menu 4import.pl w `4IMPORT-GPSR-STRONA-I-GOOGLE-ADS.md`.
Tryb lokalny służy do pracy na jednym komputerze; pilot online używa kont i danych
przechowywanych przez serwer. Samo opublikowanie plików strony nie uruchamia panelu
online — hosting musi kierować `/gpsr/app` i `/gpsr/api/*` do aplikacji po HTTPS.
Kampania Google Search jest przygotowana jako dokument i nie została uruchomiona.

Pakiet służy do pilotażu na jednym komputerze. Serwer wiąże się z 127.0.0.1.
Wymaga Pythona 3.11 lub nowszego, bez dodatkowych bibliotek. Przed wystawieniem
w internecie potrzebne są produkcyjne wdrożenie HTTPS, przegląd bezpieczeństwa,
zasady obsługi i prywatności oraz rozliczenia. Nie używaj kodu zaproszenia
ani haseł z pilotażu jako danych produkcyjnych.
