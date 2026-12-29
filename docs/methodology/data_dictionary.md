# Data dictionary (`data/processed`)

| File | Field | Meaning |
|---|---|---|
| brt_hourly.csv | date, hour | Service date and starting hour (6 means 6:00-7:00) |
| | ridership | Riders printed in the book; blank if the cell was blank |
| | operational | 1 if the day had at least 1,000 riders |
| | copy_error | 1 if this day's column repeats another date |
| brt_station_daily.csv | station, ridership | One of 30 corridor stations, riders that day |
| | method | `text` from the PDF, `ocr` from a page image, `manual` read by eye |
| brt_feeder_daily.csv | route, stop, ridership | Feeder or express route, stop, riders |
| | source_issue | Filled where the DR-05 terminal row held a subtotal and was blanked |
| brt_daily.csv | ridership_published | Sum of the printed hours |
| | station_total, feeder_total | Independent totals. They overlap: never add them together |
| | copied_from | The date whose column was repeated |
| | hours_reported, split | Hours with data; `train` (2021-22) or `test` (2023) |
