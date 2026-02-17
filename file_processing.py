import pandas as pd
from logger import get_logger


logger = get_logger(__name__)


def load_excel_csv(filepath: str) -> pd.DataFrame:
    if filepath.endswith(".csv"):
        dataframe = pd.read_csv(filepath)
    elif filepath.endswith(".xlsx"):
        dataframe = pd.read_excel(filepath)
    else:
        logger.error("Invalid file type. File should be excel or csv")
        return None
    return dataframe


def save_to_csv(dataframe: pd.DataFrame, filepath: str):
    dataframe.to_csv(filepath, index=False)
