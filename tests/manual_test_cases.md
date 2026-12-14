# Przypadki testowe dla testera manualnego — Paid Parking Management System

Poniższy zestaw zawiera 12 scenariuszy testów manualnych weryfikujących działanie aplikacji poprzez interfejs użytkownika (UI) dostępny pod adresem `http://localhost:8000` po uruchomieniu komendą `uvicorn app.main:app --reload`.

---

## TC-01: Wyświetlenie początkowego stanu parkingu i paska statystyk

- **ID:** `TC-01`
- **Tytuł:** Poprawne ładowanie siatki miejsc parkingowych oraz paska statystyk po uruchomieniu aplikacji
- **Warunki wstępne (Preconditions):**
  - Aplikacja jest uruchomiona z czystą bazą danych (brak wcześniejszych aktywnych biletów).
  - Przeglądarka internetowa jest otwarta na adresie `http://localhost:8000`.
- **Kroki testowe (Steps):**
  1. Otwórz stronę główną aplikacji.
  2. Sprawdź górny pasek statystyk (`Total`, `Free`, `Occupied`, `Occupancy`, `Revenue`).
  3. Zwróć uwagę na siatkę miejsc w domyślnej zakładce `Parking Spots`.
- **Dane testowe (Test Data):** Brak danych wejściowych.
- **Oczekiwany rezultat (Expected Result):**
  - Pasek statystyk pokazuje: `Total: 24`, `Free: 24`, `Occupied: 0`, `Occupancy: 0%`, `Revenue: 0.00 PLN`.
  - Wyświetlają się 24 karty miejsc (`S-01`–`S-12`, `V-01`–`V-04`, `E-01`–`E-04`, `D-01`–`D-04`), wszystkie oznaczone kolorem zielonym i statusem `FREE`.

---

## TC-02: Filtrowanie miejsc parkingowych według typu i statusu

- **ID:** `TC-02`
- **Tytuł:** Filtrowanie widoku miejsc parkingowych w zakładce `Parking Spots`
- **Warunki wstępne (Preconditions):**
  - Aplikacja jest uruchomiona, na parkingu znajduje się co najmniej 1 zajęte miejsce (np. typu `VIP`).
  - Użytkownik znajduje się w zakładce `Parking Spots`.
- **Kroki testowe (Steps):**
  1. Kliknij przycisk filtra `VIP`.
  2. Kliknij przycisk filtra `Occupied`.
  3. Kliknij przycisk filtra `Free`.
  4. Kliknij przycisk filtra `All`.
- **Dane testowe (Test Data):** Filtry: `VIP`, `Occupied`, `Free`, `All`.
- **Oczekiwany rezultat (Expected Result):**
  - Filtr `VIP` wyświetla wyłącznie 4 miejsca (`V-01`–`V-04`).
  - Filtr `Occupied` wyświetla wyłącznie zajęte miejsca oznaczone kolorem czerwonym.
  - Filtr `Free` wyświetla wyłącznie wolne miejsca oznaczone kolorem zielonym.
  - Filtr `All` przywraca widok wszystkich 24 miejsc.

---

## TC-03: Rejestracja wjazdu pojazdu przez formularz

- **ID:** `TC-03`
- **Tytuł:** Poprawna rejestracja wjazdu nowego pojazdu i zajęcie miejsca
- **Warunki wstępne (Preconditions):**
  - Istnieje przynajmniej jedno wolne miejsce typu `STANDARD`.
  - Pojazd o numerze `KR 12345` nie ma aktywnego biletu.
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `Vehicle Entry`.
  2. W polu `License Plate` wpisz `kr 12345`.
  3. Z listy `Spot Type` wybierz `Standard — 5.00 PLN/h`.
  4. Kliknij przycisk `Register Entry`.
  5. Przejdź do zakładki `Parking Spots`.
- **Dane testowe (Test Data):**
  - `License Plate`: `kr 12345`
  - `Spot Type`: `STANDARD`
- **Oczekiwany rezultat (Expected Result):**
  - Pod formularzem pojawia się zielony komunikat potwierdzający wjazd z kodem biletu (`TCK-...`), znormalizowanym numerem tablicy `KR12345` oraz przydzielonym miejscem (np. `S-01`).
  - Pojawia się powiadomienie toast o sukcesie.
  - Licznik `Occupied` wzrasta o 1, `Free` spada o 1, a przypisane miejsce na siatce ma kolor czerwony i status `OCCUPIED`.

---

## TC-04: Walidacja pustego i niepoprawnego numeru rejestracyjnego

- **ID:** `TC-04`
- **Tytuł:** Odrzucenie wjazdu przy pustym lub zawierającym niedozwolone znaki numerze rejestracyjnym
- **Warunki wstępne (Preconditions):**
  - Użytkownik znajduje się w zakładce `Vehicle Entry`.
