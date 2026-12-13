import listing_formats as F
import listing_rows as R


def source(target='people', heading='高　级：', institute='1'):
    return f'''<li id="yjs_{institute}"><div class="con"><div class="type">通信研究所</div>
<div class="line"><div class="l">{heading}</div><ul id="people"></ul><script>
function topage_1_1(keyword, yjly, szm) {{ var qh_itemid = "{target}"; var qh_data = [{{"showTitle":"陈巍","fields":{{"dzyx":"private@example.edu"}},"url":{{"asString":"https://u.edu/person"}}}}]; }}
</script></div></div></li>'''


def test_embedded_name_binds_to_own_printed_band_without_contact_fields():
    html = source()
    entry, = F.tsinghua_ee_embedded(html)
    assert entry['titles'] == ['高　级']
    assert entry['division'] == '通信研究所'
    quote = R.quote_of('', entry, html)
    assert quote == '"showTitle":"陈巍" [...] 高　级'
    assert 'private@example.edu' not in quote


def test_unbound_or_mismatched_category_does_not_gain_raw_quote():
    for html in (source(target='another-list'), source(heading='副高级：'), source(institute='2')):
        entry, = F.tsinghua_ee_embedded(html)
        assert 'quote_raw_parts' not in entry
        assert R.quote_of('', entry, html) is None
