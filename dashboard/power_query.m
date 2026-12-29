// Power Query (M). Set ProjectFolder first. NOT yet run in Power BI Desktop.
// Query: ProjectFolder
"C:\path\to\smart-public-transport-analytics\dashboard\data\"
// Query: fact_hourly (CSV)
let Source = Csv.Document(File.Contents(ProjectFolder & "fact_hourly.csv"), [Delimiter = ",", Encoding = 65001]),
    Promoted = Table.PromoteHeaders(Source), Typed = Table.TransformColumnTypes(Promoted, {{"date_key", type date}, {"hour", Int64.Type}, {"ridership", Int64.Type}}, "en-US") in Typed
// Query: dim_station (JSON)
let Source = Json.Document(File.Contents(ProjectFolder & "dim_station.json")), T = Table.FromRecords(Source), Typed = Table.TransformColumnTypes(T, {{"station_id", Int64.Type}, {"station", type text}, {"corridor_order", Int64.Type}}) in Typed
// Query: monthly_excel (Excel)
let Source = Excel.Workbook(File.Contents(ProjectFolder & "brt_monthly_summary.xlsx"), true), S = Source{[Item = "Monthly", Kind = "Sheet"]}[Data] in Table.TransformColumnTypes(S, {{"month", type text}, {"ridership", Int64.Type}})
// Query: mysql_monthly (MySQL; needs MySQL Connector/NET)
let Source = MySQL.Database("localhost", "brt", [ReturnSingleDatabase = true]), V = Source{[Schema = "brt", Item = "v_monthly"]}[Data] in V
// Query: profile (row counts, nulls, min, max per column)
let Source = Table.Profile(fact_hourly) in Source
// Query: live Google Sheet. Sheet > File > Share > Publish to web > CSV, then paste that URL.
let Source = Csv.Document(Web.Contents("PASTE_PUBLISHED_CSV_URL"), [Delimiter = ",", Encoding = 65001]), P = Table.PromoteHeaders(Source) in P
