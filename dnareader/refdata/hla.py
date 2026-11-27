"""HLA-Typen der 1000-Genomes-Personen (Abi-Rached et al. 2018; HLA-A, -B, -C, -DQB1, -DRB1,
zweistellig aufgelöst). Sie dienen als Lernbeispiele, um HLA-Typen aus den SNPs der Region
vorherzusagen."""

from pathlib import Path

from . import download, ref_dir

URL = ("https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/data_collections/HLA_types/"
       "20181129_HLA_types_full_1000_Genomes_Project_panel.txt")
GENES = ("A", "B", "C", "DQB1", "DRB1")


def types_file() -> Path:
    d = ref_dir() / "hla"
    d.mkdir(exist_ok=True)
    return d / "types.txt"


def available() -> bool:
    return types_file().exists()


def fetch(log=print) -> None:
    download(URL, types_file(), log=log)


def load() -> dict[str, dict[str, list[str]]]:
    """Person -> Gen -> die beiden Allele (z. B. '27:05'); Gene ohne Typisierung fehlen.
    Mehrdeutige Angaben ('02:01/02:09') behalten alle Möglichkeiten in einem Eintrag."""
    out = {}
    with open(types_file(), encoding="utf-8", errors="replace") as f:
        header = f.readline().rstrip("\n").split("\t")
        for line in f:
            row = dict(zip(header, line.rstrip("\n").split("\t")))
            typed = {}
            for gene in GENES:
                pair = [row.get(f"HLA-{gene} {i}", "").replace("*", "").strip() for i in (1, 2)]
                if all(pair):
                    typed[gene] = pair
            out[row["Sample ID"]] = typed
    return out
