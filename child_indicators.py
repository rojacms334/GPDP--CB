import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import CHILD_INDICATORS, CHILD_INDICATORS_URL, PLAN_CODES_URL
from logger import get_logger

logger = get_logger(__name__)

def get_child_indicators(state_district_block_panchayat_results: pd.DataFrame,
                         plan_year: int) -> pd.DataFrame:
    state_code = state_district_block_panchayat_results["state_code"].unique()[0]

    if plan_year == 2024:
        planyrflg = "2024-2025"
    elif plan_year == 2025:
        planyrflg = "2025-2026"

    local_body_typ_cd = 3

    session = requests.Session()

    # sleep time = backoff_factor*(2^(retry_attempt - 1))
    retry = Retry(total=5, backoff_factor=1, status_forcelist=[502, 503, 504, 429])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    session.headers.update({'Connection': 'close'})

    final_df = pd.DataFrame()
    for i in range(0, len(state_district_block_panchayat_results)):
        logger.info(f"Extracting for {i}th index")
        panchayat_code = state_district_block_panchayat_results["panchayat_code"].iloc[i]

        plan_code = state_district_block_panchayat_results["plan_code"].iloc[i]

        parameters = {
            "state_code": state_code,
            "gp_code": int(panchayat_code),
            "planyrflg": planyrflg,
            "plan_code": int(plan_code),
            "local_body_typ_cd": local_body_typ_cd
        }

        try:
            response2 = session.get(CHILD_INDICATORS_URL, params=parameters, timeout=60)
        except ConnectionResetError:
            logger.error(f"Connection reset error for panchayat: {panchayat_code} | plan: {plan_code}")
            continue

        if response2.status_code != 200:
            print(f"Status code: {response2.status_code} | panchayat_code: {panchayat_code} | plan code: {plan_code}")
            continue

        response2.encoding = response2.apparent_encoding  # handles charset
        soup2 = BeautifulSoup(response2.text, "html.parser")

        # extracting the theme
        collapse_div = soup2.find("div", {"id": "collapseFour"})
        if collapse_div:
            card_body = collapse_div.find("div", class_="card-body")
            inner_div = card_body.find("div")
            theme_text = list(inner_div.stripped_strings)

        # finding the table
        tables = soup2.find_all("table")

        # the table we want is in section 4 - Planned Activity Details funded by Panchayat
        df = pd.read_html(str(tables[4]))[0]
        df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]

        indicators_df = pd.DataFrame()
        for ind in CHILD_INDICATORS:
            filter = df[df["Activity Name"] == ind]
            if len(filter) != 0:
                df1 = filter
                df1["panchayat_code"] = panchayat_code
                df1["theme"] = theme_text[0]
                df1["year"] = planyrflg
                df1["plan_code"] = plan_code
                indicators_df = pd.concat([indicators_df, df1], axis=0)

        if len(indicators_df) == 0:
            print(f"No indicators for {i} index | panchayat_code: {panchayat_code} | plan code: {plan_code}")
        else:
            final_df = pd.concat([final_df, indicators_df], axis=0)

    # merge the indicators  with state, district, block, panchayat results
    merged_df = pd.merge(
        state_district_block_panchayat_results,
        final_df,
        on = "plan_code",
        how = "left"
    )

    return merged_df