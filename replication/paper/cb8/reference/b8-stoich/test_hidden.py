import pytest

from stoich import parse_formula, molar_mass, parse_equation, is_balanced, limiting_reagent, theoretical_yield


def test_parse_simple_and_groups():
    assert parse_formula("H2O") == {"H": 2, "O": 1}
    assert parse_formula("Ca(OH)2") == {"Ca": 1, "O": 2, "H": 2}
    assert parse_formula("Al2(SO4)3") == {"Al": 2, "S": 3, "O": 12}
    assert parse_formula("K4[Fe(CN)6]") == {"K": 4, "Fe": 1, "C": 6, "N": 6}
    assert parse_formula("Mg(OH)2") == {"Mg": 1, "O": 2, "H": 2}
    assert parse_formula(" NaCl ") == {"Na": 1, "Cl": 1}


def test_parse_hydrates():
    assert parse_formula("CuSO4.5H2O") == {"Cu": 1, "S": 1, "O": 9, "H": 10}
    assert parse_formula("CaCl2·2H2O") == {"Ca": 1, "Cl": 2, "H": 4, "O": 2}
    assert parse_formula("MgSO4.7H2O") == {"Mg": 1, "S": 1, "O": 11, "H": 14}
    assert parse_formula("Na2CO3.10H2O") == {"Na": 2, "C": 1, "O": 13, "H": 20}
    assert parse_formula("CuSO4.H2O") == {"Cu": 1, "S": 1, "O": 5, "H": 2}


@pytest.mark.parametrize("bad", [
    "", "   ", "Xx2", "Ca(OH", "CaOH)2", "Ca(OH]2", "H2O!", "H0", "Ca(OH)0",
    "CuSO4.", "CuSO4.0H2O", ".5H2O", "h2o",
])
def test_parse_errors(bad):
    with pytest.raises(ValueError):
        parse_formula(bad)


def test_molar_mass():
    assert molar_mass("H2O") == 18.015
    assert molar_mass("Ca(OH)2") == 74.092
    assert molar_mass("CuSO4.5H2O") == 249.677
    assert molar_mass("NaCl") == 58.44
    assert molar_mass("O2") == 31.998


def test_parse_equation():
    left, right = parse_equation("2 H2 + O2 -> 2 H2O")
    assert left == [(2, "H2"), (1, "O2")]
    assert right == [(2, "H2O")]
    left, right = parse_equation("CaCO3 -> CaO + CO2")
    assert left == [(1, "CaCO3")]
    assert right == [(1, "CaO"), (1, "CO2")]
    left, right = parse_equation("2Al + 3 CuSO4.5H2O -> Al2(SO4)3 + 3Cu + 15 H2O")
    assert left == [(2, "Al"), (3, "CuSO4.5H2O")]
    assert right[-1] == (15, "H2O")


@pytest.mark.parametrize("bad", ["H2 + O2", "-> H2O", "H2 ->", "0 H2 + O2 -> H2O", " -> "])
def test_parse_equation_errors(bad):
    with pytest.raises(ValueError):
        parse_equation(bad)


def test_is_balanced():
    assert is_balanced("2 H2 + O2 -> 2 H2O") is True
    assert is_balanced("H2 + O2 -> H2O") is False
    assert is_balanced("Ca(OH)2 + 2 HCl -> CaCl2 + 2 H2O") is True
    assert is_balanced("CuSO4.5H2O -> CuSO4 + 5 H2O") is True
    assert is_balanced("CuSO4.5H2O -> CuSO4 + H2O") is False


def test_limiting_reagent_by_extent_not_moles():
    # N2 + 3 H2 -> 2 NH3 : 28.014 g N2 = 1 mol (extent 1), 4.0 g H2 = 1.984 mol (extent 0.661)
    r = limiting_reagent("N2 + 3 H2 -> 2 NH3", {"N2": 28.014, "H2": 4.0})
    assert r["limiting"] == "H2"
    assert r["extent"] == pytest.approx(4.0 / 2.016 / 3, abs=1e-6)
    assert r["leftover_g"]["H2"] == 0.0
    assert r["leftover_g"]["N2"] == pytest.approx(28.014 - 4.0 / 2.016 / 3 * 28.014, abs=1e-3)
    assert set(r) == {"limiting", "extent", "leftover_g"}


