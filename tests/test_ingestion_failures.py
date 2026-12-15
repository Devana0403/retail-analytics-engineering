
from unittest.mock import MagicMock

import pandas as pd
import pytest

from ingestion import load_to_snowflake as loader


@pytest.mark.parametrize(
    "success, loaded_rows, should_raise",
    [
        (True, 2, False),
        (False, 0, True),
        (True, 1, True),
    ],
    ids=[
        "successful_load",
        "unsuccessful_write",
        "partial_load",
    ],
)
def test_ingestion_write_result(
    monkeypatch,
    success,
    loaded_rows,
    should_raise,
):
    env = {
        "SNOWFLAKE_ACCOUNT": "test_account",
        "SNOWFLAKE_USER": "test_user",
        "SNOWFLAKE_LOADER_PASSWORD": "test_token",
        "SNOWFLAKE_LOADER_ROLE": "LOADER",
        "SNOWFLAKE_WAREHOUSE": "RETAIL_WH",
        "SNOWFLAKE_DATABASE": "RETAIL_ANALYTICS",
    }

    for key, value in env.items():
        monkeypatch.setenv(key, value)

    monkeypatch.setattr(
        "sys.argv",
        ["load_to_snowflake.py", "--input-dir", "unused"],
    )

    monkeypatch.setattr(
        loader,
        "TABLES",
        ["customers"],
    )

    mock_connection = MagicMock()

    monkeypatch.setattr(
        loader.snowflake.connector,
        "connect",
        lambda **kwargs: mock_connection,
    )

    monkeypatch.setattr(
        loader.pd,
        "read_csv",
        lambda *args, **kwargs: pd.DataFrame(
            {"customer_id": ["C001", "C002"]}
        ),
    )

    mock_write = MagicMock(
        return_value=(success, 1, loaded_rows, [])
    )

    monkeypatch.setattr(
        loader,
        "write_pandas",
        mock_write,
    )

    if should_raise:
        with pytest.raises(
            RuntimeError,
            match="Failed to load customers",
        ):
            loader.main()
    else:
        loader.main()

    mock_write.assert_called_once()
    mock_connection.close.assert_called_once()
