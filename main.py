# -----------------------------------------
# Imports
# -----------------------------------------

from child_indicators import get_child_indicators
from section_1 import get_section_1_plan_summary
from section_2 import get_section_2_sectoral_view
from section_3 import get_section_3_scheme_view
from section_4 import get_section_4_planned_activity_details
from section_5 import get_section_5_other_department_activities

from extracting_codes import CodesExtraction
from file_processing import save_to_csv


if __name__ == "__main__":

    # -----------------------------------------
    # CONFIGURATION
    # -----------------------------------------
    plan_year = 2025
    state_name = "Bihar"
    district_name = "Gaya"
    block_name = None   # None = all blocks

    # -----------------------------------------
    # TEST MODE CONFIG
    # -----------------------------------------
    TEST_MODE = True      # Change to False for full extraction
    ROW_LIMIT = 10        # Number of rows in test mode

    # -----------------------------------------
    # STEP 1: Code Extraction
    # -----------------------------------------
    ce = CodesExtraction(
        plan_year=plan_year,
        state_name=state_name,
        district_name=district_name,
        block_name=block_name
    )

    ce.get_state_codes()
    ce.get_district_codes()
    ce.get_block_codes()
    ce.get_panchayat_codes()
    ce.get_plan_codes()

    filtered_df = ce.filter_results()

    print(f"\nTotal plans found in {district_name}: {len(filtered_df)}")

    # -----------------------------------------
    # APPLY TEST MODE LIMIT
    # -----------------------------------------
    if TEST_MODE:
        print(f"\n TEST MODE ENABLED → Running first {ROW_LIMIT} rows only\n")
        filtered_df = filtered_df.head(ROW_LIMIT)

    # -----------------------------------------
    # STEP 2: SECTION 1
    # -----------------------------------------
    df_section_1 = get_section_1_plan_summary(filtered_df, plan_year)
    print(f"Section 1 rows: {len(df_section_1)}")

    # -----------------------------------------
    # STEP 3: SECTION 2
    # -----------------------------------------
    df_section_2 = get_section_2_sectoral_view(filtered_df, plan_year)
    print(f"Section 2 rows: {len(df_section_2)}")

    # -----------------------------------------
    # STEP 4: SECTION 3
    # -----------------------------------------
    df_section_3 = get_section_3_scheme_view(filtered_df, plan_year)
    print(f"Section 3 rows: {len(df_section_3)}")

    # -----------------------------------------
    # STEP 5: SECTION 4
    # -----------------------------------------
    df_section_4 = get_section_4_planned_activity_details(filtered_df, plan_year)
    print(f"Section 4 rows: {len(df_section_4)}")

    # -----------------------------------------
    # STEP 6: SECTION 5
    # -----------------------------------------
    df_section_5 = get_section_5_other_department_activities(filtered_df, plan_year)
    print(f"Section 5 rows: {len(df_section_5)}")

    # -----------------------------------------
    # STEP 7: CHILD INDICATORS
    # -----------------------------------------
    df_child_indicators = get_child_indicators(filtered_df, plan_year)
    print(f"Child Indicators rows: {len(df_child_indicators)}")

    # -----------------------------------------
    # STEP 8: SAVE OUTPUTS
    # -----------------------------------------
    save_to_csv(
        df_section_1,
        f"output/section_1_{state_name}_{district_name}_{plan_year}.csv"
    )

    save_to_csv(
        df_section_2,
        f"output/section_2_{state_name}_{district_name}_{plan_year}.csv"
    )

    save_to_csv(
        df_section_3,
        f"output/section_3_{state_name}_{district_name}_{plan_year}.csv"
    )

    save_to_csv(
        df_section_4,
        f"output/section_4_{state_name}_{district_name}_{plan_year}.csv"
    )

    save_to_csv(
        df_section_5,
        f"output/section_5_{state_name}_{district_name}_{plan_year}.csv"
    )

    save_to_csv(
        df_child_indicators,
        f"output/child_indicators_{state_name}_{district_name}_{plan_year}.csv"
    )

    print("\n All sections extracted and saved successfully.\n")
