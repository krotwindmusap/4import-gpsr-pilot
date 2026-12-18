# GPSR pilot: kolejność rozwoju

## Zakres wdrażany teraz

1. **Dziedziczenie danych i lista braków** — profile firmy, kategorii, grupy i modelu; przy imporcie uzupełniają wyłącznie puste pola. Lista braków wskazuje dane firmy, producenta / osoby odpowiedzialnej UE, decyzje o ostrzeżeniach, dokumentach oraz warunkowe dane CE, WEEE i baterii.
2. **Historia i raport SKU** — zapis kolejnych wersji produktu przy zapisie partii i korekcie administratora; historia i eksport raportu JSON.
3. **Portal dostawcy** — formularz przez jednorazowy link z terminem ważności; odpowiedzi da się dopasować do produktów SKU i zastosować do brakujących pól. Link należy na razie przekazać dostawcy ręcznie, a dokumenty udostępnić osobnym kanałem.
4. **BaseLinker: synchronizacja zatwierdzana** — mapowanie do długiego pola tekstowego GPSR, podgląd wartości przed i po, jawne potwierdzenie, porównanie aktualnego stanu i obsługa konfliktu. Synchronizacja nie publikuje oferty na marketplace.
5. **Panel administracyjny** — osobna sesja administratora, zarządzanie firmami, rolami i pakietami, korekta/usunięcie projektu i dokumentu, historia SKU, podgląd aktywności i audyt zmian. Konfiguracja klucza: `ADMIN-PANEL-SETUP.md`.

## Kolejne ulepszenia o największej wartości

1. **Walidator kompletności i eksportów** — reguły per kategoria, kontrola danych przed zatwierdzeniem, raport brakujących pól z przypisaniem do osoby i terminem.
2. **Import masowy ze śledzeniem źródła** — szablony CSV/XLSX dla Allegro, Shopify, Erli i BaseLinker; podgląd mapowania; wykrywanie duplikatów po SKU/EAN; możliwość cofnięcia importu.
3. **Proces obsługi zgłoszeń** — formularz pomocy w panelu klienta, powiązanie zgłoszenia z firmą i SKU, przypisanie opiekuna, statusy i historia odpowiedzi. Sam panel administratora nie powinien być kanałem kontaktu klienta.
4. **Wersje, cofanie i porównanie** — czytelne porównanie wersji SKU, przywracanie danych oraz historia, kto i kiedy zmienił każde pole.
5. **Dostęp dla dostawców** — zaproszenia przypięte do firmy i konkretnych SKU, wiele produktów w jednym formularzu, powiadomienia e-mail i upload dokumentów ze skanowaniem oraz kontrolą rozmiaru/typu.
6. **BaseLinker: skala i kontrola** — synchronizacja partiami z limitem i ponawianiem, status per SKU, eksport błędów oraz wybór pól docelowych. Utrzymać podgląd i osobne zatwierdzenie przed każdym zestawem zmian.
7. **Role i ochrona danych** — role operatora wsparcia i administratora, minimalny dostęp domyślny, audyt odczytu/pobrania oraz okres retencji dokumentów.

## Ograniczenia obecnej iteracji

- Funkcje serwerowe (wspólne profile, portal dostawcy, BaseLinker, admin) wymagają uruchomienia `server.py` i bazy SQLite; otwarcie HTML przez `file://` ich nie udostępnia.
- Panel administracyjny pozostaje zamknięty do ustawienia `GPSR_ADMIN_TOKEN` w środowisku serwera.
- Portal dostawcy nie wysyła automatycznych wiadomości i obecnie zbiera nazwy/odnośniki dokumentów, bez przesyłania plików.
- BaseLinker synchronizuje treść do wybranego długiego pola tekstowego produktu po sprawdzeniu SKU i zatwierdzeniu podglądu. To pole informacyjne nie zastępuje odpowiedzialności importera ani weryfikacji prawnej etykiety.