- **Kroki testowe (Steps):**
  1. Pozostaw pole `License Plate` puste i kliknij `Register Entry`.
  2. Wpisz w pole `License Plate` wartość `@@@!` i kliknij `Register Entry`.
  3. Wpisz w pole `License Plate` wartość `A` (1 znak) i kliknij `Register Entry`.
- **Dane testowe (Test Data):**
  - Próba 1: `""` (pusty ciąg)
  - Próba 2: `@@@!`
  - Próba 3: `A`
- **Oczekiwany rezultat (Expected Result):**
  - W każdej z prób serwer zwraca błąd HTTP `400`, a pod formularzem wyświetla się czerwony komunikat o niepoprawnym numerze rejestracyjnym.
  - Żadne miejsce nie zostaje zajęte, a liczba aktywnych biletów nie ulega zmianie.

---

## TC-05: Blokada duplikatu aktywnego biletu dla tego samego pojazdu

- **ID:** `TC-05`
- **Tytuł:** Odrzucenie próby ponownej rejestracji pojazdu z aktywnym biletem
- **Warunki wstępne (Preconditions):**
  - Pojazd `KR12345` ma aktywny bilet parkingowy (np. po wykonaniu `TC-03`).
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `Vehicle Entry`.
  2. W polu `License Plate` wpisz `KR-12345`.
  3. Wybierz dowolny typ miejsca (np. `VIP`).
  4. Kliknij `Register Entry`.
- **Dane testowe (Test Data):**
  - `License Plate`: `KR-12345`
  - `Spot Type`: `VIP`
- **Oczekiwany rezultat (Expected Result):**
  - Pod formularzem oraz w powiadomieniu toast pojawia się komunikat błędu informujący, że pojazd `KR12345` posiada już aktywny bilet (HTTP `409`).
  - Nowy bilet nie zostaje utworzony, a żadne dodatkowe miejsce nie zmienia statusu.

---

## TC-06: Zachowanie UI przy braku wolnych miejsc danego typu

- **ID:** `TC-06`
- **Tytuł:** Obsługa próby wjazdu na wyczerpany typ miejsc parkingowych
- **Warunki wstępne (Preconditions):**
  - Wszystkie 4 miejsca typu `VIP` (`V-01`–`V-04`) są zajęte przez 4 różne pojazdy (`VIP001`–`VIP004`).
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `Vehicle Entry`.
  2. Wpisz `VIP005` w polu `License Plate`.
  3. Wybierz `VIP — 12.00 PLN/h` z listy `Spot Type`.
  4. Kliknij `Register Entry`.
- **Dane testowe (Test Data):**
  - `License Plate`: `VIP005`
  - `Spot Type`: `VIP`
- **Oczekiwany rezultat (Expected Result):**
  - Wyświetla się czerwony komunikat błędu informujący o braku wolnych miejsc typu `VIP` (HTTP `409`).
  - Bilet nie zostaje utworzony, a pozostałe wolne miejsca innych typów nie zostają przydzielone.

---

## TC-07: Podgląd opłaty w darmowym okresie postoju (grace period ≤ 15 min)

- **ID:** `TC-07`
- **Tytuł:** Weryfikacja naliczenia opłaty 0.00 PLN podczas wyjazdu w ciągu 15 minut od wjazdu
- **Warunki wstępne (Preconditions):**
  - Pojazd `KR12345` wjechał mniej niż 15 minut temu i posiada aktywny bilet.
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `Vehicle Exit`.
  2. Na liście `Active Parkings` znajdź pojazd `KR12345` i kliknij przycisk `Checkout →`.
  3. Zapoznaj się z tabelą `Fee Breakdown`.
- **Dane testowe (Test Data):** Aktywny bilet pojazdu `KR12345` z czasem postoju poniżej 15 minut.
- **Oczekiwany rezultat (Expected Result):**
  - W sekcji `Fee Breakdown` pole `Grace period` ma wartość `Applied (free)`.
  - Pole `Charged hours` wynosi `0 h`, a `Total fee` wynosi `0.00 PLN`.

---

## TC-08: Wyjazd pojazdu, opłacenie biletu i zwolnienie miejsca

- **ID:** `TC-08`
- **Tytuł:** Finalizacja wyjazdu pojazdu, rejestracja płatności i aktualizacja statusu miejsca
- **Warunki wstępne (Preconditions):**
  - Użytkownik wyświetlił podgląd opłaty (`Fee Breakdown`) dla aktywnego biletu w zakładce `Vehicle Exit`.
- **Kroki testowe (Steps):**
  1. W polu `Payment Method` wybierz metodę płatności `Card`.
  2. Kliknij przycisk `Confirm Exit & Pay`.
  3. Przejdź do zakładki `Parking Spots`.
- **Dane testowe (Test Data):**
  - `Payment Method`: `CARD`
- **Oczekiwany rezultat (Expected Result):**
  - Pojawia się zielony komunikat potwierdzający zakończenie postoju (`Checkout complete!`) wraz z czasem wyjazdu i zapłaconą kwotą.
  - Bilet znika z listy `Active Parkings`.
  - Zajmowane wcześniej miejsce w zakładce `Parking Spots` ponownie zmienia kolor na zielony (`FREE`), a licznik `Occupied` maleje o 1.

