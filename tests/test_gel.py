from lbc import gel


def test_empreinte_ignore_fins_de_ligne(tmp_path):
    a, b = tmp_path / "a.py", tmp_path / "b.py"
    a.write_bytes(b"x = 1\r\ny = 2\r\n")
    b.write_bytes(b"x = 1\ny = 2\n")
    assert gel.empreinte(a) == gel.empreinte(b)


def test_empreinte_change_au_moindre_caractere(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text('{"seuil": 0.01}', encoding="utf-8")
    b.write_text('{"seuil": 0.02}', encoding="utf-8")
    assert gel.empreinte(a) != gel.empreinte(b)


def test_fichiers_de_la_methode_existent():
    for f in gel.FICHIERS_METHODE:
        assert (gel.RACINE / f).exists(), f
