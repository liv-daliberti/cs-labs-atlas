from pihier.periods import contains, pi_mine


def test_hit_namesakes_keep_their_own_reviewed_faculty_intervals():
    instrumentation = dict(personId='hit_instrumentation_liu_yang',
                           name='刘杨（仪器科学与工程学院）',
                           facultyStart='2012-07', facultyEnd=None)
    weihai = dict(personId='hit_weihai_liu_yang',
                  name='刘杨（计算机科学与技术学院（威海））',
                  facultyStart='2006-06', facultyEnd=None)
    periods = [instrumentation, weihai]

    mine = pi_mine(periods, [instrumentation['personId']], instrumentation['name'])
    assert mine == [instrumentation]
    # The other faculty member's earlier start cannot extend this appointment.
    assert all(contains(p['facultyStart'], p['facultyEnd'], '2010-07-01', '2026')
               == 'outside' for p in mine)
    assert pi_mine(periods, [weihai['personId']], weihai['name']) == [weihai]


def test_explicit_person_id_keeps_a_period_after_a_name_change():
    period = dict(personId='person_1', name='Earlier Name')
    assert pi_mine([period], ['person_1', 'reviewed_merged_person'], 'Current Name') == [period]


def test_periods_without_two_explicit_id_contexts_keep_name_lookup():
    unkeyed = dict(name='Jane Researcher')
    keyed = dict(personId='legacy_person', name='Jane Researcher')
    assert pi_mine([unkeyed], ['current_person'], 'Jane Researcher') == [unkeyed]
    assert pi_mine([keyed], [], 'Jane Researcher') == [keyed]
