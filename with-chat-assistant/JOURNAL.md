# Dziennik budowy

Jeden wpis na turę rozmowy, która coś zmieniła w kodzie. Wpis bez decyzji albo
bez konsekwencji nie jest wpisem — to jest materiał do porównania metod, nie changelog.

Format:

```
## [numer] — [co robiliśmy]
**Prompt:** o co poprosiłam (skrótowo, ale wiernie)
**Co powstało:** pliki, funkcje, testy
**Decyzja:** co model rozstrzygnął sam, a co odesłał do mnie
**Poprawka:** co trzeba było cofnąć albo przerobić i dlaczego
```

---

## 0 — punkt wyjścia

**Prompt:** —
**Co powstało:** puste repo, specyfikacja przepisana z `../one-shot` do README.
**Decyzja:** startujemy od tej samej specyfikacji, żeby porównanie mierzyło metodę,
a nie różnicę w wymaganiach.
**Poprawka:** —

## 1 — burza mózgów nad zakresem (2026-10-02)

**Prompt:** „Pomóż mi precyzyjnie określić zakres. Podaj różne opcje, zadawaj po jednym
pytaniu, zwięźle” (jak w workshopie od 19:35).
**Co powstało:** `docs/superpowers/specs/2026-10-02-tydzien-collect-design.md`. Bez kodu.
**Decyzja:** 10 pytań, każde z opcjami i rekomendacją modelu. Wszystkie rozstrzygnęłam ja,
model zaproponował tylko domyślne odpowiedzi. Moje wybory różniły się od rekomendacji
dwa razy: rytuał w rozmowie z asystentem zamiast notatki w Obsidianie, i rezygnacja
z werdyktu zamiast złagodzonej skali.
**Poprawka:** w trakcie wyszło, że mam już prywatnego asystenta z komendą `/tydzien`.
Zamiast budować rytuał od zera, narzędzie stało się kolektorem faktów dla tej komendy.
Przez to **specyfikacja przestała być wspólna z one-shot**: odpadło wywołanie API
i raport HTML. Pierwsza obserwacja do porównania: metoda iteracyjna zmieniła nie tylko
sposób budowy, ale samo zadanie. One-shot zbudował dokładnie to, o co go poproszono.

## 2 — przegląd planu przed wykonaniem (2026-10-19)

**Prompt:** „Przejrzyjmy najpierw plan” — przegląd planu z 2026-10-02 względem specyfikacji,
zanim cokolwiek zostanie zaimplementowane.
**Co powstało:** poprawki w `docs/superpowers/plans/2026-10-02-tydzien-collect.md`
i jedno zdanie w specyfikacji. Bez kodu.
**Decyzja:** model znalazł luki w testach i edge case'y, a jedną decyzję odesłał do mnie:
czy liczyć commity tylko z HEAD, czy ze wszystkich gałęzi. Wybrałam wszystkie gałęzie
z nazwą gałęzi przy commicie, bo narzędzie ma odpowiadać na pytanie, czy przy celu coś się
ruszyło, a praca na gałęzi pobocznej to też ruch. Model doprecyzował to sam:
`--branches --remotes` zamiast `--all`, bo `--all` wciąga schowek (`refs/stash`).
**Poprawka:** plan przeszedł przez własny self-review, a mimo to miał dziury, które wyszły
dopiero przy czytaniu z kontekstem środowiska:
- tydzień ze zmianą czasu (W43, 25.10) — testy używały stałego `+02:00`;
- test „po dacie commitera” ustawiał obie daty jednakowo, więc niczego nie rozróżniał;
- `git status` cytuje polskie nazwy plików jako `\305\274`;
- brak testu dla nieistniejącego pliku konfiguracji (traceback zamiast kodu 2);
- brak granicy „niedziela 23:59”, której wymagała specyfikacja.
Obserwacja do porównania z one-shot: tam nikt nie czytał planu, więc tych rzeczy nikt
by nie zauważył przed pierwszym uruchomieniem.

## 3 — podział pracy między modele (2026-10-19)

**Prompt:** „Co możemy zlecać do Sonneta/Perplexity — zależy nam na dokładności, ale też
na oszczędzaniu tokenów.”
**Co powstało:** podział zadań z planu. Bez kodu.
**Decyzja:** kryterium wyboru: im dokładniej plan określa zadanie (gotowe testy), tym
tańszy może być wykonawca, bo o dokładności decydują testy, a nie model.
- Sonnet (jeden agent, po kolei): zadania 1, 2, 4, 5. Piątka na końcu, bo zależy od trójki.
- Opus (sesja główna): zadanie 3 (git), najwięcej subtelności, które mogą przejść
  mimo zielonych testów; zadanie 6 (`/tydzien`), bo wymaga prywatnego kontekstu i mojej zgody.
- Po każdym zadaniu Sonneta Opus czyta tylko diff i wynik pytest, nie całą implementację.
- Jeden agent na cztery zadania zamiast agenta na zadanie: każdy nowy agent startuje
  bez kontekstu i czyta plan oraz specyfikację (~10 tys. tokenów), co przy małych
  zadaniach kosztuje tyle co sama praca.
