"""Bronze ingestion keeps raw files verbatim and never re-downloads an existing file."""
from labs.lab1_ts_foundations.src import ingestion


def test_download_skips_existing_file(tmp_path):
    dest = tmp_path / "raw.csv"
    dest.write_text("Month,Passengers\n1949-01,112\n")
    # An unreachable URL proves no network call is made when the file exists.
    assert ingestion.download_dataset("https://invalid.invalid/x.csv", dest) == dest
    assert dest.read_text().endswith("112\n")


def test_load_and_describe_schema(tmp_path):
    path = tmp_path / "raw.csv"
    path.write_text("Month,Passengers\n1949-01,112\n1949-02,\n")
    raw = ingestion.load_bronze_csv(path)
    schema = ingestion.describe_schema(raw)
    assert schema["n_rows"] == 2
    assert schema["columns"] == ["Month", "Passengers"]
    assert schema["blank_cells"]["Passengers"] == 1
    assert len(ingestion.compute_sha256(path)) == 64