---

## TC-09: Obsługa podglądu opłaty dla nieistniejącego numeru biletu

- **ID:** `TC-09`
- **Tytuł:** Wyświetlenie komunikatu błędu przy wyszukaniu nieistniejącego `Ticket ID`
- **Warunki wstępne (Preconditions):**
  - Bilet o ID `99999` nie istnieje w bazie danych.
  - Użytkownik znajduje się w zakładce `Vehicle Exit`.
- **Kroki testowe (Steps):**
  1. W sekcji `Checkout by Ticket ID` wpisz `99999` w polu `Ticket ID`.
  2. Kliknij przycisk `Preview Fee`.
- **Dane testowe (Test Data):**
  - `Ticket ID`: `99999`
- **Oczekiwany rezultat (Expected Result):**
  - Wyświetla się czerwone powiadomienie toast z komunikatem o nieodnalezieniu biletu `99999` (HTTP `404`).
  - Sekcja `Fee Breakdown` pozostaje ukryta.

---

## TC-10: Weryfikacja wpisu zakończonego postoju w historii

- **ID:** `TC-10`
- **Tytuł:** Wyświetlenie opłaconego biletu w zakładce `History`
- **Warunki wstępne (Preconditions):**
  - Co najmniej jeden pojazd zakończył postój i opłacił bilet (np. po wykonaniu `TC-08`).
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `History`.
  2. Sprawdź zawartość tabeli historii postojów.
  3. Kliknij przycisk `Refresh`.
- **Dane testowe (Test Data):** Zakończony bilet pojazdu `KR12345`.
- **Oczekiwany rezultat (Expected Result):**
  - W tabeli widoczny jest wiersz odpowiadający zakończonemu postojowi z kodem biletu, numerem rejestracyjnym, typem miejsca, czasem wjazdu i wyjazdu, czasem trwania, kwotą oraz statusem `PAID`.
  - Kliknięcie `Refresh` odświeża listę bez błędów.

---

## TC-11: Weryfikacja naliczenia opłaty i aktualizacji przychodów po przekroczeniu grace period

- **ID:** `TC-11`
- **Tytuł:** Poprawne naliczenie opłaty powyżej 15 minut postoju i aktualizacja statystyki `Revenue`
- **Warunki wstępne (Preconditions):**
  - Pojazd `WA55555` posiada aktywny bilet typu `ELECTRIC` (8.00 PLN/h), a czas od wjazdu przekroczył 15 minut (np. 20 minut postoju).
- **Kroki testowe (Steps):**
  1. Przejdź do zakładki `Vehicle Exit` i kliknij `Checkout →` przy bilecie pojazdu `WA55555`.
  2. Sprawdź pola `Grace period`, `Charged hours` oraz `Total fee` w tabeli `Fee Breakdown`.
  3. Wybierz `App` w polu `Payment Method` i kliknij `Confirm Exit & Pay`.
  4. Sprawdź wartość `Revenue` w górnym pasku statystyk.
- **Dane testowe (Test Data):**
  - Pojazd: `WA55555`, typ: `ELECTRIC`, czas postoju: 20 minut
  - `Payment Method`: `APP`
- **Oczekiwany rezultat (Expected Result):**
  - `Grace period` ma wartość `Not applied`, `Charged hours` wynosi `1 h`, a `Total fee` wynosi `8.00 PLN`.
  - Po zatwierdzeniu płatności kwota `Revenue` w górnym pasku wzrasta o `8.00 PLN`.

---

## TC-12: Podgląd cennika i zasad naliczania w zakładce `Pricing`

- **ID:** `TC-12`
- **Tytuł:** Poprawne wyświetlenie stawek godzinowych, limitów dobowych i zasad grace period
- **Warunki wstępne (Preconditions):**
  - Aplikacja jest uruchomiona i dostępna w przeglądarce.
- **Kroki testowe (Steps):**
  1. Kliknij zakładkę `Pricing`.
  2. Zweryfikuj prezentowane karty dla każdego typu miejsca oraz notatkę pod kartami.
- **Dane testowe (Test Data):** Brak danych wejściowych.
- **Oczekiwany rezultat (Expected Result):**
  - Wyświetlają się 4 karty z poprawnymi stawkami:
    - `STANDARD`: `5.00 PLN/h`, `Daily cap: 45.00 PLN`
    - `VIP`: `12.00 PLN/h`, `Daily cap: 90.00 PLN`
    - `ELECTRIC`: `8.00 PLN/h`, `Daily cap: 65.00 PLN`
    - `DISABLED`: `2.50 PLN/h`, `Daily cap: 20.00 PLN`
  - Poniżej kart widoczna jest informacja o darmowym postoju do 15 minut oraz naliczaniu za każdą rozpoczętą godzinę.
