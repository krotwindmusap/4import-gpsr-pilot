# Google Sign-In — konfiguracja

## Co już przygotowano

- Panel ma miejsce na oficjalny przycisk Google Identity Services.
- Przy braku Client ID panel wyjaśnia, że logowanie wymaga konfiguracji dla witryny HTTPS.
- Serwer obsługuje publiczny endpoint konfiguracji i weryfikację tokenu po stronie backendu przez bibliotekę `google-auth`.
- Zweryfikowany `sub` Google jest unikalnym identyfikatorem. Konto Google o zweryfikowanym e-mailu może utworzyć konto Free lub połączyć się z istniejącym kontem e-mail o tym samym adresie.
- Zapisywany zakres konta obejmuje e-mail, nazwę wyświetlaną jako początkowa nazwa firmy i identyfikator Google. Nie prosimy o Gmail API, Drive ani inne zakresy.
- E-mail/hasło pozostają dostępne osobno. Rejestracja e-mail nie wymaga kodu; weryfikacja adresu e-mail i odzyskiwanie hasła przez e-mail wymagają jeszcze usługi pocztowej.

## Brakująca konfiguracja Google

Google Sign-In używa utworzonego Web OAuth Client ID. W Google Cloud w sekcji **Authorized JavaScript origins** ustaw:

- produkcja: `https://4import.pl`
- dodaj `https://www.4import.pl` tylko wtedy, gdy ta wersja domeny jest używana i przekierowana
- lokalny serwer: `http://127.0.0.1:8765` (wyłącznie do testów; `file:///...` nie jest dozwolonym źródłem Google Identity Services)

W przycisku GIS używany jest popup i odpowiedź tokenowa; redirect URI OAuth nie jest w tym przepływie potrzebny. Google wymaga skonfigurowanego consent screen. Client ID zapisano w `google-client-id.txt`; serwer odczytuje ten plik albo — jeśli ustawiono — zmienną środowiskową `GOOGLE_CLIENT_ID` (ta ma pierwszeństwo).

```powershell
$env:GOOGLE_CLIENT_ID = "...apps.googleusercontent.com"
python server.py
```

Client ID jest publiczny i nie jest hasłem. Obecny przepływ GIS nie potrzebuje OAuth Client Secret; nie kopiuj sekretu z pobranego JSON do folderu strony ani repozytorium. Nie umieszczaj w HTML ani repozytorium klucza prywatnego czy tokenu użytkownika. Produkcyjny proces musi działać za HTTPS. Do obsługi Google tokenów serwer potrzebuje zależności z `requirements-google-auth.txt`.

Przy uruchamianiu bez Client ID e-mail/hasło nadal działa, a panel pokazuje informację, że Google nie jest skonfigurowane. Tryb otwarcia plików przez `file:///` nie obsługuje Google ani prawdziwych kont online.

## Zanim otworzymy rejestrację publicznie

- Wykonać kontrolę OAuth na domenie HTTPS z prawdziwym Google Client ID i włączonym endpointem serwera.
- Uzupełnić politykę prywatności o Google Sign-In, dane konta i retencję oraz opublikować regulamin.
- Dodać potwierdzanie e-maila i bezpieczne odzyskiwanie hasła dla rejestracji e-mail/hasło.
- Dodać ograniczenia prób logowania/Google tokenów i procedurę usuwania konta.

## Źródła techniczne

- [Google Identity Services — utworzenie Client ID](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid)
- [Google Identity Services — weryfikacja tokenu na backendzie](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token)
- [Google Auth Library — weryfikacja ID tokenu Python](https://google-auth.readthedocs.io/en/latest/reference/google.oauth2.id_token.html)