- Perplexity: brak zastosowania. Zachowanie gita i Pythona taniej i pewniej sprawdzić
  lokalnie, dokumentację bibliotek przez context7.
**Poprawka:** —
**Do zmierzenia:** ile poprawek po przeglądzie wymagały zadania Sonneta, a ile zadanie
Opusa. Wynik dopisać we wpisach z wykonania.

## 4 — spec względem workshopu: poziom użytkownika a implementacja (2026-11-02)

**Prompt:** porównanie naszej specyfikacji z rozdziałem 17:45 nagrania (transkrypcja
w `../transkrypcje/workshop-01-ai-coding-agents.md`).
**Co powstało:** ten wpis. Bez zmian w specyfikacji i bez kodu.
**Decyzja:** Alexey rozdziela specyfikację projektu (co narzędzie robi z perspektywy
użytkownika, bez technologii) od specyfikacji funkcji (per zadanie). Nasz spec miesza
te poziomy w około 20% treści: lista pól `snapshot.json`, wiersze o kodach wyjścia CLI
w obsłudze błędów, sekcja Testy, linijka o zależności `anthropic`. Wszystkie te detale
są już w planie. Spec zostaje bez zmian, bo zgodnie z workshopem (48:03) plan
i specyfikacja to zasiew zadań, który po ich powstaniu się dezaktualizuje. Przepisanie
go teraz nie zmieniłoby żadnej linijki kodu.
**Poprawka:** —
**Wniosek na dalej:** kryteria akceptacji zadania 6 (`/tydzien`) piszemy wyłącznie
na poziomie użytkownika. Detale implementacji należą do planu.

## 5 — kryteria akceptacji zadania 6 (2026-11-02)

**Prompt:** porównanie przebiegu `/tydzien` z procesem retrospektywy z workshopu (24:37–29:53)
i dopisanie dwóch znalezionych luk do kryteriów zadania 6.
**Co powstało:** sekcja „Kryteria akceptacji” i „Poza zakresem” w zadaniu 6 planu;
krok 6 i przykład logu w specyfikacji. Bez kodu.
**Decyzja:** model wskazał dwie luki, obie rozstrzygnęłam ja (wybrałam rekomendacje):
- punkt planu ma id celu w nawiasie albo `(inne)`, żeby w kroku 5 dało się połączyć
  zrobiony plan z ruchem przy celu. U Alexeya akcja ma opis, właściciela i termin;
  u nas właściciel nie ma sensu, a brakowało powiązania z celem;
- niezrobione punkty nie przechodzą same: przy każdym decyduję, czy przenieść, zmienić
  czy porzucić. Po trzech tygodniach z rzędu asystent mówi to wprost, bez oceny.
Kryteria w formacie tak/nie (workshop, 1:16:54: „da się wskazać na ekranie i powiedzieć
tak albo nie”), wyłącznie na poziomie użytkownika, zgodnie z wnioskiem z wpisu 4.
**Poprawka:** specyfikacja zmieniona mimo decyzji z wpisu 4, bo to nowa decyzja
na poziomie użytkownika, a nie przeniesienie detalu implementacji.

## 6 — warianty stosu po fakcie (2026-12-02)

**Prompt:** prompt z workshopu (37:08): „przeczytaj plan, zaproponuj kilka wariantów stosu
i wyjaśnij każdy, bez kodu”. U Alexeya stos wybiera się przed planem; u nas był już
w planie, więc to sprawdzenie decyzji, a nie wybór od zera.
**Co powstało:** nic w plikach poza tym wpisem.
**Decyzja:** model rozpisał cztery warianty:
- A: Python + pydantic + PyYAML + `git` przez `subprocess` + argparse (obecny plan),
- B: sam stdlib (`tomllib`, dataclasses), zero zależności, kosztem ręcznej walidacji
  i zmiany specu na `zrodla.toml`,
- C: GitPython/pygit2 + Typer: ładniejsze API, ale te same przypadki brzegowe do
  obsłużenia i gorsza izolacja konfiguracji gita w testach,
- D: bez kolektora, Claude sam woła `git log` w `/tydzien`: zero kodu, ale niepowtarzalne
  granice tygodnia, gałęzie i strefy, brak testów.
Go/Rust/Node odrzucone od razu. Rekomendacja A, bo spec wymaga błędu konfiguracji ze
wskazaniem miejsca, a to daje pydantic. Wybrałam A, plan bez zmian.
**Poprawka:** —

## 7 — przegląd stosu linia po linii, całość przez uv (2026-12-02)

