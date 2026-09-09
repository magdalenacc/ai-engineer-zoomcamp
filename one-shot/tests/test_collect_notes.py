from wfeed.collect.notes_source import collect_notes


def test_only_notes_touched_this_week_are_listed(notes_spec, window, settings):
    activity = collect_notes(notes_spec, window, settings)

    assert [n.path for n in activity.touched] == ["biezaca.md"]


def test_title_comes_from_first_heading_not_filename(notes_spec, window, settings):
    note = collect_notes(notes_spec, window, settings).touched[0]

    assert note.title == "Notatka tygodnia"
    assert "Zadania" in note.headings


def test_checkboxes_are_split_into_open_and_done(notes_spec, window, settings):
    note = collect_notes(notes_spec, window, settings).touched[0]

    assert note.open_tasks == ["dokończyć parser", "napisać test"]
    assert note.done_tasks == 1


def test_open_tasks_are_counted_across_the_whole_tree(notes_spec, window, settings):
    activity = collect_notes(notes_spec, window, settings)

    # 2 z pliku z tego tygodnia + 1 ze starej notatki, której nikt nie ruszał
    assert activity.open_tasks_total == 3
    assert any("stara.md" in task for task in activity.open_tasks_sample)


def test_frontmatter_is_stripped_from_the_excerpt(notes_spec, window, settings):
    note = collect_notes(notes_spec, window, settings).touched[0]

    assert "tag: test" not in note.excerpt
    assert "Treść wprowadzająca." in note.excerpt


def test_missing_directory_degrades_instead_of_raising(notes_spec, window, settings, tmp_path):
    notes_spec.path = tmp_path / "brak"
    activity = collect_notes(notes_spec, window, settings)

    assert not activity.ok
    assert activity.touched == []
