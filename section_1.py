import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import CHILD_INDICATORS_URL
from logger import get_logger

logger = get_logger(__name__)


def get_section_1_plan_summary(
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

    section1_df = pd.DataFrame()

    for i in range(len(state_district_block_panchayat_results)):

        logger.info(f"Section 1 | Extracting for index {i}")

        panchayat_code = state_district_block_panchayat_results["panchayat_code"].iloc[i]
        plan_code = state_district_block_panchayat_results["plan_code"].iloc[i]

        params = {
            "state_code": state_code,
            "gp_code": int(panchayat_code),
            "planyrflg": planyrflg,
            "plan_code": int(plan_code),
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

        # ==========================
        # SECTION 1 – collapseFirst
        # ==========================
        collapse_first = soup.find("div", {"id": "collapseFirst"})
        if not collapse_first:
            logger.warning(f"collapseFirst missing | plan {plan_code}")
            continue

        table = collapse_first.find("table")
        if not table:
            logger.warning(f"Section 1 table missing | plan {plan_code}")
            continue

        tbody = table.find("tbody")
        tr = tbody.find("tr") if tbody else None
        if not tr:
            logger.warning(f"Section 1 row missing | plan {plan_code}")
            continue

        tds = tr.find_all("td")
        if len(tds) < 16:
            logger.warning(
                f"Expected 16 values, found {len(tds)} | plan {plan_code}"
            )
            continue

        def val(idx):
            try:
                return float(tds[idx].get_text(strip=True).replace(",", ""))
            except:
                return 0.0

        row = {
            "plan_code": plan_code,
            "panchayat_code": panchayat_code,
            "year": planyrflg,

            # Total Amount Allotted – Tied
            "allotted_tied_sc": val(0),
            "allotted_tied_st": val(1),
            "allotted_tied_general": val(2),
            "allotted_tied_total": val(3),

            # Total Amount Allotted – Untied
            "allotted_untied_sc": val(4),
            "allotted_untied_st": val(5),
            "allotted_untied_general": val(6),
            "allotted_untied_total": val(7),

            # Total Planned Outlay – Tied
            "planned_tied_sc": val(8),
            "planned_tied_st": val(9),
            "planned_tied_general": val(10),
            "planned_tied_total": val(11),

            # Total Planned Outlay – Untied
            "planned_untied_sc": val(12),
            "planned_untied_st": val(13),
            "planned_untied_general": val(14),
            "planned_untied_total": val(15),
        }

        section1_df = pd.concat(
            [section1_df, pd.DataFrame([row])],
            axis=0
        )

    # merge back with base dataframe
    merged_df = pd.merge(
        state_district_block_panchayat_results,
        section1_df,
        on="plan_code",
        how="left"
    )

    return merged_df
