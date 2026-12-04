#!/bin/sh
# Re-run the engine. Paths are arguments so nothing is hard-coded in the script.
U=${1:-/mnt/user-data/uploads}
python3 -I "$(dirname "$0")/engine/run_engine.py" \
  --crossmap "$U/6834f1ec-ESRS_Crossmap_v158.xlsx" \
  --live "$U/054570ba-Daimler_live_data_12_oct.xlsx" \
  --suppliers "$U/7d19b98e-Supplier_data_2-Dec-2026.xlsx" \
  --suppliers-prev "$U/c94e545f-Supplier_data_nov_24_v2.xlsx" \
  --locations "$U/f8f9309f-Daimler_location_data.xlsx" \
  --analysis-zip "$U/1c3ad8c6-DICV_value_chain_page_v25.zip" \
  --production "$U/f67264ea-Production_Daimler.xlsx" \
  --waste-haz "$U/accd2537-S3.Waste_Generated_Daimler_V3.xlsx" \
  --waste-nonhaz "$U/4a7b554f-Waste_Generated_Non-hazardous_v3.xlsx" \
  --water-withdrawal "$U/ab82a086-Snowkap_Water_Withdrawal_02122026Water_Withdrawal.csv" \
  --water-use "$U/1af99487-Snowkap_Water_Use_and_Utilization_021226Water_Use__Utilization.csv" \
  --client-zip "$U/e89b8c5d-OneDrive_2026-12-03.zip" \
  --config "$(dirname "$0")/engine/config" --out "${2:-$(dirname "$0")/out}"
