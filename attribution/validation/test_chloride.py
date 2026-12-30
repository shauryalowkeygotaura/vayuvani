import numpy as np
import pandas as pd

from attribution.validation import chloride as C


def test_sum_needs_both_factors():
    f = pd.DataFrame({"biomass": [1.0, 2.0], "chloride": [3.0, np.nan], "secondary": [9.0, 9.0]})
    d = C.definitions(f)
    assert d["biomass + chloride"].iloc[0] == 4.0
    assert np.isnan(d["biomass + chloride"].iloc[1])
    assert set(d) == set(C.ORDER)