**Prompt:** za workshopem (ok. 46:00): zakwestionować każdą linię decyzji technicznych,
bo model ma datę odcięcia wiedzy i mógł podać nieaktualne wersje. Potem: „całość przez uv”.
**Co powstało:** zmiany w planie (Tech Stack, Global Constraints, zadanie 1 krok 1 i commit,
zadanie 6 krok 1, wszystkie komendy testów). Bez kodu.
**Decyzja:** model sprawdził wersje na PyPI i endoflife.date oraz to, co jest zainstalowane:
- pydantic (2.14), PyYAML (6.0.4), pytest (9.2), hatchling, flagi gita (2.53), argparse,
  `zoneinfo` bez zmian; dolnych granic nie podnosimy, dokładne wersje trzyma `uv.lock`;
- Python 3.11 → **3.14**: jedyny 3.11 na komputerze to Anaconda (3.11.5), a
  `uv venv --python 3.11` by go wybrał, tak jak stało się w `one-shot/`. 3.14 jest w systemie,
  wsparcie do 2030; 3.15 jest nowszy, ale nic nie daje, a trzeba by go ściągać;
- ja dorzuciłam: całość przez uv. Stąd `.python-version`, `uv sync`, `uv run pytest`,
  `[dependency-groups] dev` zamiast extras, `uv.lock` w repo, `uv tool install --python 3.14`.
**Poprawka:** README zakłada „to samo środowisko” co `one-shot/`, który działa na 3.11
z Anacondy. Różnica wersji Pythona jest teraz jawna; nie powinna wpływać na porównanie
metod, ale przy tabeli porównawczej trzeba o niej pamiętać.

## 8 — przegląd planu jako backlogu (2026-12-14)

**Prompt:** za workshopem (48:03): z planu robi się backlog zadań, z których każde jest
niezależne, mieści się w jednej sesji, nie jest ani za małe, ani za duże i jest konkretną
funkcją z celem, ocenianą z perspektywy produktu, a nie techniki. Przeszłyśmy przez
6 zadań planu po kolei, każde tymi kryteriami.
**Co powstało:** zmiany w planie (podział zadania 3, sprawdzenie na prawdziwym repo
w zadaniu 5, nowe kryterium i poprawione oczekiwanie w zadaniu 6), jedno zdanie
w specyfikacji. Bez kodu.
**Decyzja:** wszystkie rozstrzygnęłam ja, za każdym razem zgodnie z rekomendacją modelu:
- **cięcie po warstwach zostaje** (tydzień → konfiguracja → git → notatki → snapshot
  i CLI → `/tydzien`). U Alexeya zadania są pionowe, każde daje coś do uruchomienia.
  U nas działające narzędzie jest dopiero po zadaniu 5. Przepisanie planu na pionowe
  kawałki kosztowałoby więcej, niż dałoby wcześniejsze uruchomienie, bo narzędzie jest
  małe, a moduły to czyste funkcje z testami. Pionowo tniemy w zadaniu domowym
  i w projekcie, dla porównania;
- **zadanie 3 podzielone na 3a i 3b**: odpowiadało na dwa pytania użytkowniczki
  („co się ruszyło” i „co wisi niedokończone”) i było największe w planie. 3a (commity
  tygodnia, wszystkie pułapki stref i gałęzi) zostaje u Opusa, 3b (stan lokalny) idzie
  do Sonneta, zgodnie z kryterium z wpisu 3;
- zadania 1, 2 i 4 bez zmian. Zadanie 2 jest małe, ale połączenie z 1 nic nie daje,
  bo oba robi ten sam agent po kolei;
- **zadanie 5 dostaje sprawdzenie na repo kursu** (tak/nie: commity, niewypchnięte,
  polskie znaki). Przy cięciu po warstwach to pierwsze miejsce, w którym moduły się
  spotykają, a przykładowa konfiguracja z wymyślonymi ścieżkami pokazałaby same
  ostrzeżenia;
- **zadanie 6 dostaje kryterium o datach modyfikacji**: notatkę „zmienioną” wykrywa
  mtime, który ruszają też synchronizacja i `git pull`. Sprawdzić przy pierwszym
  prawdziwym `/tydzien`, a nie naprawiać na zapas;
- krok 4 GitHub issues z workshopu pominięty: repo kursu jest publiczne i wspólne
  dla obu metod, a zadanie 6 dotyczy prywatnego katalogu. Backlogiem zostaje plan.
**Poprawka:** przegląd złapał dwie rzeczy, które przeszły przez przegląd z wpisu 2:
- spec i plan mówiły o celach Q4 z kamieniami na październik i listopad. Kolektor
  powstanie już po Q4, więc teraz „cele na bieżący kwartał”. Zmiana w specu, bo to
  poziom użytkownika (wpis 4);
- zadanie 6 obiecywało kod 2 przy pustych ścieżkach w `zrodla.yaml`, a zadanie 2 uznaje
  cel bez ścieżek za poprawny. Agent trzymający się planu mógłby „naprawiać” poprawne
  zachowanie. Teraz: kod 0 z pustymi listami, kod 2 tylko przy błędzie w pliku.
Obserwacja do porównania: oba błędy to rozjazd między zadaniami albo między planem
a kalendarzem. Przegląd jednego zadania naraz ich nie widzi, przegląd całości jako
backlogu tak.
