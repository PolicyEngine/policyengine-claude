"""Build a reform dict that applies one year's law for a parameter subtree in another year.

Use it when a paper applies an earlier law (for example the 2021 ARPA CTC) to a later
policy year that PolicyEngine covers. It copies every leaf parameter under each prefix
whose value differs between the two years.

    python law_from_year.py gov.irs.credits.ctc --from-year 2021 --to-year 2022
"""

import argparse
import json


def law_from_year(prefixes, from_year, to_year):
    from policyengine_us import CountryTaxBenefitSystem

    params = CountryTaxBenefitSystem().parameters
    src, dst = f"{from_year}-01-01", f"{to_year}-01-01"
    reform = {}
    for leaf in params.get_descendants():
        name = getattr(leaf, "name", "")
        if not hasattr(leaf, "values_list") or not any(name.startswith(p) for p in prefixes):
            continue
        a, b = leaf(src), leaf(dst)
        if a != b:
            reform[name] = a.item() if hasattr(a, "item") else a
    return reform


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("prefixes", nargs="+")
    ap.add_argument("--from-year", type=int, required=True)
    ap.add_argument("--to-year", type=int, required=True)
    a = ap.parse_args()
    print(json.dumps(law_from_year(a.prefixes, a.from_year, a.to_year), indent=2, default=str))
