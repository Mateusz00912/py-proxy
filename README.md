# py-proxy

Lekki serwer proxy **HTTP/HTTPS** napisany w czystym Pythonie — bez żadnych zależności,
tylko biblioteka standardowa. Jeden plik, działa na Windows / Linux / macOS.

## Wymagania
- Python 3.8+

## Panel w przeglądarce (najłatwiej)
Dwuklik w **`start.bat`** (lub `python app.py`). Program sam otworzy przeglądarkę
z panelem, w którym klikasz kraj — a **test IP i kraju robi się automatycznie**.
Nie trzeba nic wpisywać.

Aby cały ruch przeglądarki szedł przez wybrane proxy, ustaw w niej proxy HTTP
`127.0.0.1:8899`. Sam test w panelu działa od razu, bez żadnej konfiguracji.

## Pobieranie
W terminalu (cmd / PowerShell / bash) wpisz po kolei:
```bash
git clone https://github.com/Mateusz00912/py-proxy.git
cd py-proxy
python proxy.py
```
Potrzebujesz zainstalowanego [git](https://git-scm.com/downloads) oraz Pythona 3.8+.

## Uruchomienie
```bash
python proxy.py
```
Domyślnie nasłuchuje lokalnie na `127.0.0.1:8899`.

## Menu wyboru proxy (By Naonew)
Zamiast gołego skryptu możesz odpalić interaktywne menu z tabelką proxy:
```bash
python menu.py
```
Pokaże listę proxy pod numerkami (z krajem). Wpisujesz numer, a cały ruch
idzie przez wybrane proxy — albo bezpośrednio, jeśli wybierzesz „Bezposrednio".

Listę proxy trzymasz w pliku **`proxies.json`** — dopisujesz własne wpisy:
```json
{ "name": "Moj VPS", "country": "DE Niemcy", "type": "http", "host": "1.2.3.4", "port": 8080 }
```
Obsługiwane `type`: `direct`, `socks5`, `http`. Dla proxy z logowaniem dodaj
pola `"user"` i `"pass"`. Po wyborze ustaw w przeglądarce proxy HTTP
`127.0.0.1:8899`.

### Opcje
```bash
python proxy.py --host 127.0.0.1 --port 8899 --verbose
```
| Opcja | Znaczenie |
|-------|-----------|
| `--host` | adres nasłuchu. `0.0.0.0` = dostępny z zewnątrz (np. na serwerze VPS) |
| `--port` | port nasłuchu (domyślnie `8899`) |
| `-v`, `--verbose` | loguje każde połączenie |

## Test
```bash
curl -x http://127.0.0.1:8899 https://ifconfig.me
```
Jeśli zobaczysz adres IP w odpowiedzi — proxy działa.

## Użycie w przeglądarce
Ustaw proxy HTTP na `127.0.0.1` port `8899`. Cały ruch przeglądarki pójdzie przez skrypt.

## Zmiana kraju / adresu IP
Proxy uruchomione na Twoim komputerze **nie zmienia** Twojego IP — ruch i tak
wychodzi z tego samego łącza. Aby adres IP faktycznie się zmienił, uruchom ten sam
skrypt z `--host 0.0.0.0` na serwerze w innym kraju (VPS) i łącz się do jego adresu.

> ⚠️ Przy `--host 0.0.0.0` proxy jest otwarte dla całego internetu. Na publicznym
> serwerze **zawsze** ogranicz dostęp zaporą tylko do swojego adresu IP.

## Licencja
MIT
