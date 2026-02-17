import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import CHILD_INDICATORS_URL
from logger import get_logger

logger = get_logger(__name__)


def get_section_5_other_department_activities(
        state_district_block_panchayat_results: pd.DataFrame,
        plan_year: int
) -> pd.DataFrame:

    if plan_year == 2024:
        planyrflg = "2024-2025"
    elif plan_year == 2025:
        planyrflg = "2025-2026"

    local_body_typ_cd = 3

    session = requests.Session()

    retry = Retry(total=5, backoff_factor=1,
                  status_forcelist=[502, 503, 504, 429])
    adapter = HTTPAdapter(max_retries=retry)

    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({'Connection': 'close'})

    final_df = pd.DataFrame()

    for i in range(len(state_district_block_panchayat_results)):

        row_meta = state_district_block_panchayat_results.iloc[i]

        state_code = row_meta["state_code"]
        panchayat_code = row_meta["panchayat_code"]
        plan_code = row_meta["plan_code"]

        # Skip invalid codes
        if pd.isna(plan_code) or pd.isna(panchayat_code):
            continue

        logger.info(f"Section 5 | Processing index {i}")

        parameters = {
            "state_code": state_code,
            "gp_code": int(panchayat_code),
            "planyrflg": planyrflg,
            "plan_code": int(plan_code),
            "local_body_typ_cd": local_body_typ_cd
        }

        try:
            response = session.get(
                CHILD_INDICATORS_URL,
                params=parameters,
                timeout=60
            )
        except Exception as e:
            logger.error(f"Request failed for index {i}: {e}")
            continue

        if response.status_code != 200:
            continue

        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, "html.parser")

        tables = soup.find_all("table")

        # Section 5 table index (after Section 4)
        if len(tables) < 6:
            logger.warning(f"No Section 5 table found at index {i}")
            continue

        try:
            df = pd.read_html(str(tables[5]))[0]
        except Exception:
            continue

        # Flatten multi-index columns if present
        df.columns = [
            col[0] if isinstance(col, tuple) else col
            for col in df.columns
        ]

        # Add identifiers
        df["state_code"] = row_meta["state_code"]
        df["district_code"] = row_meta["district_code"]
        df["block_code"] = row_meta["block_code"]
        df["panchayat_code"] = row_meta["panchayat_code"]
        df["plan_code"] = row_meta["plan_code"]

        df["state"] = row_meta["state"]
        df["district"] = row_meta["district"]
        df["block"] = row_meta["block"]
        df["panchayat"] = row_meta["panchayat"]
        df["year"] = planyrflg

        final_df = pd.concat([final_df, df], ignore_index=True)

    print(f"\n✅ Total Section 5 rows collected: {len(final_df)}")

    return final_df
