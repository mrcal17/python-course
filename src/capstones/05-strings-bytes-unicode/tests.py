from __future__ import annotations

import pytest

from starter import parse_csv


# ---------- Empty / trivial input ----------

def test_empty_string_returns_empty_list():
    assert parse_csv("") == []


def test_header_only_returns_empty_list():
    assert parse_csv("name,age") == []


def test_header_only_with_trailing_newline_returns_empty_list():
    assert parse_csv("name,age\n") == []


# ---------- Simple rows ----------

def test_single_simple_row():
    result = parse_csv("name,age\nAda,36")
    assert result == [{"name": "Ada", "age": "36"}]


def test_multiple_simple_rows():
    result = parse_csv("name,age\nAda,36\nGrace,85\nAlan,41")
    assert result == [
        {"name": "Ada", "age": "36"},
        {"name": "Grace", "age": "85"},
        {"name": "Alan", "age": "41"},
    ]


def test_trailing_newline_is_ignored():
    result = parse_csv("name,age\nAda,36\n")
    assert result == [{"name": "Ada", "age": "36"}]


def test_no_trailing_newline():
    result = parse_csv("a,b,c\n1,2,3")
    assert result == [{"a": "1", "b": "2", "c": "3"}]


# ---------- Empty fields ----------

def test_empty_field_in_middle():
    result = parse_csv("a,b,c\n1,,3")
    assert result == [{"a": "1", "b": "", "c": "3"}]


def test_empty_trailing_field():
    result = parse_csv("a,b,c\n1,2,")
    assert result == [{"a": "1", "b": "2", "c": ""}]


def test_empty_leading_field():
    result = parse_csv("a,b,c\n,2,3")
    assert result == [{"a": "", "b": "2", "c": "3"}]


def test_all_empty_fields():
    result = parse_csv("a,b,c\n,,")
    assert result == [{"a": "", "b": "", "c": ""}]


# ---------- Quoted fields ----------

def test_quoted_simple_field():
    result = parse_csv('name,note\nAda,"a note"')
    assert result == [{"name": "Ada", "note": "a note"}]


def test_quoted_field_containing_comma():
    result = parse_csv('name,bio\nAda,"mathematician, writer"')
    assert result == [{"name": "Ada", "bio": "mathematician, writer"}]


def test_quoted_field_containing_newline():
    result = parse_csv('name,bio\nAda,"line one\nline two"')
    assert result == [{"name": "Ada", "bio": "line one\nline two"}]


def test_quoted_field_with_escaped_quote():
    # "" inside a quoted field represents a literal "
    result = parse_csv('name,quote\nAda,"she said ""hi"""')
    assert result == [{"name": "Ada", "quote": 'she said "hi"'}]


def test_quoted_field_that_is_only_escaped_quotes():
    result = parse_csv('a,b\n"""",x')
    assert result == [{"a": '"', "b": "x"}]


def test_quoted_empty_field():
    result = parse_csv('a,b\n"",x')
    assert result == [{"a": "", "b": "x"}]


def test_mix_quoted_and_unquoted_fields():
    result = parse_csv('name,city,pop\n"New York",NY,8000000\nAustin,"TX",1000000')
    assert result == [
        {"name": "New York", "city": "NY", "pop": "8000000"},
        {"name": "Austin", "city": "TX", "pop": "1000000"},
    ]


def test_quoted_field_with_comma_and_newline_together():
    result = parse_csv('a,b\n"x,y\nz",last')
    assert result == [{"a": "x,y\nz", "b": "last"}]


# ---------- bytes input ----------

def test_bytes_input_default_utf8():
    data = "name,city\nAda,London\n".encode("utf-8")
    assert parse_csv(data) == [{"name": "Ada", "city": "London"}]


def test_bytes_input_utf8_with_accented_characters():
    data = "name,city\nZoé,Montréal\n".encode("utf-8")
    result = parse_csv(data, encoding="utf-8")
    assert result == [{"name": "Zoé", "city": "Montréal"}]


def test_bytes_input_latin1():
    # café in latin-1 is a different byte sequence than in utf-8
    data = "name,drink\nZoe,café\n".encode("latin-1")
    result = parse_csv(data, encoding="latin-1")
    assert result == [{"name": "Zoe", "drink": "café"}]


