import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import CHILD_INDICATORS_URL
from logger import get_logger

logger = get_logger(__name__)


def get_section_2_sectoral_view(
    state_district_block_panchayat_results: pd.DataFrame,
    plan_year: int
) -> pd.DataFrame:

    state_code = state_district_block_panchayat_results["state_code"].unique()[0]

    if plan_year == 2024:
        planyrflg = "2024-2025"
    elif plan_year == 2025:
        planyrflg = "2025-2026"
    else:
        raise ValueError("Unsupported plan year")

    local_body_typ_cd = 3

    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[502, 503, 504, 429]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"Connection": "close"})

    section2_rows = []

    for i in range(len(state_district_block_panchayat_results)):

        logger.info(f"Section 2 | Extracting for index {i}")

        row_base = state_district_block_panchayat_results.iloc[i]

        panchayat_code = int(row_base["panchayat_code"])
        plan_code = int(row_base["plan_code"])

        params = {
            "state_code": state_code,
            "gp_code": panchayat_code,
            "planyrflg": planyrflg,
            "plan_code": plan_code,
            "local_body_typ_cd": local_body_typ_cd
        }

        try:
            response = session.get(
                CHILD_INDICATORS_URL,
                params=params,
                timeout=60
            )
        except ConnectionResetError:
            logger.error(
                f"Connection reset | panchayat: {panchayat_code} | plan: {plan_code}"
            )
            continue

        if response.status_code != 200:
            logger.warning(
                f"Status {response.status_code} | panchayat: {panchayat_code} | plan: {plan_code}"
            )
            continue

        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, "html.parser")

        # ==================================================
        # SECTION 2 – Sectoral View table
        # ==================================================
        sectoral_card = None
        for h2 in soup.find_all("h2"):
            if "Sectoral View" in h2.get_text(strip=True):
                sectoral_card = h2.find_parent("div", class_="card")
                break

        if not sectoral_card:
            logger.warning(f"Sectoral View missing | plan {plan_code}")
            continue

        table = sectoral_card.find("table")
        if not table:
            logger.warning(f"Sectoral View table missing | plan {plan_code}")
            continue

        tbody = table.find("tbody")
        if not tbody:
            logger.warning(f"Sectoral View tbody missing | plan {plan_code}")
            continue

        rows = tbody.find_all("tr")
        if not rows:
            logger.warning(f"No sector rows | plan {plan_code}")
            continue

        # ==================================================
        # PARSE SECTOR ROWS
        # ==================================================
        for tr in rows:

            ths = tr.find_all("th")
            tds = tr.find_all("td")

            if len(tds) < 8:
                continue

            sector_name = ths[1].get_text(strip=True) if len(ths) > 1 else None
            if not sector_name or sector_name.lower() == "total":
                continue

            def val(idx):
                try:
                    return float(tds[idx].get_text(strip=True).replace(",", ""))
                except:
                    return 0.0

            # -----------------------
            # TIED
            # -----------------------
            section2_rows.append({
                "state": row_base["state"],
                "district": row_base["district"],
                "block": row_base["block"],
                "panchayat": row_base["panchayat"],
                "panchayat_code": panchayat_code,
                "plan_code": plan_code,
                "year": planyrflg,
                "sector": sector_name,
                "fund_type": "Tied",
                "sc": val(0),
                "st": val(1),
                "general": val(2),
                "total": val(3)
            })

            # -----------------------
            # UNTIED
            # -----------------------
            section2_rows.append({
                "state": row_base["state"],
                "district": row_base["district"],
                "block": row_base["block"],
                "panchayat": row_base["panchayat"],
                "panchayat_code": panchayat_code,
                "plan_code": plan_code,
                "year": planyrflg,
                "sector": sector_name,
                "fund_type": "Untied",
                "sc": val(4),
                "st": val(5),
                "general": val(6),
                "total": val(7)
            })

    if not section2_rows:
        logger.warning("Section 2 | No sectoral data extracted")
        return state_district_block_panchayat_results.copy()

    section2_df = pd.DataFrame(section2_rows)

    return section2_df
