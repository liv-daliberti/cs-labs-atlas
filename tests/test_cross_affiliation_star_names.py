"""Preserve author-marker boundaries around institution-internal asterisks."""
import re

from pihier.papers import page1_pi_credited_elsewhere


AFF = re.compile(r'Nanyang Technological University', re.I)


def test_astar_affiliation_belongs_only_to_its_numbered_author():
    # The WordFence author block has this marker/institution structure.
    text = ('WordFence\nShijian Lu2, Jianfei Cai4\n'
            '2 A*STAR Institute for Infocomm Research\n'
            '4 Nanyang Technological University\nAbstract\nStudy text.')
    result = page1_pi_credited_elsewhere(text, ['Shijian Lu'], AFF)
    assert result and 'A*STAR Institute for Infocomm Research' in result
    assert page1_pi_credited_elsewhere(text, ['Jianfei Cai'], AFF) is None


def test_explicit_dual_markers_retain_the_authors_own_school_credit():
    text = ('Research\nShijian Lu2,4, Jianfei Cai4\n'
            '2 A*STAR Institute for Infocomm Research\n'
            '4 Nanyang Technological University\nAbstract\nStudy text.')
    assert page1_pi_credited_elsewhere(text, ['Shijian Lu'], AFF) is None


def test_a_following_affiliation_line_is_not_an_extra_author_marker():
    text = ('Research\nJianfei Cai1, Shijian Lu2\n'
            '1 Nanyang Technological University\n'
            '2 A*STAR Institute for Infocomm Research\nAbstract\nStudy text.')
    result = page1_pi_credited_elsewhere(text, ['Shijian Lu'], AFF)
    assert result and 'A*STAR Institute for Infocomm Research' in result


def test_standalone_star_still_separates_affiliation_notes():
    text = ('Research\nShijian Lu2, Jianfei Cai4\n'
            '2 A*STAR Institute for Infocomm Research\n'
            '* Equal contribution\n4 Nanyang Technological University\nAbstract')
    result = page1_pi_credited_elsewhere(text, ['Shijian Lu'], AFF)
    assert result and 'A*STAR Institute for Infocomm Research' in result
    assert 'Equal contribution' not in result


def test_native_family_first_name_reads_its_own_byline_marker():
    text = ('WordFence\nShijian Lu2, Jianfei Cai4\n'
            '2 A*STAR Institute for Infocomm Research\n'
            '4 Nanyang Technological University\nAbstract')
    result = page1_pi_credited_elsewhere(text, ['Lu Shijian'], AFF)
    assert result and 'A*STAR Institute for Infocomm Research' in result
    assert page1_pi_credited_elsewhere(text, ['Cai Jianfei'], AFF) is None


def test_family_first_name_does_not_expand_into_other_given_names():
    text = ('Research\nShijian Lu2\n2 Example Institute\nAbstract')
    assert page1_pi_credited_elsewhere(text, ['Lu Shengjian'], AFF) is None


def test_reordered_name_preserves_explicit_dual_school_credit():
    text = ('Research\nShijian Lu2,4\n'
            '2 Example Institute\n4 Nanyang Technological University\nAbstract')
    assert page1_pi_credited_elsewhere(text, ['Lu Shijian'], AFF) is None
