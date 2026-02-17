import requests
import pandas as pd
from bs4 import BeautifulSoup
import regex as re
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import STATE_CODES_URL, DISTRICT_CODES_URL, BLOCK_CODES_URL, PANCHAYAT_CODES_URL, PLAN_CODES_URL
from logger import get_logger



logger = get_logger(__name__)


class CodesExtraction:
    def __init__(self, plan_year: int,
                        state_name: str = None,
                        district_name: str = None,
                        block_name: str = None):
        self.plan_year = plan_year
        self.state_name = state_name
        self.district_name = district_name
        self.block_name = block_name
        self.state_results  = pd.DataFrame()
        self.state_district_results = pd.DataFrame()
        self.state_district_block_results = pd.DataFrame()
        self.state_district_block_panchayat_results = pd.DataFrame()
        self.state_district_clock_panchayat_plan_results = pd.DataFrame()

    def get_state_codes(self) -> pd.DataFrame:
        """
           Get state codes for a given plan year.
           Handles empty API responses gracefully.
        """

        logger.info(f"Getting state codes for Year: {self.plan_year}")
        url = f"{STATE_CODES_URL}/{self.plan_year}"

        response = requests.get(url)
        state_results = response.json()

        self.state_results = pd.DataFrame(state_results)
        self.state_results.columns = ["state_code", "state", "entity_Type", "count"]
        self.state_results = self.state_results.drop(["entity_Type", "count"], axis=1)

        return self.state_results

    def get_district_codes(self) -> pd.DataFrame:
        """
           Get district codes for a given plan year.
           If state_name is provided, fetch districts only for that state.
           If state_name is None, fetch districts for all states.
           Handles empty API responses gracefully.
        """
        # Ensure state codes are loaded
        if self.state_results.empty:
            raise ValueError("State codes are empty")

        # Determine which states to fetch
        if self.state_name:
            states_to_fetch = self.state_results[self.state_results["state"] == self.state_name]
            if states_to_fetch.empty:
                logger.warning(f"State '{self.state_name}' not found in state results.")
                return pd.DataFrame()
        else:
            states_to_fetch = self.state_results

        district_results = pd.DataFrame()

        for _, row in states_to_fetch.iterrows():
            state_code = row["state_code"]
            state = row["state"]
            logger.info(f"Getting district codes for State: {state} | Year: {self.plan_year}")

            url = f"{DISTRICT_CODES_URL}/{self.plan_year}/{state_code}"
            response = requests.get(url)
            districts_json = response.json()

            # ensure that the json response is not empty
            # assign state codes to those districts
            if isinstance(districts_json, list) and len(districts_json) > 0:
                districts = pd.DataFrame(districts_json)
                districts.columns = ["district_code", "district", "entity_Type", "count"]
                districts["state_code"] = state_code
                district_results = pd.concat([district_results, districts], ignore_index=True)
                district_results = district_results.drop(["entity_Type", "count"], axis=1)
            else:
                logger.warning(f"No district data found for {state} ({state_code})")

        # Merge with state results to include all states (even if district data is missing)
        self.state_district_results = pd.merge(
            self.state_results,
            district_results,
            on = "state_code",
            how = "left"
        )

        return self.state_district_results

    def get_block_codes(self) -> pd.DataFrame:
        """
          Get block codes for a given plan year.
          If state_name & district_name are provided, fetch blocks only for that state & district.
          If None, fetch blocks for all states & districts.
          Handles empty API responses gracefully.
        """
        if self.state_district_results.empty:
            raise ValueError("State & district codes are empty")

        # Determine which states & districts to fetch
        if self.state_name and self.district_name:
            states_districts_to_fetch = self.state_district_results[
                                                (self.state_district_results["state"] == self.state_name) &
                                                (self.state_district_results["district"] == self.district_name)
                                                ]
            if states_districts_to_fetch.empty:
                logger.warning(f"State: {self.state_name} | District: {self.district_name} not found in state district results")
                return pd.DataFrame()
        elif self.state_name:
            states_districts_to_fetch = self.state_district_results[self.state_district_results["state"] == self.state_name]
        else:
            states_districts_to_fetch = self.state_district_results

        block_results = pd.DataFrame()

        for _, row in states_districts_to_fetch.iterrows():
            state_code = row["state_code"]
            state = row["state"]
            district_code = row["district_code"]
            district = row["district"]
            logger.info(f"Getting block codes for State: {state} | District: {district} | Year: {self.plan_year}")

            url = f"{BLOCK_CODES_URL}/{self.plan_year}/{state_code}/{district_code}"
            response = requests.get(url)
            blocks_json = response.json()

            # ensure that the json response is not empty
            # assign district codes to those blocks
            if isinstance(blocks_json, list) and len(blocks_json) > 0:
                blocks = pd.DataFrame(blocks_json)
                blocks.columns = ["block_code", "block", 'entity_Type', 'count']
                blocks["district_code"] = district_code
                block_results = pd.concat([block_results, blocks], ignore_index=True)
                block_results = block_results.drop(["entity_Type", "count"], axis=1)
            else:
                logger.warning(f"No block data found for State: {state} | District: {district}")

        # Merge with state district results to include all states & districts (even if block data is missing)
        self.state_district_block_results = pd.merge(
            self.state_district_results,
            block_results,
            on = "district_code",
            how = "left"
        )
        return self.state_district_block_results

    def get_panchayat_codes(self) -> pd.DataFrame:
        """
          Get panchayat codes for a given plan year.
          If state_name, district_name & block_name are provided, fetch panchayats only for that state, district & block.
          If None, fetch panchayats for all states, districts & blocks.
          Handles empty API responses gracefully.
        """
        if self.state_district_block_results.empty:
            raise ValueError("State, district & block codes are empty")

        # Determine which states & districts to fetch
        if self.state_name and self.district_name and self.block_name:
            states_districts_blocks_to_fetch = self.state_district_block_results[
                            (self.state_district_block_results["state"] == self.state_name) &
                            (self.state_district_block_results["district"] == self.district_name) &
                            (self.state_district_block_results["block"] == self.block_name)
                            ]
            if states_districts_blocks_to_fetch.empty:
                logger.warning(
                    f"State: {self.state_name} | District: {self.district_name} | Block: {self.block_name} not found in state district results")
                return pd.DataFrame()
        elif self.state_name and self.district_name:
            states_districts_blocks_to_fetch = self.state_district_block_results[
                (self.state_district_block_results["state"] == self.state_name) &
                (self.state_district_block_results["district"] == self.district_name)
                ]
        elif self.state_name:
            states_districts_blocks_to_fetch = self.state_district_block_results[self.state_district_block_results["state"] == self.state_name]
        else:
            states_districts_blocks_to_fetch = self.state_district_block_results


        panchayat_results = pd.DataFrame()

        for _, row in states_districts_blocks_to_fetch.iterrows():
            state_code = row["state_code"]
            state = row["state"]
            district_code = row["district_code"]
            district = row["district"]
            block_code = row["block_code"]
            block = row["block"]
            logger.info(f"Getting panchayat codes for State: {state} | District: {district} | Block: {block} | Year: {self.plan_year}")

            url = f"{PANCHAYAT_CODES_URL}/{self.plan_year}/{state_code}/{block_code}"
            response = requests.get(url)
            panchayats_json = response.json()

            # ensure that the json response is not empty
            # assign block codes to those panchayats
            if isinstance(panchayats_json, list) and len(panchayats_json) > 0:
                panchayats = pd.DataFrame(panchayats_json)
                panchayats.columns = ["panchayat_code", "panchayat", 'entity_Type', 'count']
                panchayats["block_code"] = block_code
                panchayat_results = pd.concat([panchayat_results, panchayats], ignore_index=True)
                panchayat_results = panchayat_results.drop(["entity_Type", "count"], axis=1)
            else:
                logger.warning(f"No panchayat data found for State: {state} | District: {district} | Block: {block}")

        # Merge with state district block results to include all states, districts & blocks (even if panchayat data is missing)
        self.state_district_block_panchayat_results = pd.merge(
            self.state_district_block_results,
            panchayat_results,
            on = "block_code",
            how = "left"
        )
        return self.state_district_block_panchayat_results

    def get_plan_codes(self) -> pd.DataFrame:
        """
          Get plan codes for a given plan year.
          If state_name, district_name & block_name are provided, fetch plan codes only for that state, district & block.
          If None, fetch plan codes for all states, districts & blocks.
          Handles empty API responses gracefully.
        """
        if self.plan_year == 2024:
            planyrflg = "2024-2025"
        elif self.plan_year == 2025:
            planyrflg = "2025-2026"

        if self.state_district_block_panchayat_results.empty:
            raise ValueError("State, district, block & panchayat codes are empty")

            # Determine which states & districts to fetch
        if self.state_name and self.district_name and self.block_name:
            states_districts_blocks_to_fetch = self.state_district_block_panchayat_results[
                (self.state_district_block_panchayat_results["state"] == self.state_name) &
                (self.state_district_block_panchayat_results["district"] == self.district_name) &
                (self.state_district_block_panchayat_results["block"] == self.block_name)
                ]
            if states_districts_blocks_to_fetch.empty:
                logger.warning(
                    f"State: {self.state_name} | District: {self.district_name} | Block: {self.block_name} not found in state district results")
                return pd.DataFrame()
        elif self.state_name and self.district_name:
            states_districts_blocks_to_fetch = self.state_district_block_results[
                (self.state_district_block_panchayat_results["state"] == self.state_name) &
                (self.state_district_block_panchayat_results["district"] == self.district_name)
                ]
        elif self.state_name:
            states_districts_blocks_to_fetch = self.state_district_block_results[
                self.state_district_block_panchayat_results["state"] == self.state_name]
        else:
            states_districts_blocks_to_fetch = self.state_district_block_panchayat_results


        # 2. Now POST with your payload
        plan_codes_df = pd.DataFrame()
        seen_blocks = set()

        session = requests.Session()

        # sleep time = backoff_factor*(2^(retry_attempt - 1))
        retry = Retry(total = 5, backoff_factor = 1, status_forcelist = [502, 503, 504, 429])
        adapter = HTTPAdapter(max_retries = retry)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        session.headers.update({'Connection': 'close'})

        for i in range(0, len(states_districts_blocks_to_fetch)):

            state_code = states_districts_blocks_to_fetch["state_code"].iloc[i]
            district_code = states_districts_blocks_to_fetch["district_code"].iloc[i]
            block_code = states_districts_blocks_to_fetch["block_code"].iloc[i]
            state_name = states_districts_blocks_to_fetch["state"].iloc[i]

            if pd.isna(block_code) or block_code in seen_blocks:
                logger.warning(f"Skipping row {i} due to missing or duplicate block_code: {block_code}")
                continue

            logger.info(f"Extracting for block code: {block_code} | row: {i}")

            try:
                session.get(PLAN_CODES_URL, timeout = 60)
                payload = {
                    "state_code": state_code,
                    "plan_year": self.plan_year,
                    "status_Level": "3",
                    "zp_code": int(district_code),
                    "bp_code": str(int(block_code)).split(".")[0],
                    "gp_code": "",
                    "plan_code": "",
                    "accordionflg": "3",
                    "planyrflg": planyrflg,
                    "local_body_typ_cd": "0",
                    "gpname": "",
                    "zpname": "",
                    "bpname": "",
                    "state_nam": state_name,
                    "flagpdf": "1"
                }

                resp = session.post(PLAN_CODES_URL, data=payload, timeout = 60)
                resp.encoding = resp.apparent_encoding
            except ConnectionResetError:
                logger.error(f"Connection Reset Error for block_code: {block_code}, retrying next iteration...")
                continue


            # 3. Parse with BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            tables = soup.find_all("table")
            if not tables:
                logger.warning(f"No table found for block_code={block_code}, skipping...")
                continue  # skip this block safely
            df = pd.read_html(str(tables[0]))[0]

            #renaming and preprocessing columns
            df.columns = [col[1] if isinstance(col, tuple) else col for col in df.columns]

            df = df.rename(columns={
                "Village Panchayat Code": "panchayat_code",
                "Plan Code": "plan_code"
                })
            df = df[["panchayat_code", "plan_code"]]

            plan_codes_df = pd.concat([plan_codes_df, df], axis=0)
            seen_blocks.add(block_code)

        pattern = r'\d+'
        plan_codes_df["plan_code"] = plan_codes_df["plan_code"].apply(lambda x: re.findall(pattern, x)[0])

        plan_codes_df["plan_year"] = self.plan_year

        # Merge with state district block panchayat results to include all states, districts, blocks, panchayats (even if panchayat data is missing)
        self.state_district_block_panchayat_plan_results = pd.merge(
            self.state_district_block_panchayat_results,
            plan_codes_df,
            on = "panchayat_code",
            how = "left"
        )
        return self.state_district_block_panchayat_plan_results

    def filter_results(self) -> pd.DataFrame:
        filtered_results = pd.DataFrame()

        # Determine which states & districts to fetch
        if self.state_name and self.district_name and self.block_name:
            filtered_results = self.state_district_block_panchayat_plan_results[
                (self.state_district_block_panchayat_plan_results["state"] == self.state_name) &
                (self.state_district_block_panchayat_plan_results["district"] == self.district_name) &
                (self.state_district_block_panchayat_plan_results["block"] == self.block_name)
                ]
        elif self.state_name and self.district_name:
            filtered_results = self.state_district_block_panchayat_plan_results[
                (self.state_district_block_panchayat_plan_results["state"] == self.state_name) &
                (self.state_district_block_panchayat_plan_results["district"] == self.district_name)
                ]
        elif self.state_name:
            filtered_results = self.state_district_block_panchayat_plan_results[
                self.state_district_block_panchayat_plan_results["state"] == self.state_name]
        else:
            filtered_results = self.state_district_block_panchayat_plan_results

        filtered_results = filtered_results.reset_index(drop = True)
        return filtered_results