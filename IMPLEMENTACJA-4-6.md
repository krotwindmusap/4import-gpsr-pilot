# Implementacja punktów 4–6

Status: pierwsza iteracja wdrożona w projekcie. Szczegóły i pozostałe elementy są oznaczone poniżej.

## 4. Katalog, warianty i dokumenty

- Wykorzystać istniejący import CSV/TSV, arkusz, XML faktury FA(3)/UBL i kolejkę do 500 wierszy.
- [x] Wykrywać powtórzone SKU i blokować wydruk do ręcznego rozstrzygnięcia; system nie scala wpisów automatycznie.
- [x] Dodać pola grupy/modelu bazowego i wariantu do formularza, importu, zapisu i eksportu.
- [x] Zachować archiwum PDF przypisane do SKU, wyszukiwane po SKU/nazwie i wyświetlające osobę dodającą w obszarze firmy.
- [x] Dodać eksport raportu gotowości z brakami, duplikatami, danymi podmiotów, ostrzeżeniami i URL zdjęcia.
- [ ] Dodać XLSX i rozszerzyć archiwum o inne formaty plików oraz pełną historię wersji.

## 5. Konta firmowe i współpraca

- [x] Utworzyć firmowy obszar roboczy niezależny od nazwy konta; stare konta podczas migracji otrzymują własny prywatny obszar.
- [x] Zaproszenia przez jednorazowy token i jawne członkostwo; token wygasa po 7 dniach.
- [x] Role: właściciel, administrator, edytor katalogu i tylko podgląd; zapisy są blokowane po stronie serwera dla roli podglądu.
- [x] Wspólny katalog szkiców i dokumentów PDF.
- [x] Nie udostępniać danych przez samo dopasowanie nazwy firmy.
- [x] W trybie lokalnym ukryć współpracę zespołową; dane pozostają na urządzeniu.
- [ ] Dodać usuwanie członków, audyt zmian i zaproszenia adresowane do konkretnego e-maila.

## 6. Sprzedaż i kanały e-commerce

- [x] Zachować ogólny eksport CSV oferty i wyraźnie wskazać, że nie jest integracją API.
- [x] Dodać raport gotowości oferty z identyfikatorem, zdjęciem, producentem, osobą odpowiedzialną, ostrzeżeniami i sprawdzeniem dokumentacji.
- [ ] Przygotować mapowanie kanałowe Allegro po zatwierdzeniu zakresu pól i sposobu integracji.
- [x] Oznaczyć pakiety jako koncepcyjne i ujawnić, że płatności nie są aktywne.
- [ ] Dodać płatności po wybraniu operatora, limitów pakietów, warunków podatkowych i danych rozliczeniowych.

## Kolejność wdrażania

1. Duplikaty, braki i raport importu.
2. Grupy produktów i warianty.
3. Profile oraz archiwum dokumentów dla katalogu.
4. Model firmy, zaproszenia i role po migracji bazy danych.
5. Raport gotowości oferty oraz formaty eksportu kanałowego.
6. Pakiety, płatności i abonamenty po ustaleniu warunków handlowych.