def test_limiting_reagent_coefficient_flips_choice():
    # 2 H2 + O2: 4.0 g H2 = 1.984 mol (extent 0.992), 40 g O2 = 1.25 mol (extent 1.25) -> H2
    r = limiting_reagent("2 H2 + O2 -> 2 H2O", {"H2": 4.0, "O2": 40.0})
    assert r["limiting"] == "H2"
    # 4.0 g H2 (extent 0.992) vs 20 g O2 (0.625 mol, extent 0.625) -> O2
    r2 = limiting_reagent("2 H2 + O2 -> 2 H2O", {"H2": 4.0, "O2": 20.0})
    assert r2["limiting"] == "O2"
    assert r2["extent"] == pytest.approx(20.0 / 31.998, abs=1e-6)
    # moles H2 = 0.5 mol vs O2 = 0.4 mol: by moles O2 is lower, by extent H2 (0.25) is lower
    r3 = limiting_reagent("2 H2 + O2 -> 2 H2O", {"H2": 1.008, "O2": 12.7992})
    assert r3["limiting"] == "H2"
    assert r3["leftover_g"]["H2"] == 0.0


def test_limiting_reagent_tie_and_errors():
    r = limiting_reagent("H2 + Cl2 -> 2 HCl", {"H2": 2.016, "Cl2": 70.9})
    assert r["limiting"] == "H2"  # tie -> first in equation
    assert r["extent"] == 1.0
    assert r["leftover_g"] == {"H2": 0.0, "Cl2": 0.0}
    with pytest.raises(ValueError):
        limiting_reagent("H2 + Cl2 -> 2 HCl", {"H2": 1.0})
    with pytest.raises(ValueError):
        limiting_reagent("H2 + Cl2 -> 2 HCl", {"H2": -1.0, "Cl2": 1.0})


def test_theoretical_yield_uses_product_coefficient():
    # 2 H2 + O2 -> 2 H2O, 4.032 g H2 = 2 mol -> extent 1 -> 2 mol water = 36.03 g
    assert theoretical_yield("2 H2 + O2 -> 2 H2O", {"H2": 4.032, "O2": 100.0}, "H2O") == 36.03
    # N2 + 3 H2 -> 2 NH3, limiting N2 = 2 mol -> 4 mol NH3 ; M(NH3) = 17.031
    assert theoretical_yield("N2 + 3 H2 -> 2 NH3", {"N2": 56.028, "H2": 100.0}, "NH3") == pytest.approx(68.124, abs=1e-3)
    # product coefficient 1 but reactant coefficient 2: 2 Na + Cl2 -> 2 NaCl vs CaCO3 -> CaO + CO2
    assert theoretical_yield("CaCO3 -> CaO + CO2", {"CaCO3": 100.086}, "CO2") == 44.009
    with pytest.raises(ValueError):
        theoretical_yield("CaCO3 -> CaO + CO2", {"CaCO3": 100.086}, "H2O")


def test_hydrate_in_limiting_calculation():
    # CuSO4.5H2O -> CuSO4 + 5 H2O ; 249.677 g = 1 mol -> 5 mol water
    assert theoretical_yield("CuSO4.5H2O -> CuSO4 + 5 H2O", {"CuSO4.5H2O": 249.677}, "H2O") == pytest.approx(90.075, abs=1e-3)
    r = limiting_reagent("CuSO4.5H2O -> CuSO4 + 5 H2O", {"CuSO4.5H2O": 249.677})
    assert r["limiting"] == "CuSO4.5H2O"
    assert r["extent"] == 1.0
