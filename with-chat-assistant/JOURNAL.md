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
