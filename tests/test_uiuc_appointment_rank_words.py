import listing_rows as R
import school_config as S


def test_printed_uiuc_appointment_roles_keep_clinical_and_instructional_ranks():
    words = S.get('uiuc')['census']['rank_words']
    for title in ['CLIN ASST PROF', 'CLINICAL ASST PROF', 'TCH ASSOC PROF', 'TEACHING ASST PROF']:
        assert R.rank_of([title], words) == 'teaching'
    assert R.rank_of(['INSTR'], words) == 'lecturer'
    assert R.rank_of(['RES ASSOC PROF'], words) == 'research'
    for title in ['PROF', 'ASST PROF', 'ASSOC PROF']:
        assert R.rank_of([title], words) == 'ladder'
