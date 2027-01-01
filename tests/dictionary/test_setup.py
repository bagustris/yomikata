"""Tests for yomikata.dictionary.setup.

Uses ``file://`` URLs for small gzip files, so the real download and
decompression code runs without network access.
"""

from __future__ import annotations

import gzip
from pathlib import Path

import pytest

from yomikata.dictionary.setup import download_and_build
from yomikata.dictionary.sqlite import SqliteDictionaryBackend

_JMDICT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<JMdict><entry><ent_seq>1</ent_seq><k_ele><keb>猫</keb></k_ele><r_ele><reb>ねこ</reb></r_ele>
<sense><pos>noun</pos><gloss>cat</gloss></sense></entry></JMdict>
"""
_KANJIDIC_XML = """<?xml version="1.0" encoding="UTF-8"?>
<kanjidic2><character><literal>猫</literal><misc><stroke_count>11</stroke_count></misc>
</character></kanjidic2>
"""


def _gzip_url(path: Path, content: str) -> str:
    path.write_bytes(gzip.compress(content.encode("utf-8")))
    return path.as_uri()


def test_builds_words_and_kanji_into_a_new_directory(tmp_path: Path) -> None:
    database_path = tmp_path / "new" / "dictionary.sqlite3"

    download_and_build(
        database_path,
        jmdict_url=_gzip_url(tmp_path / "jmdict.gz", _JMDICT_XML),
        kanjidic_url=_gzip_url(tmp_path / "kanjidic.gz", _KANJIDIC_XML),
    )

    with SqliteDictionaryBackend(database_path) as backend:
        assert [entry.entry_id for entry in backend.lookup("猫")] == [1]
        kanji = backend.lookup_kanji("猫")
    assert kanji is not None
    assert kanji.stroke_count == 11
    assert list(database_path.parent.iterdir()) == [database_path]


def test_failed_download_keeps_the_existing_database(tmp_path: Path) -> None:
    database_path = tmp_path / "database" / "dictionary.sqlite3"
    database_path.parent.mkdir()
    database_path.write_bytes(b"existing")

    with pytest.raises(OSError):
        download_and_build(
            database_path,
            jmdict_url=_gzip_url(tmp_path / "jmdict.gz", _JMDICT_XML),
            kanjidic_url=(tmp_path / "missing.gz").as_uri(),
        )

    assert list(database_path.parent.iterdir()) == [database_path]
    assert database_path.read_bytes() == b"existing"