def test_bytes_input_wrong_encoding_produces_mojibake_or_raises():
    # Decoding utf-8 bytes as latin-1 does not raise (latin-1 accepts any byte),
    # but the result is mojibake. Just check that the parser returns something
    # and that the returned text is NOT the original.
    data = "name,drink\nZoe,café\n".encode("utf-8")
    result = parse_csv(data, encoding="latin-1")
    assert result[0]["drink"] != "café"


def test_str_input_ignores_encoding_argument():
    # Passing encoding= with a str input should be harmless.
    result = parse_csv("a,b\n1,2", encoding="latin-1")
    assert result == [{"a": "1", "b": "2"}]


# ---------- Unicode normalization ----------

def test_no_normalize_preserves_decomposed_form():
    # "cafe\u0301" is 'e' + combining acute; distinct from "caf\u00e9".
    text = "name,drink\nZoe,cafe\u0301"
    result = parse_csv(text)
    assert result[0]["drink"] == "cafe\u0301"
    assert result[0]["drink"] != "caf\u00e9"


def test_normalize_nfc_composes_decomposed_input():
    text = "name,drink\nZoe,cafe\u0301"
    result = parse_csv(text, normalize="NFC")
    assert result[0]["drink"] == "caf\u00e9"


def test_normalize_nfd_decomposes_composed_input():
    text = "name,drink\nZoe,caf\u00e9"
    result = parse_csv(text, normalize="NFD")
    assert result[0]["drink"] == "cafe\u0301"


def test_normalize_applies_to_header_keys():
    # Header contains a decomposed é; with NFC the output key should be composed.
    text = "caf\u0065\u0301,age\nfoo,1"
    result = parse_csv(text, normalize="NFC")
    assert "caf\u00e9" in result[0]
    assert result[0]["caf\u00e9"] == "foo"


def test_normalize_nfkc_folds_compatibility_characters():
    # Superscript 2 (U+00B2) folds to regular "2" under NFKC.
    text = "a,b\nx,x\u00b2"
    result = parse_csv(text, normalize="NFKC")
    assert result[0]["b"] == "x2"


# ---------- Malformed input ----------

def test_unterminated_quoted_field_raises_value_error():
    with pytest.raises(ValueError):
        parse_csv('a,b\n"unterminated,x')


def test_mismatched_column_count_raises_value_error():
    with pytest.raises(ValueError):
        # header has 2 columns, data row has 3
        parse_csv("a,b\n1,2,3")


def test_too_few_columns_raises_value_error():
    with pytest.raises(ValueError):
        # header has 3 columns, data row has 2
        parse_csv("a,b,c\n1,2")


def test_stray_text_after_closing_quote_raises_value_error():
    with pytest.raises(ValueError):
        # "abc"def -- after the closing quote only , \n or EOF is legal
        parse_csv('a,b\n"abc"def,2')


def test_error_message_includes_line_number():
    # row 3 of the source is the bad one (3-column header, 2-column data on line 3)
    with pytest.raises(ValueError) as exc_info:
        parse_csv("a,b,c\n1,2,3\nbad,row")
    assert "3" in str(exc_info.value)


def test_error_line_number_counts_embedded_newlines():
    # header on line 1
    # row with quoted field spanning lines 2-3
    # bad row on line 4 (too few columns)
    bad_csv = 'a,b\n"x\ny",1\nbad'
    with pytest.raises(ValueError) as exc_info:
        parse_csv(bad_csv)
    assert "4" in str(exc_info.value)


# ---------- Unicode content passthrough ----------

def test_unicode_field_values_preserved():
    text = "name,city\n日本太郎,東京\nÄlfred,Zürich"
    assert parse_csv(text) == [
        {"name": "日本太郎", "city": "東京"},
        {"name": "Älfred", "city": "Zürich"},
    ]


def test_emoji_in_quoted_field():
    text = 'user,msg\nada,"hello 🙂, world"'
    assert parse_csv(text) == [{"user": "ada", "msg": "hello 🙂, world"}]
