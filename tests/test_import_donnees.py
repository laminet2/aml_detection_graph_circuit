"""Tests de l'import : lecture du fichier des tentatives et contrôle d'en-tête,
sur de petits fichiers écrits à la main."""

import polars as pl
import pytest

from lbc import import_donnees as imp

TENTATIVES = """\
BEGIN LAUNDERING ATTEMPT - FAN-OUT:  Max 3-degree Fan-Out
2022/09/01 00:06,021174,800737690,012,80011F990,2848.96,Euro,2848.96,Euro,ACH,1
2022/09/01 04:33,021174,800737690,020,80020C5B0,8630.40,Euro,8630.40,Euro,ACH,1
END LAUNDERING ATTEMPT - FAN-OUT

BEGIN LAUNDERING ATTEMPT - CYCLE:  Max 2 hops
2022/09/02 10:00,010,A1,020,B2,100.00,US Dollar,100.00,US Dollar,Wire,1
2022/09/02 11:00,020,B2,010,A1,95.00,US Dollar,95.00,US Dollar,Wire,1
END LAUNDERING ATTEMPT - CYCLE
"""


def test_tentatives_numerotees_avec_leur_schema(tmp_path):
    f = tmp_path / "patterns.txt"
    f.write_text(TENTATIVES, encoding="utf-8")
    df = imp.lire_tentatives_amlworld(f)

    assert df.height == 4
    assert df["tentative_id"].to_list() == [1, 1, 2, 2]
    assert df["schema"].to_list() == ["FAN-OUT", "FAN-OUT", "CYCLE", "CYCLE"]
    assert df["detail"][0] == "Max 3-degree Fan-Out"


def test_tentatives_types_et_zeros_en_tete_conserves(tmp_path):
    f = tmp_path / "patterns.txt"
    f.write_text(TENTATIVES, encoding="utf-8")
    df = imp.lire_tentatives_amlworld(f)

    assert df.schema["Timestamp"] == pl.Datetime("us")
    assert df.schema["Amount Paid"] == pl.Float64
    assert df["From Bank"][0] == "021174"   # code banque gardé en texte
    assert df["To Bank"][0] == "012"        # zéro en tête conservé


def test_ligne_hors_tentative_refusee(tmp_path):
    f = tmp_path / "patterns.txt"
    f.write_text("2022/09/01 00:06,021174,800737690,012,80011F990,1,Euro,1,Euro,ACH,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hors d'une tentative"):
        imp.lire_tentatives_amlworld(f)


def test_entete_inattendu_arrete_l_import(tmp_path):
    f = tmp_path / "trans.csv"
    f.write_text("Timestamp,From Bank,Account\n2022/09/01 00:20,010,8000EBD30\n", encoding="utf-8")
    with pytest.raises(ValueError, match="En-tête inattendu"):
        imp.verifier_entete(f, imp.SOURCES["amlworld"].csv[0].entete_attendu)


def test_lecture_csv_noms_uniques_et_types(tmp_path):
    spec = imp.SOURCES["amlworld"].csv[0]
    f = tmp_path / "trans.csv"
    f.write_text(
        ",".join(spec.entete_attendu) + "\n"
        "2022/09/01 00:20,010,8000EBD30,001,8000F5340,0.01,US Dollar,0.01,US Dollar,Cheque,0\n",
        encoding="utf-8",
    )
    df = imp.lire_csv(f, spec).collect()

    assert df.columns == list(spec.schema)
    assert df["From Account"][0] == "8000EBD30"
    assert df["To Account"][0] == "8000F5340"
    assert df["From Bank"][0] == "010"
    assert str(df["Timestamp"][0]) == "2022-09-01 00:20:00"
