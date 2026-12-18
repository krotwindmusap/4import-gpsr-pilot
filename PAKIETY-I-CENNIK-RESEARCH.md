# 4IMPORT GPSR — porównanie cen i pakiety

Przegląd publicznych ofert: 18.12.2026. Ceny konkurencji mogą się zmienić; sprawdzono strony cenników bez logowania. To porównanie narzędzi programowych. Usługi EU Responsible Person, audyty eksperckie, badania i certyfikacja mają inny zakres i nie są porównywalne z samym generatorem.

## Porównanie publicznych cen

| Firma / oferta | Cena publiczna | Zakres widoczny w cenniku | Jak porównujemy |
|---|---:|---|---|
| ohdock EU Pro | od €12/mies. (ok. 53,48 zł) | Uzupełnianie AI ze zdjęcia/linku, etykiety hurtowe z arkusza, zapisane karty zgodności, eksport ofert; generator etykiet pojedynczych jest również dostępny bezpłatnie | Najbliższy punkt odniesienia dla pakietu Start, choć ich darmowa oferta jest szersza w etykietach pojedynczych |
| LabelGenPro Pro | €79/mies. (ok. 352,06 zł) | 500 etykiet/mies., do 500 produktów, 1500 kredytów AI, QR dynamiczne, dokumenty, eksport zbiorczy, API i priorytetowe wsparcie | Punkt odniesienia dla wysokiego limitu Business; funkcje nie są identyczne |
| GPSR Generator | Strona podaje historyczne plany $9,99/mies. i $79/rok, ale informuje obecnie, że nowe subskrypcje są zamknięte | Podgląd ze znakiem wodnym i wcześniej oferowane kredyty eksportowe | Nie używamy jako aktywnego benchmarku ceny |
| Optimalcert Starter | €120/rok dla maks. 2 typów produktów; €10/mies. + €40 konfiguracji | Usługa EU Responsible Person, dokumentacja, wskazówki i wsparcie | Usługa reprezentacji i doradztwa, a nie generator SaaS; wyłączona z bezpośredniego porównania |
| EAS GPSR 1 | €199/rok za 1 typ produktu | EU Authorised Representative, dokumentacja, instrukcje marketplace i wsparcie | Usługa reprezentacji, nie tylko oprogramowanie |

Przeliczenie euro na złote dla porównania: referencyjny kurs ECB z 17.12.2026, 1 EUR = 4,4565 PLN. ECB zaznacza, że kurs referencyjny służy informacji; ceny 4IMPORT pozostają w PLN i nie są automatycznie indeksowane kursem.

## Proponowany cennik 4IMPORT

Kwoty miesięczne netto, bez AI, przedstawicielstwa, badań, certyfikacji ani eksperckiego audytu. W każdym pakiecie klient zachowuje odpowiedzialność za dane i ich sprawdzenie z dokumentacją produktu.

| Pakiet | Cena | Limit | Użytkownicy | Zakres i ograniczenia |
|---|---:|---:|---:|---|
| Bezpłatny | 0 zł | 2 różne produkty łącznie, jednorazowo | 1 | Ręczne utworzenie; etykieta fizyczna, dane online lub oba widoki. Po wykorzystaniu dwóch miejsc dalsze generowanie wymaga płatnego pakietu. Bez integracji API. |
| Start | 45 zł/mies. | 50 produktów w miesiącu | 1 | Pojedyncze produkty lub import CSV/XLSX w ramach limitu; fizyczny i online wynik; 5 obecnych języków. Bez zespołu i integracji API. |
| Pro | 149 zł/mies. | 250 produktów w miesiącu | do 3 | Import seryjny, warianty, wspólne projekty firmy, eksport danych ofertowych; bez automatycznej publikacji i synchronizacji marketplace. |
| Business | 309 zł/mies. | 500 produktów w miesiącu | do 10 | Duże katalogi, wspólny obszar firmy i archiwum dokumentów. Integracje API dopiero po ich uruchomieniu i osobnej autoryzacji. |

Limit dotyczy unikalnego produktu rozpoznanego po EAN albo SKU/modelu i wariancie. Liczba fizycznych kopii nie zużywa dodatkowego limitu; wygenerowanie jednocześnie wyniku do druku i oferty online dla tego samego produktu liczy się jako jeden produkt. Bezpłatne dwa produkty są limitem całego konta/obszaru firmy, a nie limitem odnawianym co miesiąc.

### Sprawdzenie założenia „10% taniej”

- Start: €12 × 4,4565 = ok. 53,48 zł. Cena 45 zł jest ok. 15,8% niższa.
- Business: €79 × 4,4565 = ok. 352,06 zł. Cena 309 zł jest ok. 12,2% niższa.
- To porównanie samych cen planów, nie równoważności funkcji. ohdock i LabelGenPro pokazują obecnie funkcje AI/API lub szersze darmowe narzędzia, których 4IMPORT jeszcze nie oferuje. Nie należy reklamować pakietu jako „10% tańszego za te same funkcje”. Bezpieczniejsza komunikacja: „proponowana cena niższa od wskazanych planów płatnych; zakres funkcji jest inny”.

## Reguły naliczania w prototypie

- Tworzenie konta nie wymaga kodu pilotażowego; hasło nadal musi mieć co najmniej 8 znaków. Kod zespołu jest opcjonalny i służy do dołączenia do istniejącej firmy.
- Bezpłatny limit jest liczony po stronie serwera dla kont online i w pamięci przeglądarki przy otwarciu pliku lokalnego.
- Przy przekroczeniu limitu generowanie pojedyncze, seryjne i eksport produktu online jest blokowane komunikatem o potrzebie wyboru pakietu.
- Konta otrzymują obecnie plan `free`. Cennik pakietów jest pokazany w interfejsie, a limity Start/Pro/Business są przygotowane po stronie serwera, lecz nie są aktywowane przez płatność.
- Płatność, zmiana planu, odnawianie limitu miesięcznego, limity członków zespołu oraz faktury nie są jeszcze podłączone. Do czasu integracji płatności zakup pakietu nie może być sfinalizowany w aplikacji.
- Tryb lokalny jest demonstracją dla jednej przeglądarki; limit można wyzerować przez wyczyszczenie danych przeglądarki. Nie jest to mechanizm sprzedaży ani zabezpieczenie produkcyjne.

## Źródła

- [ohdock — polski cennik](https://ohdock.com/pl/pricing/)
- [ohdock — zakres EU Pro i pojedynczego pakietu GPSR](https://ohdock.com/pl/eu-compliance/gpsr-risk-assessment/)
- [LabelGenPro — oferta i ceny Pro](https://labelgenpro.com/)
- [GPSR Generator — ceny i status nowych subskrypcji](https://gpsrgenerator.com/pricing)
- [Optimalcert — ceny usługi EU Responsible Person](https://gpsr.optimalcert.com/)
- [EAS — cennik usługi GPSR](https://help.easproject.com/hc/en-gb/articles/5029897393439-EAS-GPSR-Compliance-Service)
- [ECB — referencyjny kurs EUR/PLN z 17.12.2026](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261217.pdf)
