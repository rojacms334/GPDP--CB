import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import CHILD_INDICATORS_URL
from logger import get_logger

logger = get_logger(__name__)


def get_section_3_scheme_view(
    state_district_block_panchayat_results: pd.DataFrame,
    plan_year: int
) -> pd.DataFrame:

    if plan_year == 2024:
        planyrflg = "2024-2025"
    elif plan_year == 2025:
        planyrflg = "2025-2026"
    else:
        raise ValueError("Unsupported plan year")

    session = requests.Session()
    retry = Retry(total=5, backoff_factor=1,
                  status_forcelist=[502, 503, 504, 429])
    adapter = HTTPAdapter(max_retries=retry)

    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"Connection": "close"})

    section3_rows = []

    for i in range(len(state_district_block_panchayat_results)):

        logger.info(f"Section 3 | Processing index {i}")

        row_base = state_district_block_panchayat_results.iloc[i]

        state_code = row_base["state_code"]
        district_code = row_base["district_code"]
        block_code = row_base["block_code"]
        panchayat_code = int(row_base["panchayat_code"])
        plan_code = int(row_base["plan_code"])

        params = {
            "state_code": state_code,
            "gp_code": panchayat_code,
            "planyrflg": planyrflg,
            "plan_code": plan_code,
            "local_body_typ_cd": 3
        }

        try:
            response = session.get(CHILD_INDICATORS_URL, params=params, timeout=60)
        except Exception as e:
            logger.error(f"Request failed for plan {plan_code}: {e}")
            continue

        if response.status_code != 200:
            logger.warning(f"Bad status {response.status_code} | plan {plan_code}")
            continue

        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, "html.parser")

        # --------------------------------------------------
        # FIND SECTION 3
        # --------------------------------------------------
        section3_card = None
        for h2 in soup.find_all("h2"):
            if "Scheme View" in h2.get_text(strip=True):
                section3_card = h2.find_parent("div", class_="card")
                break

        if not section3_card:
            logger.warning(f"Section 3 missing | plan {plan_code}")
            continue

        table = section3_card.find("table")
        if not table:
            continue

        tbody = table.find("tbody")
        if not tbody:
            continue

        rows = tbody.find_all("tr")

        for tr in rows:
            tds = tr.find_all("td")

            if len(tds) < 18:
                continue

            scheme = tds[1].get_text(strip=True)
            component = tds[2].get_text(strip=True)

            # ✅ SKIP TOTAL ROW
            if scheme.strip().lower() == "total":
                continue

            def val(idx):
                try:
                    return float(tds[idx].get_text(strip=True).replace(",", ""))
                except:
                    return 0.0

            # -------------------------------
            # AMOUNT ALLOTTED - TIED
            # -------------------------------
            section3_rows.append({
                "state_code": state_code,
                "district_code": district_code,
                "block_code": block_code,
                "panchayat_code": panchayat_code,
                "plan_code": plan_code,
                "state": row_base["state"],
                "district": row_base["district"],
                "block": row_base["block"],
                "panchayat": row_base["panchayat"],
                "year": planyrflg,
                "scheme": scheme,
                "component": component,
                "amount_type": "Amount Allotted",
                "fund_type": "Tied",
                "sc": val(3),
                "st": val(4),
                "general": val(5),
                "total": val(6)
            })

            # AMOUNT ALLOTTED - UNTIED
            section3_rows.append({
                **section3_rows[-1],
                "fund_type": "Untied",
                "sc": val(7),
                "st": val(8),
                "general": val(9),
                "total": val(10)
            })

            # PLANNED OUTLAY - TIED
            section3_rows.append({
                **section3_rows[-1],
                "amount_type": "Planned Outlay",
                "fund_type": "Tied",
                "sc": val(11),
                "st": val(12),
                "general": val(13),
                "total": val(14)
            })

            # PLANNED OUTLAY - UNTIED
            section3_rows.append({
                **section3_rows[-1],
                "fund_type": "Untied",
                "sc": val(15),
                "st": val(16),
                "general": val(17),
                "total": val(18)
            })

    return pd.DataFrame(section3_rows)
