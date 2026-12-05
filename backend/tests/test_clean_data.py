from app.clean_data import _overlap_ratio, clean_extracted_items


def _item(content, page=1, type_="text", **extra):
    return {"content": content, "page_number": page, "type": type_, **extra}


def test_exact_duplicates_on_same_page_are_removed():
    items = [_item("Total revenue"), _item("Total revenue")]
    assert len(clean_extracted_items(items)) == 1


def test_duplicates_ignore_case_and_whitespace():
    items = [_item("Total   Revenue"), _item("total revenue")]
    assert len(clean_extracted_items(items)) == 1


def test_same_text_on_different_pages_is_kept():
    items = [_item("Notes", page=1), _item("Notes", page=2)]
    assert len(clean_extracted_items(items)) == 2


def test_same_text_with_different_types_is_kept():
    items = [_item("Revenue", type_="text"), _item("Revenue", type_="table")]
    assert len(clean_extracted_items(items)) == 2


def test_empty_and_whitespace_only_items_are_dropped():
    items = [_item(""), _item("   \n "), _item("kept")]
    result = clean_extracted_items(items)
    assert [i["content"] for i in result] == ["kept"]


def test_first_occurrence_and_order_are_preserved():
    items = [_item("a"), _item("b"), _item("a"), _item("c")]
    assert [i["content"] for i in clean_extracted_items(items)] == ["a", "b", "c"]


def test_empty_input_returns_empty_list():
    assert clean_extracted_items([]) == []


def test_overlap_ratio_fully_inside_is_one():
    assert _overlap_ratio([2, 2, 4, 4], [0, 0, 10, 10]) == 1.0


def test_overlap_ratio_disjoint_is_zero():
    assert _overlap_ratio([0, 0, 1, 1], [5, 5, 6, 6]) == 0.0


def test_overlap_ratio_partial():
    assert _overlap_ratio([0, 0, 2, 2], [1, 0, 3, 2]) == 0.5


def test_overlap_ratio_malformed_bbox_is_zero():
    assert _overlap_ratio([0, 0, 1], [0, 0, 1, 1]) == 0.0
