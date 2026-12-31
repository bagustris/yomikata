"""Downloading the dictionary sources and building the database from them.

Backs ``yomikata --build-dict``: fetches the public JMdict and KANJIDIC2
files and imports both into a single SQLite database using
:mod:`yomikata.dictionary.jmdict` and :mod:`yomikata.dictionary.kanjidic`.
"""

from __future__ import annotations

import gzip
import logging
import tempfile
import urllib.request
from pathlib import Path

from yomikata.dictionary.jmdict import build_dictionary_database
from yomikata.dictionary.kanjidic import build_kanji_database

logger = logging.getLogger(__name__)

JMDICT_URL = "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz"
KANJIDIC_URL = "http://ftp.edrdg.org/pub/Nihongo/kanjidic2.xml.gz"
_DOWNLOAD_TIMEOUT_SECONDS = 60


def download_and_build(
    database_path: Path, jmdict_url: str = JMDICT_URL, kanjidic_url: str = KANJIDIC_URL
) -> None:
    """Download JMdict and KANJIDIC2 and build the dictionary database.

    The database is built next to ``database_path`` and only moved into
    place once complete, so a failed or interrupted download never destroys
    a working database or leaves a partial one behind.

    Args:
        database_path: Path to write the SQLite database to. Overwritten if
            it already exists; its directory is created if needed.
        jmdict_url: Location of the gzip-compressed JMdict XML file.
        kanjidic_url: Location of the gzip-compressed KANJIDIC2 XML file.

    Raises:
        OSError: If a file cannot be downloaded, decompressed, or written.
    """
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=database_path.parent, prefix=".build-") as build_dir:
        jmdict_path = Path(build_dir) / "jmdict.xml"
        kanjidic_path = Path(build_dir) / "kanjidic2.xml"
        new_database_path = Path(build_dir) / "dictionary.sqlite3"

        _download_gzip(jmdict_url, jmdict_path)
        _download_gzip(kanjidic_url, kanjidic_path)
        build_dictionary_database(jmdict_path, new_database_path)
        build_kanji_database(kanjidic_path, new_database_path)
        new_database_path.replace(database_path)

    logger.info("Dictionary database written to %s", database_path)


def _download_gzip(url: str, destination: Path) -> None:
    logger.info("Downloading %s", url)
    with urllib.request.urlopen(url, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
        destination.write_bytes(gzip.decompress(response.read()))
