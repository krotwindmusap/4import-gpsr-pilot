# Panel administratora

Panel jest dostępny pod `/admin` po uruchomieniu wersji serwerowej. Autoryzację kontroluje serwer przez zmienną środowiskową `GPSR_ADMIN_TOKEN`; token nie znajduje się w kodzie ani w przeglądarce. Nie dodawaj go do plików projektu, repozytorium ani zrzutów ekranu.

## Konfiguracja w Windows PowerShell

Wygeneruj losowy klucz o długości co najmniej 32 znaków i ustaw go tylko dla bieżącego procesu serwera:

```powershell
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$bytes = New-Object byte[] 48
$rng.GetBytes($bytes)
$rng.Dispose()
$env:GPSR_ADMIN_TOKEN = [Convert]::ToBase64String($bytes)
python server.py
```

Po restarcie nowa sesja wymaga ponownego ustawienia zmiennej. W środowisku produkcyjnym skonfiguruj ją w managerze sekretów / panelu hostingu i udostępniaj panel wyłącznie przez HTTPS.

## Zakres i audyt

Panel pokazuje firmy, członków, pakiety, projekty, dokumenty, historię SKU i aktywność. Zmiany ról, pakietów, projektów i dokumentów zapisują się w dzienniku administracyjnym. Sesja administratora wygasa po 30 minutach. Akcje edycji projektu mają kontrolę wersji, aby nie nadpisać nowszych zmian klienta.

Przydzielaj dostęp tylko osobom zespołu, które obsługują klientów. Panel daje szerokie uprawnienia do danych klientów.
