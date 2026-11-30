"""A professor's fellowship label cannot prove a home-unit professorship."""
import pytest

from census_build import home_professor


@pytest.mark.parametrize('title', ['Assistant Professor, Faculty Fellow',
                                 'associate professor, Research Fellow',
                                 'Professor, Senior Fellow'])
def test_fellowship_role_supplies_no_home_unit(title):
    assert home_professor(title) == (None, None)


def test_a_separate_home_appointment_survives_the_fellowship_label():
    match, unit = home_professor('Assistant Professor, Faculty Fellow; Professor, Mathematics')
    assert match is not None and unit == 'Mathematics'


def test_an_academic_unit_remains_a_home():
    match, unit = home_professor('Associate Professor, Department of Music and Performing Arts Professions')
    assert match is not None and unit == 'Department of Music and Performing Arts Professions'
