"""TU Delft 2026-12-16: opt-in [census].initials_cover_given and prefer_spelled_given (census_build)."""
import census_build as C


def cover(a, b):
    ta, tb = C.toks(a), C.toks(b)
    return ta[-1] == tb[-1] and C.initials_cover_given(ta[:-1], tb[:-1])


def test_baptismal_initials_cover_the_name_in_use():
    assert cover('M.M. de Weerdt', 'Mathijs de Weerdt')
    assert cover('G.J.P.M. Houben', 'Geert-Jan Houben')
    assert cover('P.A.N. Bosman', 'Peter Bosman')
    assert cover('K.G. Langendoen', 'Koen Langendoen')
    assert cover('J. van den Berg', 'Jan van den Berg')


def test_last_initial_t_is_an_initial_not_a_particle():
    assert cover('M.J.T. Reinders', 'Marcel Reinders')
    assert cover('G. t Hooft', 'Gerard t Hooft')                      # the particle reading still joins
    assert not cover('M.J.T. Reinders', 'Thomas Reinders')


def test_other_initials_particles_or_spellings_do_not_join():
    assert not cover('J. Smith', 'Mary Smith')
    assert not cover('M.M. de Weerdt', 'Mathijs van Weerdt')          # particles differ
    assert not cover('Mathijs de Weerdt', 'Matthijs de Weerdt')       # two spelled names: the ordinary rules decide
    assert not cover('A.B. Jansen', 'Bert Jansen')                    # the name in use must lead the initials


def test_prefer_spelled_label():
    rows = [dict(name='Arie van Deursen'), dict(name='A. van Deursen')]
    assert C.display_name(rows, ['Arie van Deursen', 'A. van Deursen']) == 'A. van Deursen'
    assert C.display_name(rows, ['Arie van Deursen', 'A. van Deursen'], prefer_spelled=True) == 'Arie van Deursen'
